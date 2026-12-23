"""R02 (was T08) Read with two clouds unavailable.

Two clouds are excluded in turn. Fewer than 6 shards and fewer than 2 shares remain, so the read
must return an error. Measured: plaintext bytes returned (the design says 0), how many of the
reads ended in an error, and the time until the error (ms).
"""

import time

from experiments.harness import RunContext, payload
from experiments.stats import proportion

ID = "R02_two_clouds_down"
TITLE = "Read with two clouds unavailable"
GOAL = "resilience"
PLANS = {
    "pilot": {"sizes_mb": [1], "reps": 3},
    "thesis": {"sizes_mb": [1 / 1024 * 64, 1, 16], "reps": 50},
}
DEFAULTS = PLANS["pilot"]


def run(ctx: RunContext) -> None:
    from experiments.stats import summarize

    errors = total = released = 0
    times: list[float] = []
    for size in ctx.params["sizes_mb"]:
        fid = ctx.rig.new_id("r02")
        ctx.put(fid, payload(size))
        for _ in range(ctx.params["reps"]):
            for alive in range(3):
                total += 1
                t0 = time.perf_counter_ns()
                try:
                    back, _ = ctx.rig.get(fid, [alive])
                    released += len(back)
                except Exception:
                    errors += 1
                times.append((time.perf_counter_ns() - t0) / 1e6)
        ctx.rig.drop(fid)
    ctx.summary["reads_ending_in_an_error"] = proportion(errors, total) | {"attempts": total}
    ctx.summary["plaintext_bytes_returned"] = released
    ctx.summary["time_until_error_ms"] = summarize(times, "ms")
