"""S04 (was T04) Erasure recovery census.

All 2^9 = 512 subsets of shards are tried for each file. The design predicts that exactly the 130
subsets with at least 6 shards decode and that none of the other 382 do. Decoding uses the first
six shards of a larger subset. The eight cloud outage sets are also read through the real clouds.
Decode time is reported against the number of missing data shards (0 to 3) for six-shard subsets.
"""

import time
from itertools import combinations

from core import erasure
from core.constants import NUM_CSP, RS_K, RS_N
from experiments.harness import GRID_MB, LADDER_MB, RunContext, payload, sha256, size_label
from experiments.stats import proportion

ID = "S04_erasure_recovery"
TITLE = "RS(9,6) recovery census over every shard subset"
GOAL = "safety"
PLANS = {
    "pilot": {"sizes_mb": [LADDER_MB[1]], "files": 2},
    "thesis": {"sizes_mb": [LADDER_MB[1], 1, 16], "files": 30},
    "large": {"sizes_mb": [256, 512, 1024], "files": 2},
    "grid": {"sizes_mb": GRID_MB, "files": 1},
}
DEFAULTS = PLANS["pilot"]


def run(ctx: RunContext) -> None:
    decoded = {k: [0, 0] for k in range(RS_N + 1)}  # subset size -> [decoded ok, tried]
    decode_ms: dict[int, list[float]] = {0: [], 1: [], 2: [], 3: []}
    outage: dict[str, list[int]] = {}
    for size in ctx.params["sizes_mb"]:
        for _ in range(ctx.params["files"]):
            data = payload(size)
            fid = ctx.rig.new_id("s04")
            ctx.put(fid, data)
            shards, padding = erasure.encode(data)
            for k in range(RS_N + 1):
                for combo in combinations(range(RS_N), k):
                    t0 = time.perf_counter_ns()
                    try:
                        ok = (
                            erasure.decode([shards[i] for i in combo], list(combo), padding) == data
                        )
                    except Exception:
                        ok = False
                    ms = (time.perf_counter_ns() - t0) / 1e6
                    decoded[k][0] += ok
                    decoded[k][1] += 1
                    if k == RS_K and ok:
                        decode_ms[sum(1 for i in range(RS_K) if i not in combo)].append(ms)
            for down in range(1 << NUM_CSP):
                gone = [c for c in range(NUM_CSP) if down >> c & 1]
                up = [c for c in range(NUM_CSP) if c not in gone]
                try:
                    back, _ = ctx.rig.get(fid, up)
                    got = int(sha256(back) == sha256(data))
                except Exception:
                    got = 0
                key = "clouds_down=" + (",".join(ctx.rig.view.names[c] for c in gone) or "none")
                row = outage.setdefault(key, [0, 0])
                row[0] += got
                row[1] += 1
            ctx.rig.drop(fid)
    for k, (n_ok, n_all) in decoded.items():
        ctx.summary[f"subsets_with_{k}_shards"] = {
            "decoded": n_ok,
            "tried": n_all,
            "fraction": n_ok / n_all,
        }
    predicted = sum(decoded[k][1] for k in range(RS_K, RS_N + 1))
    ctx.summary["decoded_total"] = sum(decoded[k][0] for k in range(RS_K, RS_N + 1))
    ctx.summary["decodable_subsets_predicted"] = predicted
    ctx.summary["decoded_below_6_shards"] = sum(decoded[k][0] for k in range(RS_K))
    full = decoded[RS_K]
    ctx.summary["decode_failure_rate_6_shards"] = proportion(full[1] - full[0], full[1])
    for missing, values in decode_ms.items():
        if values:
            ctx.stat(f"decode_ms_{missing}_data_shards_missing", values, "ms")
    for key, (n_ok, n_all) in sorted(outage.items()):
        ctx.summary[f"cloud_read[{key}]"] = {"read_correctly": n_ok, "attempts": n_all}
    ctx.notes.append("sizes: " + ", ".join(size_label(s) for s in ctx.params["sizes_mb"]))
