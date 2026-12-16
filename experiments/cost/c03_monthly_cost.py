"""C03 (was T18) Monthly cost. Measured bytes and request counts times prices the owner supplies.

config/prices.json is written by the owner from the providers' price pages. Nothing here is a
built-in price. Without the file the run is INVALID. Three schemes are written to the clouds and
measured: one plain copy, three full copies and NSS-EC.
"""

import json
from pathlib import Path

from core.constants import NUM_CSP
from experiments.harness import InvalidRun, RunContext, payload

ID = "C03_monthly_cost"
TITLE = "Monthly storage cost from measured bytes"
GOAL = "cost"
DEFAULTS = {
    "sizes_mb": [100],
    "reps": 1,
    "prices": "config/prices.json",
    "months": 1,
    "reads_per_month": 1,
}

GB = 1024**3


def _prices(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise InvalidRun(
            f"{path} is missing. Copy config/prices.example.json and fill every value."
        )
    prices = json.loads(p.read_text())
    for key in ("storage_per_gb_month", "egress_per_gb", "put_per_1000", "get_per_1000"):
        block = prices.get(key)
        values = block.values() if isinstance(block, dict) else [block]
        if block is None or any(v is None for v in values):
            raise InvalidRun(f"{path}: '{key}' has an empty value")
    return prices


def _per(prices: dict, key: str, name: str) -> float:
    block = prices[key]
    return float(block[name] if isinstance(block, dict) else block)


def _cost(prices, names, stored, puts, gets, egress):
    storage = sum(
        stored[c] / GB * _per(prices, "storage_per_gb_month", names[c]) for c in range(NUM_CSP)
    )
    req = sum(
        puts[c] / 1000 * _per(prices, "put_per_1000", names[c])
        + gets[c] / 1000 * _per(prices, "get_per_1000", names[c])
        for c in range(NUM_CSP)
    )
    out = sum(egress[c] / GB * _per(prices, "egress_per_gb", names[c]) for c in range(NUM_CSP))
    return {"storage": storage, "requests": req, "egress": out, "total": storage + req + out}


def run(ctx: RunContext) -> None:
    prices = _prices(ctx.params["prices"])
    names = ctx.rig.view.names
    reads = ctx.params["reads_per_month"]
    ctx.summary = {
        "currency": prices.get("currency", "unspecified"),
        "prices_file": ctx.params["prices"],
    }
    for size in ctx.params["sizes_mb"]:
        data = payload(size)
        n = len(data)

        fid = ctx.rig.new_id("t18p")
        ctx.rig.view.write(0, f"{fid}/obj", data)
        stored = [len(data), 0, 0]
        cost = _cost(prices, names, stored, [1, 0, 0], [reads, 0, 0], [reads * n, 0, 0])
        ctx.row(
            scheme="plain, one cloud",
            size_mb=size,
            stored_bytes=sum(stored),
            **{k: round(v, 8) for k, v in cost.items()},
        )
        ctx.evidence.append(
            {"file_id": fid, "data_bytes": n, "clouds": [{"cloud": names[0], "bytes": n}]}
        )

        fid = ctx.rig.new_id("t18r")
        for c in range(NUM_CSP):
            ctx.rig.view.write(c, f"{fid}/copy", data)
        cost = _cost(prices, names, [n] * 3, [1] * 3, [0, 0, reads], [0, 0, reads * n])
        ctx.row(
            scheme="three full copies",
            size_mb=size,
            stored_bytes=3 * n,
            **{k: round(v, 8) for k, v in cost.items()},
        )
        ctx.evidence.append(
            {
                "file_id": fid,
                "data_bytes": n,
                "clouds": [{"cloud": names[c], "bytes": n} for c in range(NUM_CSP)],
            }
        )

        fid = ctx.rig.new_id("t18n")
        ev = ctx.put(fid, data)
        stored = [c["bytes"] for c in ev["clouds"]]
        puts = [c["objects"] for c in ev["clouds"]]
        gets = [4, 4, 0]  # a read takes 6 shards and 2 shares from two clouds
        egress = [
            stored[0],
            stored[1],
            0,
        ]  # clouds 0 and 1 give all they hold: 3 shards and a share
        for _ in range(reads):
            ctx.rig.get(fid, [0, 1])
        cost = _cost(
            prices, names, stored, puts, [g * reads for g in gets], [e * reads for e in egress]
        )
        ctx.row(
            scheme="NSS-EC",
            size_mb=size,
            stored_bytes=sum(stored),
            **{k: round(v, 8) for k, v in cost.items()},
        )
    ctx.notes.append(
        "NSS-EC read modelled as 6 shards and 2 shares from clouds 0 and 1. "
        "Egress is every byte held by those two clouds for the file."
    )
    ctx.verdict = "MEASURED"
