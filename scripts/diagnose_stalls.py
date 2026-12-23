"""Finds where occasional one-second delays come from.

Sends the same 170 KB object 200 times to each cloud in two ways and prints the slowest calls:
  direct   boto3 straight to the cloud (no services in between)
  service  through the connector service on localhost
If only the service path shows the delays, the cause is in the services. If both show them the
cause is the cloud endpoint or the network. Writes nothing to results/. Needs the services running.

    python scripts/diagnose_stalls.py
"""

import os
import time

from experiments.harness import Rig
from experiments.stats import quantile

N = 200
BLOB = os.urandom(174_791)


def summarise(label: str, ms: list[float]) -> None:
    slow = sorted(ms, reverse=True)[:5]
    over = sum(m > 500 for m in ms)
    print(
        f"  {label:8} n={len(ms)} median {quantile(ms, 0.5):.1f} ms, "
        f"p95 {quantile(ms, 0.95):.1f} ms, "
        f"calls over 500 ms: {over}, slowest {[round(x) for x in slow]}"
    )


def main() -> None:
    rig = Rig.real()
    for csp, name in enumerate(rig.view.names):
        print(name)
        direct: list[float] = []
        service: list[float] = []
        for i in range(N):
            key = f"diag-{os.getpid()}/{i}"
            t0 = time.perf_counter_ns()
            rig.view.write(csp, key, BLOB)
            direct.append((time.perf_counter_ns() - t0) / 1e6)
            t0 = time.perf_counter_ns()
            rig.orch.bus.call("connector", "put", {"csp": csp, "name": key + "s"}, BLOB)
            service.append((time.perf_counter_ns() - t0) / 1e6)
            rig.view.delete(csp, key)
            rig.view.delete(csp, key + "s")
        summarise("direct", direct)
        summarise("service", service)


if __name__ == "__main__":
    main()
