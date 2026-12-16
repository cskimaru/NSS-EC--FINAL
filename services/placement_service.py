"""Placement service: decides which cloud stores which object, and which objects a read needs."""

from core import layout
from core.constants import NUM_CSP, RS_K, RS_N, SHAMIR_K

from .bus import Service


def build() -> Service:
    def plan(meta, payload):
        fid = meta["file_id"]
        objs = [
            {
                "kind": "shard",
                "index": i,
                "csp": layout.csp_of_shard(i),
                "name": layout.shard_object(fid, i),
            }
            for i in range(RS_N)
        ]
        objs += [
            {"kind": "share", "index": j, "csp": j, "name": layout.share_object(fid, j)}
            for j in range(NUM_CSP)
        ]
        return {"objects": objs}, b""

    def read_set(meta, payload):
        """Pick 6 shards and 2 shares from the clouds that answer."""
        fid, up = meta["file_id"], sorted(meta["available"])
        shards = [i for c in up for i in layout.shards_of_csp(c)][:RS_K]
        shares = up[:SHAMIR_K]
        if len(shards) < RS_K or len(shares) < SHAMIR_K:
            raise RuntimeError("not enough clouds available to read")
        return {
            "shards": [
                {"index": i, "csp": layout.csp_of_shard(i), "name": layout.shard_object(fid, i)}
                for i in shards
            ],
            "shares": [{"index": j, "csp": j, "name": layout.share_object(fid, j)} for j in shares],
        }, b""

    return Service("placement", {"plan": plan, "read_set": read_set})
