"""R04 (was T12) Parallel against sequential upload of the 12 objects.

The same prepared objects are uploaded both ways, in random order within each pair (a paired,
randomised block). Reported per size: median upload time for each mode with 95% interval and
the speedup, sequential time over parallel time, as a ratio of medians with a bootstrap interval.
"""

import time

from experiments.harness import GRID_MB, LADDER_MB, RunContext, payload, size_label
from experiments.stats import ratio_of_medians, summarize

ID = "R04_parallel_transfer"
TITLE = "Parallel and sequential transfer to the clouds"
GOAL = "resilience"
PLANS = {
    "pilot": {"sizes_mb": [1], "reps": 3, "warmup": 1},
    "thesis": {"sizes_mb": LADDER_MB[1:], "reps": 50, "warmup": 5},
    "large": {"sizes_mb": [256, 512, 1024], "reps": 20, "warmup": 2},
    "grid": {"sizes_mb": GRID_MB, "reps": 20, "warmup": 2},
}
DEFAULTS = PLANS["pilot"]


def run(ctx: RunContext) -> None:
    orch = ctx.rig.orch
    for size in ctx.params["sizes_mb"]:
        label = size_label(size)
        data = payload(size)
        par: list[float] = []
        seq: list[float] = []

        def pair(measured: bool, data=data, par=par, seq=seq) -> None:
            for parallel in ctx.rng.sample([True, False], 2):
                fid = ctx.rig.new_id("r04")
                blobs = orch.prepare(fid, data)
                t0 = time.perf_counter_ns()
                orch.store(blobs, parallel=parallel)
                ms = (time.perf_counter_ns() - t0) / 1e6
                if measured:
                    if not par and not seq:
                        ctx.evidence.append(
                            {
                                "file_id": fid,
                                "data_bytes": len(data),
                                "clouds": ctx.rig.evidence(fid, len(data)),
                            }
                        )
                    (par if parallel else seq).append(ms)
                ctx.rig.drop(fid)

        for _ in range(ctx.params["warmup"]):
            pair(False)
        for _ in range(ctx.params["reps"]):
            pair(True)
        ctx.summary[f"upload_ms_parallel[{label}]"] = summarize(par, "ms")
        ctx.summary[f"upload_ms_sequential[{label}]"] = summarize(seq, "ms")
        ctx.summary[f"speedup_sequential_over_parallel[{label}]"] = ratio_of_medians(
            seq, par, paired=True
        )
