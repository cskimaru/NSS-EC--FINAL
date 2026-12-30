"""Collects every result file into one ledger: what is usable, what has to be run again, and why.

For every experiment and plan the ledger chooses the newest run that was recorded as a result.
That run is usable for the thesis only after somebody reviewed it against its raw file and said
so in docs/RESULTS_REVIEW.json. A run reviewed for a rerun, a plan with only unrecorded attempts
and a plan with no file at all go into the rerun queue with the exact command.

    python -m tools.results_ledger             # writes results/LEDGER.md and prints it
"""

import argparse
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from experiments import registry

ROOT = Path(__file__).resolve().parent.parent
REVIEW_FILE = ROOT / "docs" / "RESULTS_REVIEW.json"
VERDICTS = ("usable", "rerun")


@dataclass(frozen=True)
class Run:
    experiment: str
    run: int
    plan: str
    status: str  # "recorded" or "not recorded"
    reason: str
    started: str
    commit: str
    plan_sha256: str
    left_behind: int


@dataclass(frozen=True)
class Review:
    verdict: str
    note: str


@dataclass
class Row:
    experiment: str
    plan: str
    state: str  # usable, recorded not reviewed, rerun, missing
    chosen: Run | None
    note: str
    superseded: list[Run] = field(default_factory=list)
    not_recorded: list[Run] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)


@dataclass
class Ledger:
    rows: list[Row]
    unreadable: list[Run]


def _run_number(path: Path) -> int:
    return int(path.stem.removeprefix("run_"))


def load_runs(results: Path) -> list[Run]:
    """Every run_NN.json below results/<experiment>/, except the smoke runs."""
    runs: list[Run] = []
    for path in sorted(results.glob("*/run_*.json")):
        if path.parent.name.startswith("_"):
            continue
        try:
            rec = json.loads(path.read_text())
        except (OSError, ValueError):
            runs.append(
                Run(
                    path.parent.name,
                    _run_number(path),
                    "unreadable",
                    "not recorded",
                    "unreadable result file",
                    "",
                    "",
                    "",
                    0,
                )
            )
            continue
        recorded = rec.get("status") == "VALID"
        runs.append(
            Run(
                experiment=rec.get("experiment", path.parent.name),
                run=rec.get("run", _run_number(path)),
                plan=rec.get("plan") or "none",
                status="recorded" if recorded else "not recorded",
                reason=rec.get("reason", ""),
                started=rec.get("started_utc", "")[:19],
                commit=rec.get("git", {}).get("commit", "")[:7],
                plan_sha256=rec.get("plan_sha256", ""),
                left_behind=len(rec.get("left_behind_after_cleanup", [])),
            )
        )
    return runs


def load_reviews(path: Path) -> dict[str, Review]:
    """The reviews keyed "<experiment>/<plan>/<run>". A missing file means no reviews yet."""
    if not path.exists():
        return {}
    reviews = {}
    for key, value in json.loads(path.read_text()).items():
        if value["verdict"] not in VERDICTS:
            raise ValueError(f"{key}: verdict must be one of {VERDICTS}")
        reviews[key] = Review(value["verdict"], value.get("note", ""))
    return reviews


def _flags(chosen: Run, registered_sha: str) -> list[str]:
    flags = []
    if chosen.plan_sha256 != registered_sha:
        flags.append(
            f"plan differs from the registered plan ({chosen.plan_sha256[:8]} against "
            f"{registered_sha[:8]})"
        )
    if chosen.left_behind:
        flags.append(f"{chosen.left_behind} objects left in the clouds after cleanup")
    return flags


def _row(experiment: str, plan: str, sha: str, runs: list[Run], reviews: dict[str, Review]) -> Row:
    recorded = [r for r in runs if r.status == "recorded"]
    not_recorded = [r for r in runs if r.status == "not recorded"]
    if not recorded:
        return Row(experiment, plan, "missing", None, "", not_recorded=not_recorded)
    chosen = recorded[-1]
    review = reviews.get(f"{experiment}/{plan}/{chosen.run}")
    states = {"usable": "usable", "rerun": "rerun"}
    state = states[review.verdict] if review else "recorded, not reviewed"
    return Row(
        experiment,
        plan,
        state,
        chosen,
        review.note if review else "",
        superseded=recorded[:-1],
        not_recorded=not_recorded,
        flags=_flags(chosen, sha),
    )


