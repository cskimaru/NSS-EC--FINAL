"""R03 (was T03) Time per stage of the pipeline.

Every call the orchestrator makes to a service is timed (nanosecond counter). Times are grouped
by stage: owner key and HSM (key service), erasure coding, AES-GCM, Shamir, integrity MAC,
placement. The upload to the clouds and the download are timed around the whole step. Reported
per size: median with 95% interval for each stage and its share of the total.
"""

import time

from experiments.harness import GRID_MB, LADDER_MB, RunContext, payload, size_label
from experiments.stats import summarize

ID = "R03_stage_timing"
TITLE = "Time per stage of the pipeline"
GOAL = "resilience"
PLANS = {
    "pilot": {"sizes_mb": [1], "reps": 3, "warmup": 1},
    "thesis": {"sizes_mb": LADDER_MB, "reps": 50, "warmup": 5},
    "large": {"sizes_mb": [256, 512, 1024], "reps": 20, "warmup": 2},
    "grid": {"sizes_mb": GRID_MB, "reps": 20, "warmup": 2},
}
DEFAULTS = PLANS["pilot"]
STAGE = {
    "key": "key_and_hsm",
    "erasure": "erasure_rs_9_6",
    "encryption": "aes_gcm_per_shard",
    "sharing": "shamir_2_of_3",
    "integrity": "integrity_mac",
    "placement": "placement",
}


def run(ctx: RunContext) -> None:
    orch = ctx.rig.orch
    for size in ctx.params["sizes_mb"]:
        label = size_label(size)
        data = payload(size)
        series: dict[str, list[float]] = {}

        def once(measured: bool, data=data, series=series) -> None:
            fid = ctx.rig.new_id("r03")
            orch.trace = []
            t0 = time.perf_counter_ns()
            blobs = orch.prepare(fid, data)
            prepare = (time.perf_counter_ns() - t0) / 1e6
            trace, orch.trace = orch.trace, None
            t1 = time.perf_counter_ns()
            orch.store(blobs, parallel=True)
            store = (time.perf_counter_ns() - t1) / 1e6
            ctx.evidence.append(
                {
                    "file_id": fid,
                    "data_bytes": len(data),
                    "clouds": ctx.rig.evidence(fid, len(data)),
                }
            ) if measured and not series else None
            _, down = ctx.rig.get(fid)
            if measured:
                per: dict[str, float] = {}
                for svc, _route, ms in trace:
                    per[STAGE.get(svc, svc)] = per.get(STAGE.get(svc, svc), 0.0) + ms
                per["prepare_total"] = prepare
                per["upload_to_clouds"] = store
                per["download_from_clouds"] = down
                for k, v in per.items():
                    series.setdefault(k, []).append(v)
            ctx.rig.drop(fid)

        for _ in range(ctx.params["warmup"]):
            once(False)
        for _ in range(ctx.params["reps"]):
            once(True)
        for stage, vals in series.items():
            ctx.summary[f"{stage}_ms[{label}]"] = summarize(vals, "ms")
        ctx.row(size=label, runs=len(series.get("prepare_total", [])))
    ctx.notes.append("one real upload per run is checked by listing the clouds at the end")
