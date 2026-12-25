"""R01 (was T06) Read with one cloud unavailable.

The unavailable cloud is excluded by the client before the read (fail-fast). A cloud that hangs
(fail-slow, timeouts) is a network condition and belongs to the netem experiment. Each cell is
a paired design: the baseline read (all clouds up) and the degraded read of the same file are
taken in random order, 50 pairs per cell in the thesis plan. Reported: median read time with a
95% interval for both, and the ratio of medians (degraded over baseline) with a bootstrap
interval, plus the count of reads whose SHA-256 differs.
"""

from experiments.harness import GRID_MB, LADDER_MB, RunContext, payload, sha256, size_label
from experiments.stats import proportion, ratio_of_medians, summarize

ID = "R01_one_cloud_down"
TITLE = "Read with one cloud unavailable"
GOAL = "resilience"
PLANS = {
    "pilot": {"sizes_mb": [1], "reps": 3, "warmup": 1},
    "thesis": {"sizes_mb": LADDER_MB[:4], "reps": 50, "warmup": 5},
    "large": {"sizes_mb": [256, 512, 1024], "reps": 10, "warmup": 1},
    "grid": {"sizes_mb": GRID_MB, "reps": 10, "warmup": 1},
}
DEFAULTS = PLANS["pilot"]


def run(ctx: RunContext) -> None:
    bad = total = 0
    for size in ctx.params["sizes_mb"]:
        label = size_label(size)
        data = payload(size)
        fid = ctx.rig.new_id("r01")
        ctx.put(fid, data)
        for down in range(3):
            up = [c for c in range(3) if c != down]
            base: list[float] = []
            deg: list[float] = []

            def pair(measured: bool, fid=fid, data=data, up=up, base=base, deg=deg) -> None:
                nonlocal bad, total
                order = ctx.rng.sample(["base", "degraded"], 2)
                for which in order:
                    back, ms = ctx.rig.get(fid, None if which == "base" else up)
                    if measured:
                        total += 1
                        bad += sha256(back) != sha256(data)
                        (base if which == "base" else deg).append(ms)

            for _ in range(ctx.params["warmup"]):
                pair(False)
            for _ in range(ctx.params["reps"]):
                pair(True)
            name = ctx.rig.view.names[down]
            ctx.summary[f"read_ms_all_up[{name}_pair][{label}]"] = summarize(base, "ms")
            ctx.summary[f"read_ms_{name}_down[{label}]"] = summarize(deg, "ms")
            ctx.summary[f"ratio_down_over_up[{name}][{label}]"] = ratio_of_medians(deg, base)
        ctx.rig.drop(fid)
    ctx.summary["reads_with_sha256_mismatch"] = proportion(bad, total)
