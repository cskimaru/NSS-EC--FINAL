"""T02 Threshold and collusion. What clouds can do with everything they hold, without the owner key.

One cloud, any two clouds and all three clouds each try to rebuild the data from the bytes they
hold. They know the format and the algorithms. They do not have K, so they guess K' (a zero tag
and a random tag). Every attempt must fail. The owner path is the control and must succeed.
"""

import os
from itertools import combinations

from core import aead, keys, layout, shamir
from core.constants import NUM_CSP, SHARDS_PER_CSP
from experiments.harness import RunContext, payload, sha256

ID = "T02_threshold"
TITLE = "Collusion of clouds without the owner key"
GOAL = "sovereignty"
DEFAULTS = {"sizes_mb": [1, 10], "reps": 1}


def _open_all(fid: str, held: dict[int, bytes], master: bytes, tag: bytes) -> tuple[int, int]:
    """Try to open every held shard under (master, tag). Returns (attempts, opened)."""
    root = keys.derive_root(master, tag)
    tried = opened = 0
    for i, blob in held.items():
        nonce, ct = layout.unpack_shard(blob)
        tried += 1
        try:
            aead.open_(keys.shard_key(root, i), nonce, ct, keys.shard_aad(fid, i))
            opened += 1
        except Exception:
            pass
    return tried, opened


def run(ctx: RunContext) -> None:
    view = ctx.rig.view
    attempts = opened = 0
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            data = payload(size)
            fid = ctx.rig.new_id("t02")
            ctx.put(fid, data)
            shard_of = {
                i: view.read(i // SHARDS_PER_CSP, f"{fid}/shard_{i}") for i in range(3 * NUM_CSP)
            }
            share_of = {
                j: layout.unpack_share(view.read(j, f"{fid}/share_{j}")) for j in range(NUM_CSP)
            }
            for k in (1, 2, 3):
                for group in combinations(range(NUM_CSP), k):
                    held = {i: b for i, b in shard_of.items() if i // SHARDS_PER_CSP in group}
                    pairs = [(share_of[j].x, share_of[j].y) for j in group]
                    try:
                        master = shamir.reconstruct(pairs)
                        rebuilt_master = True
                    except Exception:
                        master, rebuilt_master = os.urandom(32), False
                    t = o = 0
                    for tag in (bytes(32), os.urandom(32)):
                        dt, do = _open_all(fid, held, master, tag)
                        t, o = t + dt, o + do
                    attempts, opened = attempts + t, opened + o
                    ctx.row(
                        size_mb=size,
                        rep=rep,
                        clouds_colluding=[ctx.rig.view.names[g] for g in group],
                        shards_held=len(held),
                        shares_held=len(group),
                        master_key_rebuilt=rebuilt_master,
                        decrypt_attempts=t,
                        decrypted=o,
                    )
            back, _ = ctx.rig.get(fid)
            ctx.row(
                size_mb=size,
                rep=rep,
                clouds_colluding="owner path (control)",
                shards_held=6,
                shares_held=2,
                master_key_rebuilt=True,
                decrypt_attempts=1,
                decrypted=int(sha256(back) == sha256(data)),
            )
    ctx.summary = {"adversary_attempts": attempts, "adversary_successes": opened}
    ctx.verdict = "PASS" if opened == 0 else "FAIL"
