"""R05 (was T16) Concurrent clients.

N clients upload at the same time, aggregate throughput is measured."""

import time
from concurrent.futures import ThreadPoolExecutor

from experiments.harness import RunContext, mbps, payload

ID = "R05_concurrent_clients"
TITLE = "Aggregate throughput with several clients"
GOAL = "resilience"
DEFAULTS = {"sizes_mb": [10], "reps": 2, "clients": [1, 2, 4, 8]}


def run(ctx: RunContext) -> None:
    for size in ctx.params["sizes_mb"]:
        for n in ctx.params["clients"]:
            for rep in range(ctx.params["reps"]):
                files = [(ctx.rig.new_id("t16"), payload(size)) for _ in range(n)]
                t0 = time.perf_counter()
                with ThreadPoolExecutor(max_workers=n) as ex:
                    list(ex.map(lambda fd: ctx.rig.orch.upload(fd[0], fd[1]), files))
                wall = (time.perf_counter() - t0) * 1000
                moved = 0
                for fid, data in files:
                    ev = ctx.rig.evidence(fid, len(data))
                    ctx.evidence.append({"file_id": fid, "data_bytes": len(data), "clouds": ev})
                    moved += len(data)
                ctx.row(
                    size_mb=size,
                    clients=n,
                    rep=rep,
                    wall_ms=round(wall, 1),
                    aggregate_mb_s=round(mbps(moved, wall), 2),
                    per_client_mb_s=round(mbps(moved, wall) / n, 2),
                )
    for n in ctx.params["clients"]:
        rates = [r["aggregate_mb_s"] for r in ctx.rows if r["clients"] == n]
        ctx.summary[f"mean_aggregate_mb_s_{n}_clients"] = round(sum(rates) / len(rates), 2)
