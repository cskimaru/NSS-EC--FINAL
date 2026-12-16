"""V01 (was T01) Placement. What each cloud really holds after an upload, with sizes in bytes."""

from core.constants import NUM_CSP, RS_K, SHAMIR_K
from experiments.harness import RunContext, payload, shard_size

ID = "V01_placement"
TITLE = "Objects and bytes held by each cloud"
GOAL = "sovereignty"
DEFAULTS = {"sizes_mb": [1, 10, 100], "reps": 1}


def run(ctx: RunContext) -> None:
    all_ok = True
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            data = payload(size)
            fid = ctx.rig.new_id("t01")
            ev = ctx.put(fid, data)
            total = ev["bytes_on_clouds"]
            for csp, c in enumerate(ev["clouds"]):
                cannot_rebuild_alone = c["shards"] < RS_K and c["shares"] < SHAMIR_K
                all_ok &= cannot_rebuild_alone and c["shards"] == 3 and c["shares"] == 1
                ctx.row(
                    size_mb=size,
                    rep=rep,
                    cloud=c["cloud"],
                    cloud_index=csp,
                    shards=c["shards"],
                    shares=c["shares"],
                    bytes=c["bytes"],
                    share_of_total=round(c["bytes"] / total, 4),
                    expected_shard_bytes=shard_size(len(data)),
                    holds_enough_alone=not cannot_rebuild_alone,
                )
    shares = [r["share_of_total"] for r in ctx.rows]
    ctx.summary = {
        "clouds": NUM_CSP,
        "objects_checked": len(ctx.rows),
        "clouds_able_to_rebuild_alone": sum(r["holds_enough_alone"] for r in ctx.rows),
        "smallest_share_of_total": min(shares),
        "largest_share_of_total": max(shares),
    }
