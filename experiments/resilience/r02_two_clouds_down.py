"""R02 (was T07) Cascading failure.

With two clouds down a read must fail loudly, never return bad data."""

from experiments.harness import RunContext, payload

ID = "R02_two_clouds_down"
TITLE = "Read with two or three clouds unavailable"
GOAL = "resilience"
DEFAULTS = {"sizes_mb": [1, 10], "reps": 3}


def run(ctx: RunContext) -> None:
    refused = wrong = total = 0
    for size in ctx.params["sizes_mb"]:
        for rep in range(ctx.params["reps"]):
            data = payload(size)
            fid = ctx.rig.new_id("t07")
            ctx.put(fid, data)
            for up in ([0], [1], [2], []):
                total += 1
                try:
                    back, _ = ctx.rig.get(fid, up)
                    outcome = "returned data"
                    wrong += back != data
                    refused += 0
                    if back == data:
                        outcome = "returned original (unexpected)"
                except Exception as exc:
                    outcome, refused = type(exc).__name__, refused + 1
                ctx.row(
                    size_mb=size,
                    rep=rep,
                    clouds_up=[ctx.rig.view.names[c] for c in up],
                    outcome=outcome,
                )
    ctx.summary = {"attempts": total, "refused": refused, "silent_wrong_data": wrong}
    ctx.verdict = "PASS" if refused == total and wrong == 0 else "FAIL"
