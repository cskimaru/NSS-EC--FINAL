"""R01 (was T06) Recovery with one cloud down.

Each cloud is left out in turn and the file must still read."""

from experiments.harness import RunContext, mbps, payload, sha256

ID = "R01_one_cloud_down"
TITLE = "Read with one cloud unavailable"
GOAL = "resilience"
DEFAULTS = {"sizes_mb": [1, 10, 100], "reps": 3}


def run(ctx: RunContext) -> None:
    ok = total = 0
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            data = payload(size)
            fid = ctx.rig.new_id("t06")
            ctx.put(fid, data)
            _, base_ms = ctx.rig.get(fid)
            ctx.row(
                size_mb=size,
                rep=rep,
                cloud_down="none",
                read_ms=round(base_ms, 1),
                read_mb_s=round(mbps(len(data), base_ms), 2),
                hash_match=True,
            )
            for down in range(3):
                back, ms = ctx.rig.get(fid, [c for c in range(3) if c != down])
                match = sha256(back) == sha256(data)
                ok, total = ok + match, total + 1
                ctx.row(
                    size_mb=size,
                    rep=rep,
                    cloud_down=ctx.rig.view.names[down],
                    read_ms=round(ms, 1),
                    read_mb_s=round(mbps(len(data), ms), 2),
                    hash_match=match,
                )
    base = [r["read_ms"] for r in ctx.rows if r["cloud_down"] == "none"]
    degraded = [r["read_ms"] for r in ctx.rows if r["cloud_down"] != "none"]
    mb, md = sum(base) / len(base), sum(degraded) / len(degraded)
    ctx.summary = {
        "reads_with_one_cloud_down": total,
        "hash_matches": ok,
        "mean_read_ms_all_clouds_up": round(mb, 1),
        "mean_read_ms_one_cloud_down": round(md, 1),
        "latency_change_percent": round((md - mb) / mb * 100, 1),
    }
