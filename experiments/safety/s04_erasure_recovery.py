"""S04 (was T04) Erasure coding. Any 6 of 9 shards rebuild the data, 5 do not."""

from itertools import combinations

from core import erasure
from core.constants import RS_K, RS_N
from experiments.harness import RunContext, payload, sha256

ID = "S04_erasure_recovery"
TITLE = "RS(9,6) recovery from every shard combination"
GOAL = "safety"
DEFAULTS = {"sizes_mb": [1, 10], "reps": 1}


def run(ctx: RunContext) -> None:
    ok6 = bad6 = rejected5 = wrong5 = 0
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            data = payload(size)
            fid = ctx.rig.new_id("t04")
            ev = ctx.put(fid, data)
            shards, padding = erasure.encode(data)
            for combo in combinations(range(RS_N), RS_K):
                same = erasure.decode([shards[i] for i in combo], list(combo), padding) == data
                ok6, bad6 = ok6 + same, bad6 + (not same)
            for combo in combinations(range(RS_N), RS_K - 1):
                try:
                    out = erasure.decode([shards[i] for i in combo], list(combo), padding)
                    wrong5 += out == data
                except Exception:
                    rejected5 += 1
            for down in ([], [0], [1], [2], [0, 1], [0, 2], [1, 2]):
                up = [c for c in range(3) if c not in down]
                try:
                    back, ms = ctx.rig.get(fid, up)
                    result, got = "read", sha256(back) == sha256(data)
                except Exception as exc:
                    result, got, ms = type(exc).__name__, False, 0.0
                ctx.row(
                    size_mb=size,
                    rep=rep,
                    clouds_down=down,
                    outcome=result,
                    hash_match=got,
                    read_ms=round(ms, 1),
                    bytes_on_clouds=ev["bytes_on_clouds"],
                )
    ctx.summary = {
        "six_of_nine_ok": ok6,
        "six_of_nine_failed": bad6,
        "five_of_nine_rejected": rejected5,
        "five_of_nine_returned_data": wrong5,
        "upper_95pct_bound_on_six_of_nine_failure_rate": round(3 / ok6, 6)
        if bad6 == 0 and ok6
        else None,
    }
