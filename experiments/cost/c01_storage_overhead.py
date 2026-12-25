"""C01 (was T10) Storage. Bytes stored at the clouds against the size of the file.

The model is B(S) = 9 * (ceil(S/6) + 28) + the 3 share objects. Every file is stored, the
three clouds are listed, and the measured total is set against the model for the same share
bytes. Measured: stored bytes, stored bytes per file byte, the gap to the model in bytes, and the
fixed part (28 bytes per shard, the shares) that makes small files expensive.
"""

from core.constants import RS_K, RS_N
from experiments.harness import (
    GRID_MB,
    RunContext,
    payload_bytes,
    shard_size,
    size_label,
    sizes_in_bytes,
)
from experiments.stats import summarize

ID = "C01_storage_overhead"
TITLE = "Measured storage overhead against the model"
GOAL = "cost"
PLANS = {
    "pilot": {"exponents": [10, 16, 20], "files_per_size": 2},
    "thesis": {"exponents": list(range(10, 28)), "files_per_size": 10},
    "large": {"exponents": [28, 29, 30], "files_per_size": 3},
    "grid": {"sizes_mb": GRID_MB, "files_per_size": 3},
}
DEFAULTS = PLANS["pilot"]


def run(ctx: RunContext) -> None:
    gaps: list[float] = []
    for n in sizes_in_bytes(ctx.params):
        ratios: list[float] = []
        for _rep in range(ctx.params["files_per_size"]):
            fid = ctx.rig.new_id("c01")
            ev = ctx.put(fid, payload_bytes(n), detail=True)
            total = ev["bytes_on_clouds"]
            share_bytes = sum(
                o["bytes"]
                for c in ev["clouds"]
                for o in c["objects_detail"]
                if "/share_" in o["name"]
            )
            model = RS_N * shard_size(n) + share_bytes
            gaps.append(total - model)
            ratios.append(total / n)
            ctx.row(
                size=size_label(n / (1 << 20)),
                size_bytes=n,
                stored_bytes=total,
                model_bytes=model,
                gap_bytes=total - model,
                stored_per_file_byte=round(total / n, 6),
                objects=ev["objects_on_clouds"],
            )
            ctx.rig.drop(fid)
        ctx.summary[f"stored_per_file_byte[{size_label(n / (1 << 20))}]"] = summarize(ratios)
    ctx.summary["ideal_ratio_RS_9_6"] = RS_N / RS_K
    ctx.summary["measured_minus_model_bytes"] = {
        "min": min(gaps),
        "max": max(gaps),
        "files": len(gaps),
    }
