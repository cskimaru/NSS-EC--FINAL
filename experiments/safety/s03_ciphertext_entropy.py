"""S03 (was T05) Entropy.

Stored shards must look like random noise although the file is highly regular."""

import math
from collections import Counter

from core.constants import RS_N, SHARDS_PER_CSP
from experiments.harness import MB, RunContext

ID = "S03_ciphertext_entropy"
TITLE = "Shannon entropy of the objects stored at the clouds"
GOAL = "safety"
DEFAULTS = {"sizes_mb": [1, 10], "reps": 3}


def entropy(blob: bytes) -> float:
    n = len(blob)
    return -sum(c / n * math.log2(c / n) for c in Counter(blob).values())


def run(ctx: RunContext) -> None:
    worst = 8.0
    gap = 0.0  # largest shortfall against the entropy a truly random object of that size has
    plain_worst = 0.0
    line = b"NSS-EC confidential record 0123456789 salary payroll ledger\n"
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            n = int(size * MB)
            data = (line * (n // len(line) + 1))[:n]
            fid = ctx.rig.new_id("t05")
            ctx.put(fid, data)
            h_plain = entropy(data)
            plain_worst = max(plain_worst, h_plain)
            for i in range(RS_N):
                blob = ctx.rig.view.read(i // SHARDS_PER_CSP, f"{fid}/shard_{i}")
                h = entropy(blob)
                expected = 8 - 255 / (2 * len(blob) * math.log(2))
                gap = max(gap, expected - h)
                worst = min(worst, h)
                ctx.row(
                    size_mb=size,
                    rep=rep,
                    shard=i,
                    cloud=i // SHARDS_PER_CSP,
                    shard_bytes=len(blob),
                    entropy_bits_per_byte=round(h, 5),
                    random_object_expected=round(expected, 5),
                    plaintext_entropy=round(h_plain, 5),
                )
    ctx.summary = {
        "min_shard_entropy": round(worst, 5),
        "max_plaintext_entropy": round(plain_worst, 5),
    }
    ctx.summary["largest_shortfall_vs_random"] = round(gap, 5)
    ctx.verdict = "PASS" if gap < 0.005 else "FAIL"
