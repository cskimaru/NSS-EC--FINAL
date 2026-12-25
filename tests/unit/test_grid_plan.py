"""The grid plan, 100 to 1000 MiB in steps of 100 like the earlier research."""

from experiments import registry
from experiments.harness import GRID_MB, MB, sizes_in_bytes

GRID_IDS = {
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


def test_grid_is_100_to_1000_in_steps_of_100():
    assert GRID_MB == [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]


def test_grid_plan_exists_for_the_same_experiments_as_the_large_plan():
    have = {e.ID for e in registry.load().values() if "grid" in e.PLANS}
    assert have == GRID_IDS


def test_grid_plan_uses_the_grid_sizes_and_the_thesis_parameters():
    for exp in registry.load().values():
        plan = exp.PLANS.get("grid")
        if plan is None:
            continue
        assert plan["sizes_mb"] == GRID_MB, exp.ID
        thesis_keys = {"sizes_mb" if k == "exponents" else k for k in exp.PLANS["thesis"]}
        assert set(plan) == thesis_keys, exp.ID


def test_sizes_in_bytes_from_mib_and_from_exponents():
    assert sizes_in_bytes({"sizes_mb": [100, 0.5]}) == [100 * MB, MB // 2]
    assert sizes_in_bytes({"exponents": [10, 20]}) == [1024, 1 << 20]
