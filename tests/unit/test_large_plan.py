"""The large-file plan, plan-aware summaries and the parallel helper of the C02 baselines."""

import json
import threading
import time

from experiments import registry
from experiments.__main__ import newest_run_of_plan
from experiments.cost.c02_scheme_comparison import parallel

LARGE_IDS = {
    "S01_roundtrip",
    "S04_erasure_recovery",
    "V01_placement",
    "C01_storage_overhead",
    "C02_scheme_comparison",
    "C03_monthly_cost",
    "R01_one_cloud_down",
    "R03_stage_timing",
    "R04_parallel_transfer",
}


def test_large_plan_exists_for_the_chosen_experiments_only():
    have = {e.ID for e in registry.load().values() if "large" in e.PLANS}
    assert have == LARGE_IDS


def test_large_plan_uses_the_same_parameters_as_the_thesis_plan():
    for exp in registry.load().values():
        if "large" in exp.PLANS:
            assert set(exp.PLANS["large"]) == set(exp.PLANS["thesis"]), exp.ID


def test_large_plan_sizes_are_large():
    for exp in registry.load().values():
        plan = exp.PLANS.get("large")
        if plan is None:
            continue
        if "sizes_mb" in plan:
            assert min(plan["sizes_mb"]) >= 256, exp.ID
        else:
            assert min(plan["exponents"]) >= 28, exp.ID


def test_newest_run_of_plan_ignores_other_plans(tmp_path):
    for n, plan in ((1, "pilot"), (2, "thesis"), (3, "large"), (4, "thesis"), (5, "large")):
        (tmp_path / f"run_{n:02d}.json").write_text(json.dumps({"run": n, "plan": plan}))
    runs = sorted(tmp_path.glob("run_*.json"))
    found = {plan: newest_run_of_plan(runs, plan) for plan in ("thesis", "large", "pilot")}
    assert {k: v and v["run"] for k, v in found.items()} == {"thesis": 4, "large": 5, "pilot": 1}
    assert newest_run_of_plan(runs[:1], "large") is None


def test_parallel_runs_together_and_keeps_order():
    seen = threading.Barrier(4, timeout=2)

    def job(i):
        def f():
            seen.wait()  # all four must be running at the same time
            return i

        return f

    t0 = time.perf_counter()
    assert parallel([job(i) for i in range(4)]) == [0, 1, 2, 3]
    assert time.perf_counter() - t0 < 2


def test_parallel_passes_errors_on():
    def boom():
        raise ValueError("x")

    try:
        parallel([boom])
    except ValueError:
        return
    raise AssertionError("the error was swallowed")
