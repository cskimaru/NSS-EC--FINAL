"""S02 (was T15) Tamper detection. One bit of a stored object is changed, then the file is read.

Every stratum (nonce, ciphertext, tag of each shard, each share) gets the same number of trials at
random byte positions. A detection is a refused read or a different result. Two substitution
attacks are added: swapping two shards of one file, and moving a shard from one file into another.
Measures: detected out of attacked per stratum with the exact interval and the upper bound when
nothing was missed, bytes of plaintext released on a modified object, time to detection (ms).
"""

import time

from core.constants import NONCE_LEN, NUM_CSP, RS_N, SHARDS_PER_CSP, TAG_LEN
from experiments.harness import RunContext, payload, size_label
from experiments.stats import proportion

ID = "S02_tamper_detection"
TITLE = "One-bit tamper detection at the clouds"
GOAL = "safety"
PLANS = {
    "pilot": {"sizes_mb": [1], "files": 1, "trials_per_object": 3, "substitutions": 3},
    "thesis": {"sizes_mb": [1], "files": 6, "trials_per_object": 102, "substitutions": 30},
}
DEFAULTS = PLANS["pilot"]
REGIONS = ("nonce", "ciphertext", "tag")


def _flip(blob: bytes, pos: int, bit: int) -> bytes:
    out = bytearray(blob)
    out[pos] ^= 1 << bit
    return bytes(out)


def _position(rng, region: str, n: int) -> int:
    if region == "nonce":
        return rng.randrange(NONCE_LEN)
    if region == "tag":
        return n - TAG_LEN + rng.randrange(TAG_LEN)
    return NONCE_LEN + rng.randrange(n - NONCE_LEN - TAG_LEN)


def _attempt(
    ctx: RunContext, fid: str, data: bytes, avail: list[int]
) -> tuple[bool, str, int, float]:
    """Returns (detected, outcome, plaintext bytes released, milliseconds until the answer)."""
    t0 = time.perf_counter_ns()
    try:
        back = ctx.rig.orch.download(fid, avail)
    except Exception as exc:
        return True, type(exc).__name__, 0, (time.perf_counter_ns() - t0) / 1e6
    ms = (time.perf_counter_ns() - t0) / 1e6
    if back == data:
        return False, "returned original", 0, ms
    return True, "returned different data", len(back), ms


def run(ctx: RunContext) -> None:
    view, rng = ctx.rig.view, ctx.rng
    counts: dict[str, list[int]] = {}
    times: list[float] = []
    released = 0

    def record(stratum: str, detected: bool) -> None:
        d, n = counts.setdefault(stratum, [0, 0])
        counts[stratum] = [d + detected, n + 1]

    per_file = max(1, ctx.params["trials_per_object"] // ctx.params["files"])
    for size in ctx.params["sizes_mb"]:
        label = size_label(size)
        fids: list[tuple[str, bytes]] = []
        for _ in range(ctx.params["files"]):
            data = payload(size)
            fid = ctx.rig.new_id("s02")
            ctx.put(fid, data)
            fids.append((fid, data))
            for i in range(RS_N):
                csp, name = i // SHARDS_PER_CSP, f"{fid}/shard_{i}"
                original = view.read(csp, name)
                avail = [0, 1, 2] if i < 6 else [1, 2]
                for t in range(per_file):
                    region = REGIONS[t % 3]
                    pos = _position(rng, region, len(original))
                    view.write(csp, name, _flip(original, pos, rng.randrange(8)))
                    try:
                        det, how, rel, ms = _attempt(ctx, fid, data, avail)
                    finally:
                        view.write(csp, name, original)
                    released += rel
                    times.append(ms)
                    record(f"shard_{i}:{region}", det)
                    record(f"all_shards:{region}", det)
                    if not det or rel:
                        ctx.row(
                            size=label, target=f"shard_{i}", region=region, byte=pos, outcome=how
                        )
            for j in range(NUM_CSP):
                name = f"{fid}/share_{j}"
                original = view.read(j, name)
                avail = [0, 1, 2] if j < 2 else [1, 2]
                for _t in range(per_file):
                    pos = rng.randrange(len(original))
                    view.write(j, name, _flip(original, pos, rng.randrange(8)))
                    try:
                        det, how, rel, ms = _attempt(ctx, fid, data, avail)
                    finally:
                        view.write(j, name, original)
                    released += rel
                    times.append(ms)
                    record(f"share_{j}", det)
                    record("all_shares", det)
                    if not det or rel:
                        ctx.row(size=label, target=f"share_{j}", byte=pos, outcome=how)
        # substitution attacks
        for _ in range(ctx.params["substitutions"]):
            fid, data = fids[0]
            i, j = rng.sample(range(6), 2)
            ci, cj = i // SHARDS_PER_CSP, j // SHARDS_PER_CSP
            a, b = view.read(ci, f"{fid}/shard_{i}"), view.read(cj, f"{fid}/shard_{j}")
            view.write(ci, f"{fid}/shard_{i}", b)
            view.write(cj, f"{fid}/shard_{j}", a)
            try:
                det, how, rel, _ms = _attempt(ctx, fid, data, [0, 1, 2])
            finally:
                view.write(ci, f"{fid}/shard_{i}", a)
                view.write(cj, f"{fid}/shard_{j}", b)
            released += rel
            record("swap_two_shards_of_one_file", det)
        if len(fids) > 1:
            for _ in range(ctx.params["substitutions"]):
                (fa, _da), (fb, db) = fids[0], fids[1]
                i = rng.randrange(6)
                c = i // SHARDS_PER_CSP
                foreign = view.read(c, f"{fa}/shard_{i}")
                own = view.read(c, f"{fb}/shard_{i}")
                view.write(c, f"{fb}/shard_{i}", foreign)
                try:
                    det, how, rel, _ms = _attempt(ctx, fb, db, [0, 1, 2])
                finally:
                    view.write(c, f"{fb}/shard_{i}", own)
                released += rel
                record("move_shard_from_another_file", det)
        for fid, data in fids:
            back, _ = ctx.rig.get(fid)
            ctx.summary[f"restored_intact[{fid[-8:]}]"] = back == data
    for stratum, (d, n) in sorted(counts.items()):
        missed = proportion(n - d, n)
        if stratum.startswith("shard_"):
            ctx.row(stratum=stratum, trials=n, detected=d, missed=n - d)
            continue
        ctx.summary[f"detection[{stratum}]"] = {
            "trials": n,
            "detected": d,
            "missed": n - d,
            "miss_rate_95_interval": [
                missed["clopper_pearson_95_low"],
                missed["clopper_pearson_95_high"],
            ],
            "upper_95_bound_on_miss_rate": missed.get("upper_95_bound_on_rate_if_zero_events"),
        }
    ctx.summary["plaintext_bytes_released_on_a_modified_object"] = released
    ctx.stat("time_until_answer_ms", times, "ms")
