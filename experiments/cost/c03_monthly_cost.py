"""C03 (was T18) Cost. Measured bytes and request counts times prices the owner supplies.

config/prices.json is filled by the owner from the providers' price pages. Nothing here is a
built-in price. Without it the run is not recorded as a result. The cost of one file is
C_X(S) = T * p_s * B_X + n_put * c_put + T * r * (n_get * c_get + E_X * p_e), per scheme X.
The stored bytes B_X come from a real upload (checked against the model), the counts from the
objects written and read. Every scheme is read from the cloud or clouds with the lowest egress
price (the choice is recorded as read_from), plain is stored where it is cheapest. Reported per
file size: cost of one plain copy, three full copies and NSS-EC, the NSS-EC to three-copies
ratio, the break-even file size, and a +-50% sensitivity on each price in turn.
"""

import json
from pathlib import Path

from experiments.harness import (
    GRID_MB,
    InvalidRun,
    RunContext,
    payload_bytes,
    size_label,
    sizes_in_bytes,
)
from experiments.models import break_even_size, cost_per_file

ID = "C03_monthly_cost"
TITLE = "Cost of one file from measured bytes and supplied prices"
GOAL = "cost"
PLANS = {
    "pilot": {
        "exponents": [20, 24],
        "prices": "config/prices.json",
        "months": 12,
        "reads_per_month": 1,
    },
    "thesis": {
        "exponents": [10, 16, 20, 24, 27],
        "prices": "config/prices.json",
        "months": 12,
        "reads_per_month": 1,
    },
    "large": {
        "exponents": [28, 30],
        "prices": "config/prices.json",
        "months": 12,
        "reads_per_month": 1,
    },
    "grid": {
        "sizes_mb": GRID_MB,
        "prices": "config/prices.json",
        "months": 12,
        "reads_per_month": 1,
    },
}
DEFAULTS = PLANS["pilot"]
KEYS = ("storage_per_gb_month", "egress_per_gb", "put_per_1000", "get_per_1000")


def _prices(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise InvalidRun(
            f"{path} is missing. Copy config/prices.example.json and fill every value."
        )
    prices = json.loads(p.read_text())
    for key in KEYS:
        block = prices.get(key)
        values = block.values() if isinstance(block, dict) else [block]
        if block is None or any(v is None for v in values):
            raise InvalidRun(f"{path}: '{key}' has an empty value")
    return prices


def _scaled(prices: dict, key: str, factor: float) -> dict:
    out = json.loads(json.dumps(prices))
    out[key] = {k: float(v) * factor for k, v in out[key].items()}
    return out


def run(ctx: RunContext) -> None:
    prices = _prices(ctx.params["prices"])
    names = ctx.rig.view.names
    months, reads = ctx.params["months"], ctx.params["reads_per_month"]
    ctx.summary["currency"] = prices.get("currency", "unspecified")
    ctx.summary["months"] = months
    ctx.summary["reads_per_month"] = reads
    for n in sizes_in_bytes(ctx.params):
        label = size_label(n / (1 << 20))
        fid = ctx.rig.new_id("c03")
        ev = ctx.put(fid, payload_bytes(n))
        measured_total = ev["bytes_on_clouds"]
        costs = {
            s: cost_per_file(s, n, prices, names, months, reads)
            for s in ("plain", "copies3", "nss")
        }
        ratio = costs["nss"]["total"] / costs["copies3"]["total"]
        sens = {}
        for key in KEYS:
            for factor in (0.5, 1.5):
                scaled = _scaled(prices, key, factor)
                c = cost_per_file("nss", n, scaled, names, months, reads)["total"]
                d = cost_per_file("copies3", n, scaled, names, months, reads)["total"]
                sens[f"{key} x{factor}"] = c / d
        ctx.summary[f"cost[{label}]"] = {
            "measured_stored_bytes_nss_ec": measured_total,
            "model_stored_bytes_nss_ec": costs["nss"]["stored_bytes"],
            "plain_one_copy": costs["plain"],
            "three_copies": costs["copies3"],
            "nss_ec": costs["nss"],
            "nss_ec_over_three_copies": ratio,
            "sensitivity_nss_over_three_copies": sens,
        }
        ctx.row(
            size=label,
            nss_ec_total=costs["nss"]["total"],
            three_copies_total=costs["copies3"]["total"],
        )
        ctx.rig.drop(fid)
    ctx.summary["break_even_file_bytes_nss_vs_three_copies"] = break_even_size(
        prices, names, months, reads
    )
