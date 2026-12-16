"""The list of experiments, in thesis order."""

import importlib
from types import ModuleType

MODULES = [
    "experiments.safety.t14_roundtrip",
    "experiments.safety.t15_tamper",
    "experiments.safety.t05_entropy",
    "experiments.safety.t04_erasure",
    "experiments.sovereignty.t01_placement",
    "experiments.sovereignty.t02_threshold",
    "experiments.sovereignty.t17_sovereignty",
    "experiments.cost.t10_storage",
    "experiments.cost.t11_baselines",
    "experiments.cost.t18_monthly_cost",
    "experiments.resilience.t06_recovery",
    "experiments.resilience.t07_cascading",
    "experiments.resilience.t03_overhead",
    "experiments.resilience.t12_parallel",
    "experiments.resilience.t16_concurrent",
]


def load() -> dict[str, ModuleType]:
    return {m.ID: m for m in (importlib.import_module(name) for name in MODULES)}
