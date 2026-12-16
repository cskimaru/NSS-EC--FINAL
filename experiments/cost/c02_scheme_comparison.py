"""C02 (was T11) Baselines. The same file stored four ways on the same clouds.

A plain copy at one cloud, AES-GCM at one cloud, RS(9,6) without encryption spread over three
clouds, three full copies, and NSS-EC. Bytes stored come from listing the buckets.
"""

import os
import time

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from core import erasure
from core.constants import NUM_CSP, SHARDS_PER_CSP
from experiments.harness import RunContext, mbps, payload, sha256

ID = "C02_scheme_comparison"
TITLE = "NSS-EC against simpler storage schemes"
GOAL = "cost"
DEFAULTS = {"sizes_mb": [1, 10, 100], "reps": 3}


def _stored(view, prefix: str) -> list[int]:
    return [sum(s for _, s in view.listing(c, prefix)) for c in range(NUM_CSP)]


def _scheme(ctx, name, fid, put, get, data, exposed):
    view = ctx.rig.view
    t0 = time.perf_counter()
    put()
    up = (time.perf_counter() - t0) * 1000
    stored = _stored(view, f"{fid}/")
    if sum(stored) <= 0:
        raise RuntimeError(f"{name}: nothing reached the clouds")
    t1 = time.perf_counter()
    back = get()
    down = (time.perf_counter() - t1) * 1000
    ctx.row(
        scheme=name,
        size_bytes=len(data),
        stored_bytes=sum(stored),
        overhead_ratio=round(sum(stored) / len(data), 4),
        per_cloud_bytes=stored,
        upload_ms=round(up, 1),
        download_ms=round(down, 1),
        upload_mb_s=round(mbps(len(data), up), 2),
        hash_match=sha256(back) == sha256(data),
        one_cloud_can_read_data=exposed,
    )
    ctx.evidence.append(
        {
            "file_id": fid,
            "data_bytes": len(data),
            "clouds": [{"cloud": view.names[c], "bytes": stored[c]} for c in range(NUM_CSP)],
        }
    )


def _round(ctx: RunContext, data: bytes) -> None:
    view = ctx.rig.view

    fid = ctx.rig.new_id("t11a")
    _scheme(
        ctx,
        "plain, one cloud",
        fid,
        lambda: view.write(0, f"{fid}/obj", data),
        lambda: view.read(0, f"{fid}/obj"),
        data,
        True,
    )

    fid = ctx.rig.new_id("t11b")
    key, nonce = AESGCM.generate_key(256), os.urandom(12)
    _scheme(
        ctx,
        "AES-GCM, one cloud",
        fid,
        lambda: view.write(0, f"{fid}/obj", nonce + AESGCM(key).encrypt(nonce, data, None)),
        lambda: AESGCM(key).decrypt(nonce, view.read(0, f"{fid}/obj")[12:], None),
        data,
        False,
    )

    fid = ctx.rig.new_id("t11c")
    shards, padding = erasure.encode(data)

    def put_rs():
        for i, s in enumerate(shards):
            view.write(i // SHARDS_PER_CSP, f"{fid}/shard_{i}", s)

    def get_rs():
        got = [view.read(i // SHARDS_PER_CSP, f"{fid}/shard_{i}") for i in range(6)]
        return erasure.decode(got, list(range(6)), padding)

    _scheme(ctx, "RS(9,6) no encryption, three clouds", fid, put_rs, get_rs, data, False)

    fid = ctx.rig.new_id("t11d")

    def put_rep():
        for c in range(NUM_CSP):
            view.write(c, f"{fid}/copy", data)

    _scheme(ctx, "three full copies", fid, put_rep, lambda: view.read(2, f"{fid}/copy"), data, True)

    fid = ctx.rig.new_id("t11e")
    ev = ctx.put(fid, data)
    back, down = ctx.rig.get(fid)
    ctx.row(
        scheme="NSS-EC",
        size_bytes=len(data),
        stored_bytes=ev["bytes_on_clouds"],
        overhead_ratio=round(ev["bytes_on_clouds"] / len(data), 4),
        per_cloud_bytes=[c["bytes"] for c in ev["clouds"]],
        upload_ms=round(ev["upload_ms"], 1),
        download_ms=round(down, 1),
        upload_mb_s=round(mbps(len(data), ev["upload_ms"]), 2),
        hash_match=sha256(back) == sha256(data),
        one_cloud_can_read_data=False,
    )


def run(ctx: RunContext) -> None:
    for size in ctx.params["sizes_mb"]:
        for _ in range(ctx.params["reps"]):
            _round(ctx, payload(size))
    for name in sorted({r["scheme"] for r in ctx.rows}):
        rows = [r for r in ctx.rows if r["scheme"] == name]
        ctx.summary[f"{name}: stored bytes per file byte"] = round(
            sum(r["overhead_ratio"] for r in rows) / len(rows), 4
        )
