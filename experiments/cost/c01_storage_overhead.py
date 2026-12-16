"""C01 (was T10) Storage. Bytes really stored at each cloud against the size of the file."""

from core.constants import RS_K, RS_N
from experiments.harness import RunContext, payload

ID = "C01_storage_overhead"
TITLE = "Measured storage overhead"
GOAL = "cost"
DEFAULTS = {"sizes_mb": [1, 10, 100], "reps": 3}


def run(ctx: RunContext) -> None:
    worst_gap = 0.0
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            data = payload(size)
            fid = ctx.rig.new_id("t10")
            ev = ctx.put(fid, data)
            total = ev["bytes_on_clouds"]
            ratio = total / len(data)
            worst_gap = max(worst_gap, ratio - RS_N / RS_K)
            ctx.row(
                size_mb=size,
                rep=rep,
                file_bytes=len(data),
                total_bytes=total,
                overhead_ratio=round(ratio, 5),
                per_cloud_bytes={c["cloud"]: c["bytes"] for c in ev["clouds"]},
                objects=ev["objects_on_clouds"],
            )
    ctx.summary = {"ideal_ratio": RS_N / RS_K, "largest_excess_over_ideal": round(worst_gap, 6)}
    ctx.verdict = "MEASURED"
