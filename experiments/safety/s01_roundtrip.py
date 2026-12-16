"""S01 (was T14) Round trip.

A file goes to the three clouds, comes back, and the hash must match."""

from experiments.harness import RunContext, mbps, payload, sha256

ID = "S01_roundtrip"
TITLE = "Round trip on the real clouds"
GOAL = "safety"
DEFAULTS = {"sizes_mb": [1, 10, 100], "reps": 3}


def run(ctx: RunContext) -> None:
    ok = total = 0
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            data = payload(size)
            fid = ctx.rig.new_id("t14")
            ev = ctx.put(fid, data)
            back, down_ms = ctx.rig.get(fid)
            match = sha256(back) == sha256(data)
            ok, total = ok + match, total + 1
            ctx.row(
                size_mb=size,
                rep=rep,
                upload_ms=round(ev["upload_ms"], 1),
                download_ms=round(down_ms, 1),
                upload_mb_s=round(mbps(len(data), ev["upload_ms"]), 2),
                download_mb_s=round(mbps(len(data), down_ms), 2),
                sha256_match=match,
                bytes_on_clouds=ev["bytes_on_clouds"],
            )
    ctx.summary = {"round_trips": total, "hash_matches": ok}
    ctx.verdict = "PASS" if ok == total else "FAIL"
