"""C02 (was T11) Baselines. The same file stored five ways on the same clouds.

Plain copy at one cloud, AES-GCM at one cloud, RS(9,6) without encryption over three clouds,
three full copies, and NSS-EC. Measured: stored bytes per file byte, requests made, upload and
download time (median with 95% interval). The order of the schemes is shuffled every round.
Per scheme the table also gives, from the design, how many cloud outages a read survives and how
many clouds must collude to read the data.
"""

import os
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from core import erasure
from core.constants import NUM_CSP, SHARDS_PER_CSP
from experiments.harness import GRID_MB, RunContext, payload, repeat, sha256, size_label
from experiments.stats import summarize

ID = "C02_scheme_comparison"
TITLE = "NSS-EC against simpler storage schemes"
GOAL = "cost"
PLANS = {
    "pilot": {"sizes_mb": [1], "reps": 3, "warmup": 1},
    "thesis": {"sizes_mb": [64 / 1024, 1, 16], "reps": 50, "warmup": 5},
    "large": {"sizes_mb": [256, 512, 1024], "reps": 10, "warmup": 1},
    "grid": {"sizes_mb": GRID_MB, "reps": 10, "warmup": 1},
}
DEFAULTS = PLANS["pilot"]
SCHEMES = ["plain", "aesgcm_one_cloud", "rs_no_encryption", "three_copies", "nss_ec"]
# (outages survived by a read, clouds that must collude to read the data)
DESIGN = {
    "plain": (0, 1),
    "aesgcm_one_cloud": (0, "1 plus the key"),
    "rs_no_encryption": (1, "2 (any 6 shards)"),
    "three_copies": (2, 1),
    "nss_ec": (1, "2 plus the owner key"),
}


def parallel(fns: list[Callable[[], Any]]) -> list[Any]:
    """Run the calls at the same time, one thread each, and return their results in order.
    NSS-EC sends its objects to the clouds in parallel, so the baselines must too, or the
    comparison would credit NSS-EC for a speed-up that the baselines were denied."""
    with ThreadPoolExecutor(max_workers=len(fns)) as ex:
        futures = [ex.submit(fn) for fn in fns]
        return [f.result() for f in futures]


def _timed(fn):
    t0 = time.perf_counter_ns()
    out = fn()
    return out, (time.perf_counter_ns() - t0) / 1e6


def _one(ctx: RunContext, scheme: str, data: bytes) -> dict:
    view = ctx.rig.view
    fid = ctx.rig.new_id("c02")
    if scheme == "plain":
        _, up = _timed(lambda: view.write(0, f"{fid}/obj", data))
        back, down = _timed(lambda: view.read(0, f"{fid}/obj"))
    elif scheme == "aesgcm_one_cloud":
        key, nonce = AESGCM.generate_key(256), os.urandom(12)
        _, up = _timed(
            lambda: view.write(0, f"{fid}/obj", nonce + AESGCM(key).encrypt(nonce, data, None))
        )
        back, down = _timed(
            lambda: AESGCM(key).decrypt(nonce, view.read(0, f"{fid}/obj")[12:], None)
        )
    elif scheme == "rs_no_encryption":
        shards, padding = erasure.encode(data)

        def put():
            parallel(
                [
                    partial(view.write, i // SHARDS_PER_CSP, f"{fid}/shard_{i}", s)
                    for i, s in enumerate(shards)
                ]
            )

        def get():
            got = parallel(
                [partial(view.read, i // SHARDS_PER_CSP, f"{fid}/shard_{i}") for i in range(6)]
            )
            return erasure.decode(got, list(range(6)), padding)

        _, up = _timed(put)
        back, down = _timed(get)
    elif scheme == "three_copies":

        def put3():
            parallel([partial(view.write, c, f"{fid}/copy", data) for c in range(NUM_CSP)])

        _, up = _timed(put3)
        back, down = _timed(lambda: view.read(2, f"{fid}/copy"))
    else:
        ev = ctx.put(fid, data)
        up = ev["upload_ms"]
        back, down = ctx.rig.get(fid)
    items = [view.listing(c, f"{fid}/") for c in range(NUM_CSP)]
    stored = sum(s for it in items for _, s in it)
    objects = sum(len(it) for it in items)
    if stored <= 0 or sha256(back) != sha256(data):
        raise RuntimeError(f"{scheme}: nothing stored or read back differs")
    ctx.rig.drop(fid)
    return {"up": up, "down": down, "stored": stored, "objects": objects}


def run(ctx: RunContext) -> None:
    for size in ctx.params["sizes_mb"]:
        label = size_label(size)
        data = payload(size)
        got: dict[str, list[dict]] = {s: [] for s in SCHEMES}

        def one_round(measured: bool, data=data, got=got) -> None:
            order = ctx.rng.sample(SCHEMES, len(SCHEMES))
            for scheme in order:
                r = _one(ctx, scheme, data)
                if measured:
                    got[scheme].append(r)

        repeat(ctx.params["warmup"], 0, lambda: one_round(False))
        repeat(ctx.params["reps"], 0, lambda: one_round(True))
        for scheme in SCHEMES:
            rs = got[scheme]
            outages, collude = DESIGN[scheme]
            ctx.summary[f"{scheme}[{label}]"] = {
                "stored_per_file_byte": rs[0]["stored"] / len(data),
                "objects_written": rs[0]["objects"],
                "upload_ms": summarize([r["up"] for r in rs]),
                "download_ms": summarize([r["down"] for r in rs]),
                "cloud_outages_a_read_survives": outages,
                "clouds_that_must_collude_to_read": collude,
            }
