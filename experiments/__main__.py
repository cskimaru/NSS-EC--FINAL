"""Command line.

    python -m experiments list
    python -m experiments check                    services and clouds reachable, buckets listed
    python -m experiments run S01_roundtrip --plan pilot|thesis
    python -m experiments run all --plan thesis
    python -m experiments plan --write             writes docs/PREREGISTRATION.md
    python -m experiments model --a1 .. --a2 .. --a3 ..   closed-form availability
    python -m experiments summary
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


def _fmt(value: object, indent: int = 4) -> list[str]:
    """Print a summary value. Measured series print as median [interval] n."""
    pad = " " * indent
    if isinstance(value, dict) and "median" in value and "n" in value:
        unit = f" {value['unit']}" if value.get("unit") else ""
        extra = "".join(
            f", {k} {value[k]:.4g}" for k in ("iqr", "p95", "p99") if value.get(k) is not None
        )
        return [
            f"{pad}median {value['median']:.5g}{unit} "
            f"[95% interval {value['median_ci95_low']:.5g}, {value['median_ci95_high']:.5g}] "
            f"n={value['n']}{extra}"
        ]
    if isinstance(value, dict):
        out: list[str] = []
        for k, v in value.items():
            sub = _fmt(v, indent + 2)
            if len(sub) == 1 and not isinstance(v, dict):
                out.append(f"{pad}{k}: {sub[0].strip()}")
            else:
                out += [f"{pad}{k}:", *sub]
        return out
    if isinstance(value, float):
        return [f"{pad}{value:.6g}"]
    return [f"{pad}{value}"]


def _plan_write() -> int:
    """Write docs/PREREGISTRATION.md from the thesis plan of every experiment."""
    import hashlib
    import json

    from .harness import ROOT

    lines = [
        "# Pre-registration of the thesis runs",
        "",
        "Written by `python -m experiments plan --write` from each experiment's `thesis` plan.",
        "The commit that contains this file is tagged before the thesis runs start. Outliers are",
        "kept. Only a run not recorded as a result may be repeated, and the repeat is logged.",
        "",
    ]
    for exp in registry.load().values():
        plan = exp.PLANS["thesis"]
        digest = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
        lines += [
            f"## {exp.ID}, {exp.TITLE}",
            "",
            (exp.__doc__ or "").strip().splitlines()[0],
            "",
            "```json",
            json.dumps(plan, indent=2, default=str),
            "```",
            f"sha256 of the plan: `{digest}`",
            "",
        ]
    (ROOT / "docs" / "PREREGISTRATION.md").write_text("\n".join(lines))
    print("wrote docs/PREREGISTRATION.md")
    return 0


def _model(args: argparse.Namespace) -> int:
    from . import models

    a = [args.a1, args.a2, args.a3]
    read = models.read_availability(a, args.a_owner_key)
    write = models.write_availability(a, args.a_owner_key)
    copies = models.three_copies_read_availability(a)
    rows = {
        "inputs_given": {
            "a1": args.a1,
            "a2": args.a2,
            "a3": args.a3,
            "a_owner_key": args.a_owner_key,
        },
        "read_availability_nss_ec_2_of_3": read,
        "write_availability_nss_ec_all_3": write,
        "read_availability_three_copies": copies,
        "read_availability_single_cloud": args.a1,
        "read_downtime_minutes_per_30_days": models.downtime_minutes(read),
        "three_copies_downtime_minutes_per_30_days": models.downtime_minutes(copies),
    }
    print("\n".join(_fmt(rows, 0)))
    return 0


def _summary() -> int:
    """Write results/SUMMARY.md from the newest run of every experiment."""
    import json

    from .harness import RESULTS

    lines = ["# Summary of the newest run of every experiment", ""]
    for exp in registry.load().values():
        runs = sorted((RESULTS / exp.ID).glob("run_*.json"))
        lines.append(f"## {exp.ID}, {exp.TITLE}")
        if not runs:
            lines += ["no run recorded", ""]
            continue
        rec = json.loads(runs[-1].read_text())
        plan = rec.get("plan", "unknown")
        lines.append(f"run {rec['run']}, plan {plan}, commit {rec['git']['commit'][:7]}")
        if rec["status"] != "VALID":
            lines += [f"not recorded as a result: {rec['reason']}", ""]
            continue
        for cloud, n in rec["bytes_confirmed_at_each_cloud"].items():
            lines.append(f"- bytes confirmed stored at {cloud}: {n}")
        for k, v in rec["summary"].items():
            sub = _fmt(v, 2)
            if len(sub) == 1 and not isinstance(v, dict):
                lines.append(f"- {k}: {sub[0].strip()}")
            else:
                lines += [f"- {k}:", *["  " + x for x in sub]]
        lines.append("")
    (RESULTS / "SUMMARY.md").write_text("\n".join(lines))
    print("\n".join(lines))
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
    sub.add_parser("summary")
    pl = sub.add_parser("plan")
    pl.add_argument("--write", action="store_true")
    mo = sub.add_parser("model")
    for name in ("a1", "a2", "a3", "a_owner_key"):
        mo.add_argument(f"--{name.replace('_', '-')}", type=float, required=True, dest=name)
    run = sub.add_parser("run")
    run.add_argument("id")
    run.add_argument("--plan", choices=["pilot", "thesis"], default="pilot")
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
    if args.cmd == "summary":
        return _summary()
    if args.cmd == "plan":
        return _plan_write()
    if args.cmd == "model":
        return _model(args)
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
        params = dict(mod.PLANS[args.plan])
        if args.sizes_mb and "sizes_mb" in params:
            params["sizes_mb"] = [float(x) for x in args.sizes_mb.split(",")]
        if args.reps and "reps" in params:
            params["reps"] = args.reps
        if args.clients and "clients" in params:
            params["clients"] = [int(x) for x in args.clients.split(",")]
        if args.prices and "prices" in params:
            params["prices"] = args.prices
        status, rec, path = execute(
            mod.ID, mod.TITLE, mod.GOAL, mod.run, rig, params, plan_name=args.plan
        )
        print(f"\n{mod.ID}  {mod.TITLE}")
        if status != "VALID":
            print(f"  NOT RECORDED AS A RESULT. {rec['reason']}")
            worst = 1
        else:
            for cloud, n in rec["bytes_confirmed_at_each_cloud"].items():
                print(f"  bytes confirmed stored at {cloud}: {n}")
            for key, value in rec["summary"].items():
                shown = _fmt(value, 4)
                if len(shown) == 1 and not isinstance(value, dict):
                    print(f"  {key}: {shown[0].strip()}")
                else:
                    print(f"  {key}:")
                    print("\n".join(shown))
            print(f"  rows: {len(rec['rows'])}")
        print(f"  file: {path}")
    return worst


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
