"""S01 (was T14) Round trip. Does every file come back bit-identical, and at what rate.

Measures: SHA-256 mismatches out of all round trips (count with exact interval), upload and
download wall time (ms) and goodput (MiB/s) per size and direction, as median with 95% interval,
IQR, p95 (p99 when n >= 299). Warm-up runs are discarded.
"""

from experiments.harness import (
    GRID_MB,
    LADDER_MB,
    RunContext,
    mbps,
    payload,
    repeat,
    sha256,
    size_label,
)
from experiments.stats import proportion

ID = "S01_roundtrip"
TITLE = "Round trip on the real clouds"
GOAL = "safety"
PLANS = {
    "pilot": {"sizes_mb": [1], "reps": 3, "warmup": 1},
    "thesis": {"sizes_mb": LADDER_MB, "reps": 50, "warmup": 5},
    "large": {"sizes_mb": [256, 512, 1024], "reps": 20, "warmup": 2},
    "grid": {"sizes_mb": GRID_MB, "reps": 20, "warmup": 2},
}
DEFAULTS = PLANS["pilot"]


def run(ctx: RunContext) -> None:
    mismatches = total = 0
    for size in ctx.params["sizes_mb"]:
        label = size_label(size)
        ups: list[float] = []
        downs: list[float] = []

        def once(measured: bool, size=size, label=label, ups=ups, downs=downs) -> None:
            nonlocal mismatches, total
            data = payload(size)
            fid = ctx.rig.new_id("s01")
            ev = ctx.put(fid, data) if measured else ctx.rig.put(fid, data)
            back, down_ms = ctx.rig.get(fid)
            ctx.rig.drop(fid)
            if not measured:
                return
            match = sha256(back) == sha256(data)
            mismatches, total = mismatches + (not match), total + 1
            ups.append(mbps(len(data), ev["upload_ms"]))
            downs.append(mbps(len(data), down_ms))
            ctx.row(
                size=label,
                size_bytes=len(data),
                upload_ms=round(ev["upload_ms"], 2),
                download_ms=round(down_ms, 2),
                upload_mib_s=round(ups[-1], 3),
                download_mib_s=round(downs[-1], 3),
                sha256_match=match,
            )

        repeat(ctx.params["warmup"], 0, lambda: once(False))
        repeat(ctx.params["reps"], 0, lambda: once(True))
        ctx.stat(f"upload_goodput_mib_s[{label}]", ups, "MiB/s")
        ctx.stat(f"download_goodput_mib_s[{label}]", downs, "MiB/s")
    ctx.summary["hash_mismatches"] = proportion(mismatches, total)
