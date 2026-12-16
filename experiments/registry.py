"""The list of experiments, in thesis order."""

import importlib
from types import ModuleType

MODULES = [
    "experiments.safety.s01_roundtrip",
    "experiments.safety.s02_tamper_detection",
    "experiments.safety.s03_ciphertext_entropy",
    "experiments.safety.s04_erasure_recovery",
    "experiments.sovereignty.v01_placement",
    "experiments.sovereignty.v02_collusion",
    "experiments.sovereignty.v03_end_to_end",
    "experiments.cost.c01_storage_overhead",
    "experiments.cost.c02_scheme_comparison",
    "experiments.cost.c03_monthly_cost",
    "experiments.resilience.r01_one_cloud_down",
    "experiments.resilience.r02_two_clouds_down",
    "experiments.resilience.r03_stage_timing",
    "experiments.resilience.r04_parallel_transfer",
    "experiments.resilience.r05_concurrent_clients",
]


def load() -> dict[str, ModuleType]:
    return {m.ID: m for m in (importlib.import_module(name) for name in MODULES)}
