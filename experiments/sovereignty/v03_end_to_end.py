"""V03 (was T17) Sovereignty on the real clouds, end to end.

Checks (a) no plain hash or plaintext fragment is stored at any cloud, (b) the owner reads with
any one cloud down, (c) the owner cannot read with two clouds down and gets an error, never wrong
data, (d) where the bytes sit by jurisdiction. Destroying K is not run here because it would
destroy the owner key in the token. That case is covered on in-memory clouds in tests/sovereignty.
"""

import hashlib

from core.constants import NUM_CSP
from experiments.harness import RunContext, payload

ID = "V03_end_to_end"
TITLE = "Sovereignty properties on the real clouds"
GOAL = "sovereignty"
DEFAULTS = {"sizes_mb": [1, 10], "reps": 1}


def run(ctx: RunContext) -> None:
    view = ctx.rig.view
    failures = 0
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            data = payload(size)
            fid = ctx.rig.new_id("t17")
            ev = ctx.put(fid, data)
            digest = hashlib.sha256(data).digest()
            needles = [
                digest,
                digest.hex().encode(),
                data[:64],
                data[len(data) // 2 : len(data) // 2 + 64],
            ]
            leaks = 0
            for c in ev["clouds"]:
                for obj in c["objects_detail"]:
                    blob = view.read(ev["clouds"].index(c), obj["name"])
                    leaks += sum(n in blob for n in needles)
            failures += leaks
            ctx.row(
                check="no plaintext or plain hash stored", size_mb=size, rep=rep, leaks_found=leaks
            )
            for down in range(NUM_CSP):
                up = [c for c in range(NUM_CSP) if c != down]
                back, ms = ctx.rig.get(fid, up)
                ok = back == data
                failures += not ok
                ctx.row(
                    check="one cloud down, owner reads",
                    size_mb=size,
                    rep=rep,
                    cloud_down=view.names[down],
                    success=ok,
                    read_ms=round(ms, 1),
                )
            for alive in range(NUM_CSP):
                try:
                    back, _ = ctx.rig.get(fid, [alive])
                    outcome, bad = "returned data", True
                except Exception as exc:
                    outcome, bad = type(exc).__name__, False
                failures += bad
                ctx.row(
                    check="two clouds down, owner fails safely",
                    size_mb=size,
                    rep=rep,
                    cloud_up=view.names[alive],
                    outcome=outcome,
                )
            total = ev["bytes_on_clouds"]
            for c in ev["clouds"]:
                ctx.row(
                    check="bytes by jurisdiction",
                    size_mb=size,
                    rep=rep,
                    cloud=c["cloud"],
                    bytes=c["bytes"],
                    share_of_total=round(c["bytes"] / total, 4),
                )
    ctx.summary = {"failed_checks": failures}
    ctx.verdict = "PASS" if failures == 0 else "FAIL"
