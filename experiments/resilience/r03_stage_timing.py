"""R03 (was T03) Pipeline overhead.

Time of the CPU stages, the upload to the clouds, and the download."""

import time

from experiments.harness import RunContext, mbps, payload, sha256

ID = "R03_stage_timing"
TITLE = "Time per stage of the pipeline"
GOAL = "resilience"
DEFAULTS = {"sizes_mb": [1, 10, 100], "reps": 3}


def run(ctx: RunContext) -> None:
    orch = ctx.rig.orch
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            data = payload(size)
            fid = ctx.rig.new_id("t03")
            t0 = time.perf_counter()
            blobs = orch.prepare(fid, data)
            prep = (time.perf_counter() - t0) * 1000
            t1 = time.perf_counter()
            orch.store(blobs, parallel=True)
            store = (time.perf_counter() - t1) * 1000
            ev = ctx.rig.evidence(fid, len(data))
            ctx.evidence.append({"file_id": fid, "data_bytes": len(data), "clouds": ev})
            back, down = ctx.rig.get(fid)
            ctx.row(
                size_mb=size,
                rep=rep,
                prepare_ms=round(prep, 1),
                store_ms=round(store, 1),
                download_ms=round(down, 1),
                prepare_mb_s=round(mbps(len(data), prep), 2),
                store_mb_s=round(mbps(len(data), store), 2),
                bytes_on_clouds=sum(c["bytes"] for c in ev),
                hash_match=sha256(back) == sha256(data),
            )
    n = len(ctx.rows)
    ctx.summary = {
        "mean_prepare_ms": round(sum(r["prepare_ms"] for r in ctx.rows) / n, 1),
        "mean_store_ms": round(sum(r["store_ms"] for r in ctx.rows) / n, 1),
        "mean_download_ms": round(sum(r["download_ms"] for r in ctx.rows) / n, 1),
        "runs": n,
    }
