"""The ledger picks one usable run per experiment and plan and lists what has to be rerun."""

import json
from pathlib import Path

from tools.results_ledger import (
    Review,
    build_ledger,
    load_reviews,
    load_runs,
    render_markdown,
    rerun_commands,
)

HASH = "a" * 64


def _write(root: Path, exp: str, run: int, plan: str = "thesis", **fields) -> None:
    rec = {
        "experiment": exp,
        "run": run,
        "plan": plan,
        "status": "VALID",
        "reason": "",
        "started_utc": f"2026-12-2{run}T10:00:00+00:00",
        "duration_s": 10.0,
        "git": {"commit": "abcdef1234567", "dirty": True},
        "plan_sha256": HASH,
        "left_behind_after_cleanup": [],
    }
    rec.update(fields)
    (root / exp).mkdir(exist_ok=True)
    (root / exp / f"run_{run:02d}.json").write_text(json.dumps(rec))


def _ledger(root: Path, reviews: dict[str, Review] | None = None, plans=("thesis",)):
    expected = {exp: dict.fromkeys(plans, HASH) for exp in ("A", "B")}
    return build_ledger(load_runs(root), expected, reviews or {})


def _row(ledger, exp: str, plan: str = "thesis"):
    return next(r for r in ledger.rows if r.experiment == exp and r.plan == plan)


def test_the_newest_recorded_run_is_chosen_even_if_a_later_run_was_not_recorded(tmp_path):
    _write(tmp_path, "A", 1)
    _write(tmp_path, "A", 2, status="ERROR", reason="drive offline")
    row = _row(_ledger(tmp_path), "A")
    assert row.chosen is not None and row.chosen.run == 1
    assert [r.run for r in row.not_recorded] == [2]
    assert row.not_recorded[0].reason == "drive offline"


def test_older_recorded_runs_are_listed_as_superseded(tmp_path):
    _write(tmp_path, "A", 1)
    _write(tmp_path, "A", 3)
    row = _row(_ledger(tmp_path), "A")
    assert row.chosen is not None and row.chosen.run == 3
    assert [r.run for r in row.superseded] == [1]


def test_a_plan_with_only_failed_runs_is_missing_and_gets_a_rerun_command(tmp_path):
    _write(tmp_path, "A", 1)
    _write(tmp_path, "B", 1, status="ERROR", reason="timeout")
    ledger = _ledger(tmp_path)
    assert _row(ledger, "B").state == "missing"
    assert rerun_commands(ledger) == ["python -m experiments run B --plan thesis"]


def test_a_plan_with_no_file_at_all_is_missing(tmp_path):
    ledger = _ledger(tmp_path, plans=("thesis", "grid"))
    assert {(r.experiment, r.plan) for r in ledger.rows if r.state == "missing"} == {
        (e, p) for e in ("A", "B") for p in ("thesis", "grid")
    }


def test_a_run_nobody_reviewed_is_recorded_but_not_usable_yet(tmp_path):
    _write(tmp_path, "A", 1)
    assert _row(_ledger(tmp_path), "A").state == "recorded, not reviewed"


def test_a_run_reviewed_as_usable_is_usable(tmp_path):
    _write(tmp_path, "A", 1)
    reviews = {"A/thesis/1": Review("usable", "checked against the file")}
    assert _row(_ledger(tmp_path, reviews), "A").state == "usable"


def test_a_run_reviewed_for_rerun_goes_into_the_rerun_queue(tmp_path):
    _write(tmp_path, "A", 1)
    reviews = {"A/thesis/1": Review("rerun", "16 clients cell shows a stall")}
    ledger = _ledger(tmp_path, reviews)
    row = _row(ledger, "A")
    assert row.state == "rerun" and row.note == "16 clients cell shows a stall"
    assert "python -m experiments run A --plan thesis" in rerun_commands(ledger)


def test_a_newer_unreviewed_run_replaces_a_run_reviewed_for_rerun(tmp_path):
    _write(tmp_path, "A", 1)
    _write(tmp_path, "A", 2)
    reviews = {"A/thesis/1": Review("rerun", "baselines were sequential")}
    row = _row(_ledger(tmp_path, reviews), "A")
    assert row.state == "recorded, not reviewed" and row.chosen is not None
    assert row.chosen.run == 2


def test_a_run_made_with_another_plan_than_the_registered_one_is_flagged(tmp_path):
    _write(tmp_path, "A", 1, plan_sha256="b" * 64)
    row = _row(_ledger(tmp_path), "A")
    assert any("plan differs" in flag for flag in row.flags)


def test_objects_left_in_the_clouds_are_flagged(tmp_path):
    _write(tmp_path, "A", 1, left_behind_after_cleanup=["exp-a/shard_0", "exp-a/share_0"])
    row = _row(_ledger(tmp_path), "A")
    assert any("2 objects left" in flag for flag in row.flags)


def test_smoke_runs_summaries_and_other_files_are_ignored(tmp_path):
    _write(tmp_path, "A", 1)
    (tmp_path / "_smoke").mkdir()
    _write(tmp_path / "_smoke", "A", 9)
    (tmp_path / "SUMMARY.md").write_text("# summary")
    assert [(r.experiment, r.run) for r in load_runs(tmp_path)] == [("A", 1)]


def test_a_result_file_that_cannot_be_read_is_reported_not_skipped(tmp_path):
    (tmp_path / "A").mkdir()
    (tmp_path / "A" / "run_01.json").write_text("{ cut off")
    run = load_runs(tmp_path)[0]
    assert run.status == "not recorded" and "unreadable" in run.reason


def test_reviews_load_from_json_and_a_missing_file_means_no_reviews(tmp_path):
    path = tmp_path / "review.json"
    path.write_text(json.dumps({"A/thesis/1": {"verdict": "usable", "note": "ok"}}))
    assert load_reviews(path) == {"A/thesis/1": Review("usable", "ok")}
    assert load_reviews(tmp_path / "none.json") == {}


def test_the_markdown_shows_usable_runs_the_rerun_queue_and_the_reasons(tmp_path):
    _write(tmp_path, "A", 1)
    _write(tmp_path, "A", 2, status="ERROR", reason="drive offline")
    _write(tmp_path, "B", 1, status="ERROR", reason="timeout")
    text = render_markdown(_ledger(tmp_path, {"A/thesis/1": Review("usable", "checked")}))
    assert "## Usable for the thesis" in text and "| A | thesis | 1 |" in text
    assert "## Run these again" in text and "python -m experiments run B --plan thesis" in text
    assert "drive offline" in text and "timeout" in text
    assert "VALID" not in text and "PASS" not in text and "FAIL" not in text
