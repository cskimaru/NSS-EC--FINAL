"""S02 (was T15) Tamper detection. One byte of a stored object is changed, then the file is read.

Every object is attacked at three places (nonce, middle of ciphertext, tag). A read must never
return the wrong data. Shards 6 to 8 are reached by reading with cloud 0 excluded.
"""

import json

from core.constants import NONCE_LEN, NUM_CSP, RS_N, SHARDS_PER_CSP
from experiments.harness import RunContext, payload

ID = "S02_tamper_detection"
TITLE = "One-byte tamper detection at the clouds"
GOAL = "safety"
DEFAULTS = {"sizes_mb": [1], "reps": 1}


def _flip(blob: bytes, pos: int) -> bytes:
    out = bytearray(blob)
    out[pos] ^= 0x01
    return bytes(out)


def _attempt(
    ctx: RunContext, fid: str, data: bytes, available: list[int] | None
) -> tuple[bool, str]:
    try:
        back, _ = ctx.rig.get(fid, available)
    except Exception as exc:
        return True, type(exc).__name__
    return back != data, "returned wrong data" if back != data else "returned original"


def run(ctx: RunContext) -> None:
    attacks = detected = silent_wrong = 0
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            data = payload(size)
            fid = ctx.rig.new_id("t15")
            ctx.put(fid, data)
            view = ctx.rig.view
            for i in range(RS_N):
                csp, name = i // SHARDS_PER_CSP, f"{fid}/shard_{i}"
                original = view.read(csp, name)
                avail = [0, 1, 2] if i < 6 else [1, 2]
                for where, pos in (
                    ("nonce", 0),
                    ("ciphertext", NONCE_LEN + (len(original) - NONCE_LEN) // 2),
                    ("tag", len(original) - 1),
                ):
                    view.write(csp, name, _flip(original, pos))
                    try:
                        caught, how = _attempt(ctx, fid, data, avail)
                    finally:
                        view.write(csp, name, original)
                    attacks, detected = attacks + 1, detected + caught
                    if how == "returned wrong data":
                        silent_wrong += 1
                    ctx.row(
                        size_mb=size,
                        rep=rep,
                        target=f"shard_{i}",
                        cloud=csp,
                        where=where,
                        detected=caught,
                        outcome=how,
                    )
            for j in range(NUM_CSP):
                name = f"{fid}/share_{j}"
                original = view.read(j, name)
                rec = json.loads(original)
                rec["y"] = hex(int(rec["y"], 16) ^ 1)
                view.write(j, name, json.dumps(rec, sort_keys=True).encode())
                try:
                    caught, how = _attempt(ctx, fid, data, [0, 1, 2] if j < 2 else [1, 2])
                finally:
                    view.write(j, name, original)
                attacks, detected = attacks + 1, detected + caught
                silent_wrong += how == "returned wrong data"
                ctx.row(
                    size_mb=size,
                    rep=rep,
                    target=f"share_{j}",
                    cloud=j,
                    where="share value",
                    detected=caught,
                    outcome=how,
                )
            back, _ = ctx.rig.get(fid)
            ctx.row(
                size_mb=size,
                rep=rep,
                target="restored file",
                detected=None,
                outcome="intact after restore" if back == data else "NOT INTACT",
            )
    ctx.summary = {
        "attacks": attacks,
        "detected": detected,
        "detection_rate": detected / attacks if attacks else 0,
        "silent_wrong_data": silent_wrong,
        "upper_95pct_bound_on_miss_rate": round(3 / attacks, 5)
        if detected == attacks and attacks
        else None,
    }
