"""R05 (was T16) Concurrent clients.

N clients upload 1 MiB files at the same time, N = 1, 2, 4, 8, 16, 32. Each level is run in
several sessions with at least 300 requests in total. Reported per level: per-request latency
(median, 95% interval, p95, p99 when n >= 299) and aggregate throughput (the harmonic mean of the
per-round rates, the right mean for rates).
"""

import math
import time
from concurrent.futures import ThreadPoolExecutor

from experiments.harness import RunContext, mbps, payload
from experiments.stats import harmonic_mean, summarize

ID = "R05_concurrent_clients"
TITLE = "Aggregate throughput with several clients"
GOAL = "resilience"
PLANS = {
    "pilot": {"size_mb": 1, "clients": [1, 2], "sessions": 1, "requests_per_session": 4},
    "thesis": {
        "size_mb": 1,
        "clients": [1, 2, 4, 8, 16, 32],
        "sessions": 3,
        "requests_per_session": 100,
    },
}
DEFAULTS = PLANS["pilot"]


def run(ctx: RunContext) -> None:
    size = ctx.params["size_mb"]
    for n in ctx.params["clients"]:
        latencies: list[float] = []
        rates: list[float] = []
        rounds = math.ceil(ctx.params["requests_per_session"] / n)
        for _session in range(ctx.params["sessions"]):
            for _ in range(rounds):
                files = [(ctx.rig.new_id("r05"), payload(size)) for _ in range(n)]

                def up(fd: tuple[str, bytes]) -> float:
                    t0 = time.perf_counter_ns()
                    ctx.rig.orch.upload(fd[0], fd[1])
                    return (time.perf_counter_ns() - t0) / 1e6

                t0 = time.perf_counter_ns()
                with ThreadPoolExecutor(max_workers=n) as ex:
                    latencies += list(ex.map(up, files))
                wall = (time.perf_counter_ns() - t0) / 1e6
                rates.append(mbps(sum(len(d) for _, d in files), wall))
                if not ctx.evidence or len(ctx.evidence) < 3:
                    fid, data = files[0]
                    ctx.evidence.append(
                        {
                            "file_id": fid,
                            "data_bytes": len(data),
                            "clouds": ctx.rig.evidence(fid, len(data)),
                        }
                    )
                for fid, _ in files:
                    ctx.rig.drop(fid)
        ctx.summary[f"latency_ms[{n} clients]"] = summarize(latencies, "ms")
        ctx.summary[f"aggregate_mib_s[{n} clients]"] = {
            "harmonic_mean": harmonic_mean(rates),
            "rounds": len(rates),
            "requests": len(latencies),
        }