def build_ledger(
    runs: list[Run], expected: dict[str, dict[str, str]], reviews: dict[str, Review]
) -> Ledger:
    """One row per expected experiment and plan. expected[experiment][plan] is the plan's hash."""
    rows = []
    for experiment, plans in expected.items():
        for plan, sha in plans.items():
            mine = sorted(
                (r for r in runs if r.experiment == experiment and r.plan == plan),
                key=lambda r: r.run,
            )
            rows.append(_row(experiment, plan, sha, mine, reviews))
    return Ledger(rows, [r for r in runs if r.plan == "unreadable"])


def rerun_commands(ledger: Ledger) -> list[str]:
    return [
        f"python -m experiments run {r.experiment} --plan {r.plan}"
        for r in ledger.rows
        if r.state in ("missing", "rerun")
    ]


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(_cell(str(c)) for c in row) + " |" for row in rows]
    return [*lines, ""]


def _chosen_rows(ledger: Ledger, state: str) -> list[list[str]]:
    return [
        [
            r.experiment,
            r.plan,
            str(r.chosen.run),
            r.chosen.started,
            r.chosen.commit,
            "; ".join([r.note, *r.flags]).strip("; "),
        ]
        for r in ledger.rows
        if r.state == state and r.chosen
    ]


def _why_rerun(row: Row) -> str:
    if row.state == "rerun":
        return f"run {row.chosen.run if row.chosen else '?'} reviewed for a rerun. {row.note}"
    if row.not_recorded:
        last = row.not_recorded[-1]
        return f"no recorded run. Last attempt, run {last.run}, {last.reason or 'no reason given'}"
    return "no run yet"


def render_markdown(ledger: Ledger) -> str:
    out = [
        "# Results ledger",
        "",
        "Written by `python -m tools.results_ledger`. For each experiment and plan one run is",
        "chosen, the newest that was recorded as a result. It is usable for the thesis only once",
        "it is reviewed against its raw file in `docs/RESULTS_REVIEW.json`.",
        "",
    ]
    head = ["Experiment", "Plan", "Run", "Started (UTC)", "Commit", "Note"]
    usable = _chosen_rows(ledger, "usable")
    out += ["## Usable for the thesis", "", *(_table(head, usable) if usable else ["none", ""])]
    pending = _chosen_rows(ledger, "recorded, not reviewed")
    out += [
        "## Recorded, not reviewed yet",
        "",
        *(_table(head, pending) if pending else ["none", ""]),
    ]
    queue = [r for r in ledger.rows if r.state in ("missing", "rerun")]
    out += ["## Run these again", ""]
    if queue:
        out += _table(
            ["Experiment", "Plan", "Why"], [[r.experiment, r.plan, _why_rerun(r)] for r in queue]
        )
        out += ["```", *rerun_commands(ledger), "```", ""]
    else:
        out += ["nothing", ""]
    failed = [r for row in ledger.rows for r in row.not_recorded]
    out += ["## Attempts not recorded as a result", ""]
    out += (
        _table(
            ["Experiment", "Plan", "Run", "Reason"],
            [[r.experiment, r.plan, str(r.run), r.reason] for r in failed],
        )
        if failed
        else ["none", ""]
    )
    older = [r for row in ledger.rows for r in row.superseded]
    out += ["## Older recorded runs, replaced by a newer one", ""]
    out += (
        _table(["Experiment", "Plan", "Run"], [[r.experiment, r.plan, str(r.run)] for r in older])
        if older
        else ["none", ""]
    )
    flagged = [(r, f) for r in ledger.rows for f in r.flags]
    out += ["## Flags on the chosen runs", ""]
    out += (
        _table(["Experiment", "Plan", "Flag"], [[r.experiment, r.plan, f] for r, f in flagged])
        if flagged
        else ["none", ""]
    )
    if ledger.unreadable:
        out += ["## Result files that could not be read", ""]
        out += _table(
            ["Experiment", "Run"], [[r.experiment, str(r.run)] for r in ledger.unreadable]
        )
    return "\n".join(out)


def expected_plans() -> dict[str, dict[str, str]]:
    """The hash of every registered plan except the pilot, as the runs record it."""
    return {
        exp.ID: {
            name: hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
            for name, plan in exp.PLANS.items()
            if name != "pilot"
        }
        for exp in registry.load().values()
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=ROOT / "results")
    ap.add_argument("--review", type=Path, default=REVIEW_FILE)
    args = ap.parse_args()
    ledger = build_ledger(load_runs(args.results), expected_plans(), load_reviews(args.review))
    text = render_markdown(ledger)
    (args.results / "LEDGER.md").write_text(text)
    print(text)
    print(f"Written to {args.results / 'LEDGER.md'}")


if __name__ == "__main__":
    main()
