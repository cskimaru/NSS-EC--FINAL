"""Key service: makes M and derives every key. The only service that talks to the owner HSM.

It returns derived keys to the orchestrator over the local bus and never returns the owner key K.
"""

from core import keys
from core.constants import RS_N

from .bus import Service


def build(owner: keys.OwnerTagProvider) -> Service:
    def new_master(meta, payload):
        return {"master": keys.new_master_key().hex()}, b""

    def derive(meta, payload):
        root = keys.derive_root(bytes.fromhex(meta["master"]), owner.tag(meta["file_id"]))
        wanted = meta.get("indices", list(range(RS_N)))
        return {
            "keys": [keys.shard_key(root, i).hex() for i in wanted],
            "integrity_key": keys.integrity_key(root).hex(),
        }, b""

    return Service("key", {"new_master": new_master, "derive": derive})
