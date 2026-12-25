"""V01 (was T01) Placement. What each cloud really holds, over a fine grid of file sizes.

For every file the three clouds are listed after the upload. Measured: bytes at each cloud, the
largest share of the stored bytes any one cloud holds (f_max), the Herfindahl index of the three
shares (1/3 is the even split, 1 is a single holder), and the number of clouds that alone hold
enough shards (6) or shares (2) to rebuild. The deterministic part (object sizes) needs only a few
files per size, so the grid is wide and the file count per size is small.
"""

from core.constants import NUM_CSP, RS_K, SHAMIR_K
from experiments.harness import (
    GRID_MB,
    RunContext,
    payload_bytes,
    shard_size,
    size_label,
    sizes_in_bytes,
)
from experiments.models import f_max, hhi
from experiments.stats import proportion, summarize

ID = "V01_placement"
TITLE = "Objects and bytes held by each cloud"
GOAL = "sovereignty"
PLANS = {
    "pilot": {"exponents": [10, 16, 20], "files_per_size": 2},
    "thesis": {"exponents": list(range(10, 28)), "files_per_size": 10},
    "large": {"exponents": [28, 29, 30], "files_per_size": 3},
    "grid": {"sizes_mb": GRID_MB, "files_per_size": 3},
}
DEFAULTS = PLANS["pilot"]


def run(ctx: RunContext) -> None:
    fmax_all: list[float] = []
    hhi_all: list[float] = []
    wrong_size = able_alone = checked = 0
    for n in sizes_in_bytes(ctx.params):
        label = size_label(n / (1 << 20))
        for rep in range(ctx.params["files_per_size"]):
            fid = ctx.rig.new_id("v01")
            ev = ctx.put(fid, payload_bytes(n), detail=rep == 0)
            per = [c["bytes"] for c in ev["clouds"]]
            fmax_all.append(f_max(per))
            hhi_all.append(hhi(per))
            for c in ev["clouds"]:
                checked += 1
                able_alone += c["shards"] >= RS_K or c["shares"] >= SHAMIR_K
                wrong_size += c["bytes"] < 3 * shard_size(n)
            ctx.row(
                size=label,
                size_bytes=n,
                **{f"bytes_{c['cloud']}": c["bytes"] for c in ev["clouds"]},
                total_bytes=sum(per),
                f_max=round(f_max(per), 6),
                hhi=round(hhi(per), 6),
                shards_per_cloud=[c["shards"] for c in ev["clouds"]],
                shares_per_cloud=[c["shares"] for c in ev["clouds"]],
            )
            ctx.rig.drop(fid)
    ctx.summary["clouds"] = NUM_CSP
    ctx.summary["files"] = len(fmax_all)
    ctx.summary["cloud_listings_checked"] = checked
    ctx.summary["clouds_holding_enough_to_rebuild_alone"] = proportion(able_alone, checked)
    ctx.summary["f_max"] = summarize(fmax_all) | {"even_split": 1 / NUM_CSP}
    ctx.summary["hhi"] = summarize(hhi_all) | {"even_split": 1 / NUM_CSP}
    ctx.summary["listings_smaller_than_3_shards"] = wrong_size
