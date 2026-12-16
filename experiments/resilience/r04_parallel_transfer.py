"""R04 (was T12) Parallel against sequential upload of the 12 objects.

The order of the two is alternated."""

import time

from experiments.harness import RunContext, mbps, payload

ID = "R04_parallel_transfer"
TITLE = "Parallel and sequential transfer to the clouds"
GOAL = "resilience"
DEFAULTS = {"sizes_mb": [1, 10, 100], "reps": 5}


def run(ctx: RunContext) -> None:
    orch = ctx.rig.orch
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            data = payload(size)
            for parallel in (True, False) if rep % 2 == 0 else (False, True):
                fid = ctx.rig.new_id("t12")
                blobs = orch.prepare(fid, data)
                t0 = time.perf_counter()
                orch.store(blobs, parallel=parallel)
                ms = (time.perf_counter() - t0) * 1000
                ev = ctx.rig.evidence(fid, len(data))
                ctx.evidence.append({"file_id": fid, "data_bytes": len(data), "clouds": ev})
                ctx.row(
                    size_mb=size,
                    rep=rep,
                    mode="parallel" if parallel else "sequential",
                    store_ms=round(ms, 1),
                    store_mb_s=round(mbps(len(data), ms), 2),
                    bytes_on_clouds=sum(c["bytes"] for c in ev),
                )
    for mode in ("parallel", "sequential"):
        rates = [r["store_mb_s"] for r in ctx.rows if r["mode"] == mode]
        ctx.summary[f"mean_{mode}_mb_s"] = round(sum(rates) / len(rates), 2)
