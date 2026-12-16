"""Command line.

    python -m experiments list
    python -m experiments check                    services and clouds reachable, buckets listed
    python -m experiments run S01_roundtrip [--sizes-mb 1,10] [--reps 3]
    python -m experiments run all
    python -m experiments run S01_roundtrip --memory   in-memory clouds, harness check only

A run that did not put real bytes on all three clouds is saved as INVALID.
"""

import argparse
import sys

from . import registry
from .harness import Rig, execute


def _check(rig: Rig) -> int:
    for csp, name in enumerate(rig.view.names):
        items = rig.view.listing(csp, "")
        print(f"{name:10} reachable, {len(items)} objects, {sum(s for _, s in items)} bytes")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m experiments",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("check")
    run = sub.add_parser("run")
    run.add_argument("id")
    run.add_argument("--sizes-mb")
    run.add_argument("--reps", type=int)
    run.add_argument("--clients")
    run.add_argument("--prices")
    run.add_argument("--memory", action="store_true")
    args = parser.parse_args(argv)
    exps = registry.load()
    if args.cmd == "list":
        for e in exps.values():
            print(f"{e.ID:24} {e.GOAL:12} {e.TITLE}")
        return 0
    rig = Rig.memory() if getattr(args, "memory", False) else Rig.real()
    if args.cmd == "check":
        return _check(rig)
    ids = list(exps) if args.id == "all" else [args.id]
    worst = 0
    for exp_id in ids:
        if exp_id not in exps:
            print(f"unknown experiment {exp_id}")
            return 2
        mod = exps[exp_id]
        params = dict(mod.DEFAULTS)
        if args.sizes_mb:
            params["sizes_mb"] = [float(x) for x in args.sizes_mb.split(",")]
        if args.reps:
            params["reps"] = args.reps
        if args.clients and "clients" in params:
            params["clients"] = [int(x) for x in args.clients.split(",")]
        if args.prices and "prices" in params:
            params["prices"] = args.prices
        status, rec, path = execute(mod.ID, mod.TITLE, mod.GOAL, mod.run, rig, params)
        print(f"\n{mod.ID}  {mod.TITLE}")
        if status != "VALID":
            print(f"  NOT RECORDED AS A RESULT. {rec['reason']}")
            worst = 1
        else:
            for cloud, n in rec["bytes_confirmed_at_each_cloud"].items():
                print(f"  bytes confirmed stored at {cloud}: {n}")
            for key, value in rec["summary"].items():
                print(f"  {key}: {value}")
            print(f"  rows: {len(rec['rows'])}")
        print(f"  file: {path}")
    return worst


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
