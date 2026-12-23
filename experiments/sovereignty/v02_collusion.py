"""V02 (was T02) Collusion of clouds. What the bytes they hold are worth without the owner key.

A coalition of 1, 2 or 3 clouds takes everything it holds (its shards, and the shares it can
combine). It knows the format and the algorithms but not K, so each attempt guesses the owner tag
K' at random and derives a shard key. Per attempt the 256-bit guessed shard key is compared with
the true one (Hamming distance). For independent keys the distance is Binomial(256, 1/2), mean
128, standard deviation 8, which the chi-square goodness of fit tests. Each attempt also tries to
open one shard the coalition holds. The owner path is the control. Offline guessing succeeds with
probability at most q / 2^256 for q attempts, that bound is in the summary.
"""

from itertools import combinations

from core import aead, keys, layout, shamir
from core.constants import NUM_CSP, SHARDS_PER_CSP
from experiments.harness import RunContext, payload_bytes, sha256
from experiments.models import guessing_bound
from experiments.stats import hamming_gof, proportion

ID = "V02_collusion"
TITLE = "Collusion of clouds without the owner key"
GOAL = "sovereignty"
PLANS = {
    "pilot": {"attempts_per_coalition_size": 300, "files": 2, "file_bytes": 1 << 16},
    "thesis": {"attempts_per_coalition_size": 10000, "files": 5, "file_bytes": 1 << 16},
}
DEFAULTS = PLANS["pilot"]


def _hamming_bits(a: bytes, b: bytes) -> int:
    return (int.from_bytes(a, "big") ^ int.from_bytes(b, "big")).bit_count()


def run(ctx: RunContext) -> None:
    files = []
    for _ in range(ctx.params["files"]):
        data = payload_bytes(ctx.params["file_bytes"])
        fid = ctx.rig.new_id("v02")
        ctx.put(fid, data)
        shards = {
            i: ctx.rig.view.read(i // SHARDS_PER_CSP, f"{fid}/shard_{i}")
            for i in range(3 * NUM_CSP)
        }
        shares = {
            j: layout.unpack_share(ctx.rig.view.read(j, f"{fid}/share_{j}")) for j in range(NUM_CSP)
        }
        master = shamir.reconstruct([(shares[j].x, shares[j].y) for j in (0, 1)])
        truth = ctx.rig.orch.bus.call("key", "derive", {"file_id": fid, "master": master.hex()})[0]
        files.append((fid, data, shards, shares, truth["keys"]))
    rng = ctx.rng
    per_attempt = ctx.params["attempts_per_coalition_size"]
    for k in (1, 2, 3):
        groups = list(combinations(range(NUM_CSP), k))
        distances: list[int] = []
        opened = 0
        for t in range(per_attempt):
            fid, _data, shards, shares, true_keys = files[t % len(files)]
            group = groups[t % len(groups)]
            held = [i for i in shards if i // SHARDS_PER_CSP in group]
            if k >= 2:
                master = shamir.reconstruct([(shares[j].x, shares[j].y) for j in group[:2]])
            else:
                master = rng.randbytes(32)
            tag = rng.randbytes(32)
            root = keys.derive_root(master, tag)
            i = held[t % len(held)]
            guess = keys.shard_key(root, i)
            distances.append(_hamming_bits(guess, bytes.fromhex(true_keys[i])))
            nonce, ct = layout.unpack_shard(shards[i])
            try:
                aead.open_(guess, nonce, ct, keys.shard_aad(fid, i))
                opened += 1
            except Exception:
                pass
        gof = hamming_gof(distances)
        ctx.summary[f"coalition_of_{k}_clouds"] = {
            "attempts": per_attempt,
            "shards_held_per_file": 3 * k,
            "shares_held_per_file": k,
            "hamming_bits": gof,
            "shards_opened": proportion(opened, per_attempt),
            "bound_on_success_probability_q_over_2_pow_256": guessing_bound(per_attempt),
        }
        ctx.row(coalition_size=k, attempts=per_attempt, shards_opened=opened)
    for fid, data, *_ in files[:1]:
        back, _ = ctx.rig.get(fid)
        ctx.summary["owner_control_hash_match"] = sha256(back) == sha256(data)
