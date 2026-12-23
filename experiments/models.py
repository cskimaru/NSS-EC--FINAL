"""Closed-form models. These are arithmetic on stated inputs, not measurements.

Nothing here has a built-in price, SLA figure or probability. Every input is an argument, and the
experiments and the `model` command print the inputs next to the outputs.
"""

from __future__ import annotations

import math

from core.constants import NONCE_LEN, NUM_CSP, RS_K, RS_N, TAG_LEN

GIB = 1024**3


# ---- storage ---------------------------------------------------------------------------------


def nss_shard_bytes(size: int) -> int:
    return NONCE_LEN + math.ceil(size / RS_K) + TAG_LEN


def nss_stored_bytes(size: int, share_bytes: float = 269.0) -> float:
    """9 shards of ceil(S/6)+28 bytes plus 3 shares."""
    return RS_N * nss_shard_bytes(size) + NUM_CSP * share_bytes


def nss_overhead(size: int, share_bytes: float = 269.0) -> float:
    return nss_stored_bytes(size, share_bytes) / size


# ---- availability and durability ----------------------------------------------------------------


def read_availability(a: list[float], a_owner_key: float = 1.0) -> float:
    """A read needs at least 2 of 3 clouds (6 shards and 2 shares) and the owner key path."""
    a1, a2, a3 = a
    p = a1 * a2 * a3 + a1 * a2 * (1 - a3) + a1 * (1 - a2) * a3 + (1 - a1) * a2 * a3
    return a_owner_key * p


def write_availability(a: list[float], a_owner_key: float = 1.0) -> float:
    """The implemented write needs all three clouds."""
    return a_owner_key * a[0] * a[1] * a[2]


def single_availability(a: float) -> float:
    return a


def three_copies_read_availability(a: list[float]) -> float:
    q = 1.0
    for x in a:
        q *= 1 - x
    return 1 - q


def correlated_read_availability(a: list[float], rho: float, a_common: float) -> float:
    """(1 - rho) independent + rho common-mode, the sensitivity form used in the design."""
    return (1 - rho) * read_availability(a) + rho * a_common


def downtime_minutes(availability: float, days: float = 30) -> float:
    return (1 - availability) * days * 24 * 60


def object_loss_probability(q: list[float]) -> float:
    """Any two of three clouds lose the object in a year: q1q2 + q1q3 + q2q3 (small q)."""
    q1, q2, q3 = q
    return q1 * q2 + q1 * q3 + q2 * q3


def key_custody_loss(c: float, k: int = 3, n: int = 5) -> float:
    """Probability that fewer than k of n custodian shares survive, each lost with probability c."""
    return sum(math.comb(n, j) * c**j * (1 - c) ** (n - j) for j in range(n - k + 1, n + 1))


# ---- security ----------------------------------------------------------------------------------


def guessing_bound(guesses: float, key_bits: int = 256) -> float:
    """Pr[success] <= q / 2^bits for q offline guesses of a uniformly random key."""
    return guesses / 2**key_bits


def aesgcm_invocations_per_key() -> int:
    """Each (file, shard) key encrypts exactly once, so invocations per key is 1 (limit 2^32)."""
    return 1


# ---- sovereignty -------------------------------------------------------------------------------


def hhi(shares: list[float]) -> float:
    total = sum(shares)
    return sum((x / total) ** 2 for x in shares)


def f_max(shares: list[float]) -> float:
    return max(shares) / sum(shares)


# ---- cost --------------------------------------------------------------------------------------


def cost_per_file(
    scheme: str,
    size: int,
    prices: dict,
    names: list[str],
    months: float,
    reads_per_month: float,
    share_bytes: float = 269.0,
) -> dict:
    """Storage, request and egress cost of one file for a horizon, from the stated prices.

    prices holds storage_per_gb_month, egress_per_gb, put_per_1000 and get_per_1000, each a dict
    by provider name. Schemes are plain (one cloud), copies3 (a full copy at each cloud) and nss.
    Every scheme is read from the cloud or clouds with the lowest egress price, so no scheme is
    charged for a read set that another scheme could have avoided. plain is stored at whichever
    single cloud gives the lowest total. A read of nss takes 3 shards and a share from each of the
    two cheapest clouds (6 shards and 2 shares), 4 GET requests per cloud.
    """

    def p(key: str, i: int) -> float:
        return float(prices[key][names[i]])

    def total(
        stored: list[float], puts: list[float], gets: list[float], egress: list[float]
    ) -> dict:
        storage = sum(stored[i] / GIB * p("storage_per_gb_month", i) * months for i in range(3))
        put = sum(puts[i] / 1000 * p("put_per_1000", i) for i in range(3))
        get = sum(
            gets[i] / 1000 * p("get_per_1000", i) * months * reads_per_month for i in range(3)
        )
        out = sum(
            egress[i] / GIB * p("egress_per_gb", i) * months * reads_per_month for i in range(3)
        )
        return {
            "storage": storage,
            "requests": put + get,
            "egress": out,
            "total": storage + put + get + out,
            "stored_bytes": sum(stored),
        }

    cheapest = sorted(range(3), key=lambda i: p("egress_per_gb", i))
    if scheme == "plain":
        best: dict | None = None
        for c in range(3):
            one = lambda v, c=c: [v if i == c else 0.0 for i in range(3)]  # noqa: E731
            cost = total(one(size), one(1), one(1), one(size))
            if best is None or cost["total"] < best["total"]:
                best = cost | {"read_from": [names[c]]}
        assert best is not None
        return best
    if scheme == "copies3":
        r = cheapest[0]
        gets = [1.0 if i == r else 0.0 for i in range(3)]
        egress = [float(size) if i == r else 0.0 for i in range(3)]
        return total([size] * 3, [1] * 3, gets, egress) | {"read_from": [names[r]]}
    if scheme == "nss":
        per = 3 * nss_shard_bytes(size) + share_bytes
        two = cheapest[:2]
        gets = [4.0 if i in two else 0.0 for i in range(3)]
        egress = [per if i in two else 0.0 for i in range(3)]
        return total([per] * 3, [4] * 3, gets, egress) | {"read_from": [names[i] for i in two]}
    raise ValueError(scheme)


def break_even_size(
    prices: dict, names: list[str], months: float, reads_per_month: float
) -> float | None:
    """File size in bytes above which NSS-EC costs less than three full copies, or None.

    Both costs are linear in the size S, so the crossover is where they are equal.
    """
    small, large = 1, 1 << 40
    d_small = (
        cost_per_file("nss", small, prices, names, months, reads_per_month)["total"]
        - cost_per_file("copies3", small, prices, names, months, reads_per_month)["total"]
    )
    d_large = (
        cost_per_file("nss", large, prices, names, months, reads_per_month)["total"]
        - cost_per_file("copies3", large, prices, names, months, reads_per_month)["total"]
    )
    if d_small <= 0:
        return 0.0
    if d_large >= 0:
        return None
    return small + (large - small) * d_small / (d_small - d_large)
