"""Writes large objects straight to each cloud and reports every failure with its time.

Finds which MinIO instance fails, and whether it needs parallel writes to fail. Objects get the
prefix diag-writes/ and are deleted after each round. Nothing is written to results/.

    python -m tools.diagnose_writes --size-mb 100 --rounds 15 --parallel 1
    python -m tools.diagnose_writes --size-mb 70 --rounds 15 --parallel 9
    python -m tools.diagnose_writes --size-mb 70 --rounds 10 --parallel 9 --via-service
"""

import argparse
import contextlib
import os
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any

from experiments.harness import Rig, S3View
from services.connector_service import load_endpoints


def soak(
    view: Any,
    csp: int,
    rounds: int,
    size: int,
    parallel: int,
    *,
    write: Callable[[int, str, bytes], Any] | None = None,
) -> list[dict]:
    """Per round, `parallel` writes of `size` random bytes to one cloud, then delete them.

    `write` replaces the direct write of the view, for example with a call through the connector.
    """
    put = write or view.write
    results: list[dict] = []
    for r in range(rounds):
        data = os.urandom(size)
        keys = [f"diag-writes/{os.getpid()}-{r}-{i}" for i in range(parallel)]

        def one(key: str, r: int = r, data: bytes = data) -> dict:
            t0 = time.perf_counter()
            error = ""
            try:
                put(csp, key, data)
            except Exception as exc:  # every failure is the finding, none may stop the soak
                error = f"{type(exc).__name__}: {str(exc)[:120]}"
            return {
                "round": r,
                "key": key,
                "seconds": round(time.perf_counter() - t0, 2),
                "error": error,
                "at": datetime.now().strftime("%H:%M:%S"),
            }

        with ThreadPoolExecutor(max_workers=parallel) as ex:
            results += list(ex.map(one, keys))
        for key in keys:
            with contextlib.suppress(Exception):  # a failed delete is not the finding
                view.delete(csp, key)
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--size-mb", type=float, default=100)
    ap.add_argument("--rounds", type=int, default=15)
    ap.add_argument("--parallel", type=int, default=1)
    ap.add_argument(
        "--via-service",
        action="store_true",
        help="write through the connector service (needs the services running)",
    )
    args = ap.parse_args()
    view = S3View(load_endpoints())
    write = None
    if args.via_service:
        bus = Rig.real().orch.bus

        def write(csp: int, key: str, data: bytes) -> None:
            bus.call("connector", "put", {"csp": csp, "name": key}, data)

    for csp, name in enumerate(view.names):
        out = soak(
            view, csp, args.rounds, int(args.size_mb * 1024 * 1024), args.parallel, write=write
        )
        bad = [r for r in out if r["error"]]
        slowest = max(r["seconds"] for r in out)
        print(f"{name}: {len(out)} writes, {len(bad)} failed, slowest {slowest} s")
        for r in bad:
            print(f"   {r['at']} round {r['round']} after {r['seconds']} s: {r['error']}")


if __name__ == "__main__":
    main()
