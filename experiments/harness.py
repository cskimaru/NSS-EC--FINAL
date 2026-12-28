"""Shared machinery of every experiment.

The rule that matters most: an experiment that did not put real bytes on all three clouds is not
a result. `Rig.put` lists every cloud after the upload and raises InvalidRun if the expected
objects are not there with the expected sizes. A run that raises InvalidRun is saved with status
INVALID and its reason, and its numbers are never quoted.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import random
import socket
import subprocess
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from core.constants import NONCE_LEN, NUM_CSP, RS_K, RS_N, SHARDS_PER_CSP, TAG_LEN
from services.orchestrator import Orchestrator

from . import stats

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
MB = 1024 * 1024
KIB = 1 / 1024  # one KiB expressed in MiB
LADDER_MB = [1 * KIB, 64 * KIB, 1, 16, 128]  # 1 KiB, 64 KiB, 1 MiB, 16 MiB, 128 MiB
# The grid of the earlier research, 100 to 1000 in steps of 100. Its "MB" is 1024 * 1024 bytes.
GRID_MB = list(range(100, 1001, 100))


class InvalidRun(Exception):  # noqa: N818
    """The run did not exercise the real clouds as required, so its numbers are void."""


class CloudView(Protocol):
    """Direct access to the three buckets, used only to measure and to attack, never to store."""

    names: list[str]

    def listing(self, csp: int, prefix: str) -> list[tuple[str, int]]: ...
    def read(self, csp: int, name: str) -> bytes: ...
    def write(self, csp: int, name: str, data: bytes) -> None: ...
    def delete(self, csp: int, name: str) -> None: ...


class S3View:
    def __init__(self, endpoints: list[dict]):
        import boto3
        from botocore.config import Config

        from services.connector_service import max_attempts, read_timeout_s

        # The same timeout and tries as the connector, so baselines and NSS-EC are treated alike.
        cfg = Config(
            max_pool_connections=20,
            connect_timeout=5,
            read_timeout=read_timeout_s(),
            retries={"max_attempts": max_attempts(), "mode": "adaptive"},
        )
        self.endpoints = endpoints
        self.names = [e["name"] for e in endpoints]
        self.clients = [
            boto3.client(
                "s3",
                endpoint_url=e["s3_url"],
                aws_access_key_id=e["access_key"],
                aws_secret_access_key=e["secret_key"],
                region_name="us-east-1",
                config=cfg,
            )
            for e in endpoints
        ]

    def listing(self, csp: int, prefix: str) -> list[tuple[str, int]]:
        out: list[tuple[str, int]] = []
        pages = self.clients[csp].get_paginator("list_objects_v2")
        for page in pages.paginate(Bucket=self.endpoints[csp]["bucket"], Prefix=prefix):
            out += [(o["Key"], o["Size"]) for o in page.get("Contents", [])]
        return sorted(out)

    def read(self, csp: int, name: str) -> bytes:
        obj = self.clients[csp].get_object(Bucket=self.endpoints[csp]["bucket"], Key=name)
        return obj["Body"].read()

    def write(self, csp: int, name: str, data: bytes) -> None:
        self.clients[csp].put_object(Bucket=self.endpoints[csp]["bucket"], Key=name, Body=data)

    def delete(self, csp: int, name: str) -> None:
        self.clients[csp].delete_object(Bucket=self.endpoints[csp]["bucket"], Key=name)


class MemoryView:
    """In-memory clouds. For checking the harness itself, never for results."""

    def __init__(self, clouds: Any):
        self.clouds = clouds
        self.names = ["mem-0", "mem-1", "mem-2"]

    def listing(self, csp: int, prefix: str) -> list[tuple[str, int]]:
        store = self.clouds.stores[csp]
        return sorted((k, len(v)) for k, v in store.items() if k.startswith(prefix))

    def read(self, csp: int, name: str) -> bytes:
        return bytes(self.clouds.stores[csp][name])

    def write(self, csp: int, name: str, data: bytes) -> None:
        self.clouds.stores[csp][name] = bytes(data)

    def delete(self, csp: int, name: str) -> None:
        self.clouds.stores[csp].pop(name, None)


def shard_size(data_len: int) -> int:
    """Stored size of one shard object: nonce + ceil(len/k) ciphertext + GCM tag."""
    return NONCE_LEN + math.ceil(data_len / RS_K) + TAG_LEN


class Rig:
    """The orchestrator plus a direct view of the buckets."""

    def __init__(self, orch: Orchestrator, view: CloudView, backend: str):
        self.orch, self.view, self.backend = orch, view, backend
        self.created: list[str] = []

    @classmethod
    def real(cls) -> Rig:
        from services.bus import HttpBus
        from services.connector_service import load_endpoints
        from services.ports import URLS

        return cls(Orchestrator(HttpBus(URLS)), S3View(load_endpoints()), "real-clouds")

    @classmethod
    def memory(cls) -> Rig:
        from owner.provider import SoftwareOwnerKey
        from services import local
        from services.memory_connector import MemoryClouds

        clouds = MemoryClouds()
        orch, _ = local.build(SoftwareOwnerKey(), clouds.build())
        return cls(orch, MemoryView(clouds), "memory-smoke")

    def new_id(self, tag: str) -> str:
        fid = f"exp-{tag}-{uuid.uuid4().hex[:8]}"
        self.created.append(fid)
        return fid

    def evidence(self, file_id: str, data_len: int) -> list[dict]:
        """What each cloud actually holds for this file. Raises InvalidRun when it is not right."""
        out = []
        for csp in range(NUM_CSP):
            items = self.view.listing(csp, f"{file_id}/")
            shards = [(n, s) for n, s in items if "/shard_" in n]
            shares = [(n, s) for n, s in items if "/share_" in n]
            out.append(
                {
                    "cloud": self.view.names[csp],
                    "objects": len(items),
                    "shards": len(shards),
                    "shares": len(shares),
                    "bytes": sum(s for _, s in items),
                    "objects_detail": [{"name": n, "bytes": s} for n, s in items],
                }
            )
            want = shard_size(data_len)
            if len(shards) != SHARDS_PER_CSP or len(shares) != 1:
                raise InvalidRun(
                    f"{self.view.names[csp]} holds {len(shards)} shards and {len(shares)} shares "
                    f"for {file_id}, expected {SHARDS_PER_CSP} and 1. Nothing valid reached it."
                )
            bad = [n for n, s in shards if s != want]
            if bad:
                raise InvalidRun(f"{self.view.names[csp]} shard size differs from {want}: {bad}")
            if shares[0][1] <= 0:
                raise InvalidRun(f"{self.view.names[csp]} share object is empty")
        return out

    def put(self, file_id: str, data: bytes, parallel: bool = True) -> dict:
        t0 = time.perf_counter()
        self.orch.upload(file_id, data, parallel)
        ms = (time.perf_counter() - t0) * 1000
        ev = self.evidence(file_id, len(data))
        return {
            "upload_ms": ms,
            "clouds": ev,
            "bytes_on_clouds": sum(c["bytes"] for c in ev),
            "objects_on_clouds": sum(c["objects"] for c in ev),
        }

    def get(self, file_id: str, available: list[int] | None = None) -> tuple[bytes, float]:
        t0 = time.perf_counter()
        data = self.orch.download(file_id, available)
        return data, (time.perf_counter() - t0) * 1000

    def drop(self, file_id: str) -> None:
        """Remove one file now, from every cloud, so large runs never pile up on the buckets."""
        try:
            self.orch.delete(file_id)
        except Exception:
            pass
        for csp in range(NUM_CSP):
            for name, _ in self.view.listing(csp, f"{file_id}/"):
                self.view.delete(csp, name)
        if file_id in self.created:
            self.created.remove(file_id)

    def drop_all(self) -> list[str]:
        """Remove every object this run created. Returns the names that could not be removed."""
        left = []
        for fid in self.created:
            try:
                self.orch.delete(fid)
            except Exception:
                pass
            for csp in range(NUM_CSP):
                for name, _ in self.view.listing(csp, f"{fid}/"):  # objects written directly
                    self.view.delete(csp, name)
                left += [n for n, _ in self.view.listing(csp, f"{fid}/")]
        self.created = []
        return left


def size_label(size_mb: float) -> str:
    n = round(size_mb * MB)
    if n >= MB and n % MB == 0:
        return f"{n // MB}MiB"
    if n >= 1024 and n % 1024 == 0:
        return f"{n // 1024}KiB"
    return f"{n}B"


def repeat(n: int, warmup: int, fn: Callable[[], Any]) -> list[Any]:
    """Run fn warmup times and discard, then n times and keep the results."""
    for _ in range(warmup):
        fn()
    return [fn() for _ in range(n)]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def mbps(n_bytes: int, ms: float) -> float:
    return (n_bytes / MB) / (ms / 1000) if ms > 0 else 0.0


def git_state() -> dict:
    def run(*args: str) -> str:
        return subprocess.run(  # noqa: S603  fixed git arguments
            ["git", *args],  # noqa: S607
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()

    return {"commit": run("rev-parse", "HEAD"), "dirty": bool(run("status", "--porcelain"))}


@dataclass
class RunContext:
    exp_id: str
    title: str
    goal: str
    rig: Rig
    params: dict
    rows: list[dict] = field(default_factory=list)
    evidence: list[dict] = field(default_factory=list)
    summary: dict = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    rng: random.Random = field(default_factory=random.Random)

    def row(self, **values: Any) -> None:
        self.rows.append(values)

    def stat(self, name: str, values: list[float], unit: str = "") -> None:
        """Store median, 95% interval, IQR, p95 and p99 (when supported) of a measured series."""
        self.summary[name] = stats.summarize(values, unit)

    def put(self, file_id: str, data: bytes, parallel: bool = True, detail: bool = False) -> dict:
        """Upload through the rig and keep the per-cloud evidence with the run.

        The object-by-object listing is kept only when detail is True, to keep result files small.
        """
        ev = self.rig.put(file_id, data, parallel)
        clouds = ev["clouds"]
        if not detail:
            clouds = [{k: v for k, v in c.items() if k != "objects_detail"} for c in clouds]
        self.evidence.append({"file_id": file_id, "data_bytes": len(data), "clouds": clouds})
        return ev


def library_versions() -> dict:
    from importlib import metadata

    out = {}
    for name in ("cryptography", "zfec", "boto3", "python-pkcs11", "pycryptodome"):
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            pass
    return out


def machine_state() -> dict:
    """CPU model, governor, memory, clock resolution. Read from /proc and /sys when present."""

    def read(path: str) -> str:
        try:
            return Path(path).read_text().strip()
        except OSError:
            return "unavailable"

    cpu = next(
        (
            ln.split(":", 1)[1].strip()
            for ln in read("/proc/cpuinfo").splitlines()
            if "model name" in ln
        ),
        "unavailable",
    )
    mem = next((ln for ln in read("/proc/meminfo").splitlines() if ln.startswith("MemTotal")), "")
    return {
        "cpu_model": cpu,
        "cpu_governor": read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"),
        "memory": mem.replace("MemTotal:", "").strip(),
        "kernel": platform.release(),
        "clock_perf_counter_resolution_s": time.get_clock_info("perf_counter").resolution,
    }


def next_run_number(out_dir: Path) -> int:
    nums = [int(p.stem.split("_")[1]) for p in out_dir.glob("run_*.json")]
    return max(nums, default=0) + 1


def execute(
    exp_id: str,
    title: str,
    goal: str,
    body: Callable[[RunContext], None],
    rig: Rig,
    params: dict,
    out_root: Path | None = None,
    plan_name: str = "custom",
) -> tuple[str, dict, Path]:
    """Run one experiment, always save a result file, and return (status, record, path)."""
    ctx = RunContext(exp_id, title, goal, rig, params)
    ctx.rng = random.Random(params.get("seed", 20261223))
    started = datetime.now(UTC)
    t0 = time.perf_counter()
    status, reason = "VALID", ""
    try:
        body(ctx)
    except InvalidRun as exc:
        status, reason = "INVALID", str(exc)
    except Exception as exc:
        status, reason = "ERROR", f"{type(exc).__name__}: {exc}"
    finally:
        left = rig.drop_all()
    if status == "VALID" and not ctx.evidence:
        status, reason = "INVALID", "no data reached the clouds in this run"
    root = out_root or (RESULTS if rig.backend == "real-clouds" else RESULTS / "_smoke")
    confirmed = [0] * NUM_CSP
    for item in ctx.evidence:
        for csp, c in enumerate(item["clouds"]):
            confirmed[csp] += c["bytes"]
    out_dir = root / exp_id
    out_dir.mkdir(parents=True, exist_ok=True)
    number = next_run_number(out_dir)
    git = git_state()
    record = {
        "experiment": exp_id,
        "title": title,
        "goal": goal,
        "run": number,
        "status": status,
        "reason": reason,
        "started_utc": started.isoformat(),
        "duration_s": round(time.perf_counter() - t0, 3),
        "git": git,
        "backend": rig.backend,
        "clouds": rig.view.names,
        "plan": plan_name,
        "plan_sha256": hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest(),
        "parameters": params,
        "summary": ctx.summary,
        "notes": ctx.notes,
        "rows": ctx.rows,
        "bytes_confirmed_at_each_cloud": dict(zip(rig.view.names, confirmed, strict=True)),
        "cloud_evidence": ctx.evidence,
        "left_behind_after_cleanup": left,
        "environment": {
            "host": socket.gethostname(),
            "platform": platform.platform(),
            "python": platform.python_version(),
            "cpus": os.cpu_count(),
            "libraries": library_versions(),
            "machine": machine_state(),
        },
    }
    path = out_dir / f"run_{number:02d}.json"
    path.write_text(json.dumps(record, indent=2))
    with (root / "RUN_LOG.jsonl").open("a") as log:
        log.write(
            json.dumps(
                {
                    "t": started.isoformat(),
                    "experiment": exp_id,
                    "run": number,
                    "status": status,
                    "reason": reason,
                    "commit": str(git["commit"])[:7],
                    "backend": rig.backend,
                }
            )
            + "\n"
        )
    return status, record, path


__all__ = [
    "MB",
    "RS_N",
    "InvalidRun",
    "Rig",
    "RunContext",
    "execute",
    "mbps",
    "sha256",
    "shard_size",
]


def payload(size_mb: float) -> bytes:
    """Random, incompressible bytes of the requested size."""
    return os.urandom(round(size_mb * MB))


def payload_bytes(n: int) -> bytes:
    return os.urandom(n)


def sizes_in_bytes(params: dict) -> list[int]:
    """File sizes of a plan in bytes, from sizes_mb (MiB) or from exponents (powers of two)."""
    if "sizes_mb" in params:
        return [round(float(s) * MB) for s in params["sizes_mb"]]
    return [1 << int(e) for e in params["exponents"]]
