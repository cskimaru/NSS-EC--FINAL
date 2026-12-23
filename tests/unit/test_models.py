import math

import pytest

from experiments import models


def test_overhead_at_one_mib_matches_the_measured_value():
    # measured on the real clouds: 1 MiB file, shares of 269 bytes
    assert models.nss_overhead(1 << 20) == pytest.approx(1.50101, abs=1e-5)


def test_read_availability_two_of_three_formula():
    a = 0.99
    assert models.read_availability([a, a, a]) == pytest.approx(3 * a**2 - 2 * a**3)


def test_owner_key_path_multiplies_in():
    assert models.read_availability([1, 1, 1], 0.9) == pytest.approx(0.9)


def test_three_copies_read_needs_one_of_three():
    assert models.three_copies_read_availability([0.9] * 3) == pytest.approx(1 - 0.1**3)


def test_write_needs_all_three():
    assert models.write_availability([0.9] * 3) == pytest.approx(0.729)


def test_custody_loss_three_of_five():
    # fewer than 3 survive means 3 or more of 5 are lost
    c = 0.1
    want = sum(math.comb(5, j) * c**j * (1 - c) ** (5 - j) for j in (3, 4, 5))
    assert models.key_custody_loss(c) == pytest.approx(want)


def test_hhi_and_fmax_even_split():
    assert models.hhi([1, 1, 1]) == pytest.approx(1 / 3)
    assert models.f_max([1, 1, 1]) == pytest.approx(1 / 3)
    assert models.hhi([5, 0, 0]) == 1.0


def test_guessing_bound():
    assert models.guessing_bound(2**40) == 2.0 ** (40 - 256)


PRICES = {
    k: {"a": v, "b": v, "c": v}
    for k, v in (
        ("storage_per_gb_month", 0.02),
        ("egress_per_gb", 0.09),
        ("put_per_1000", 0.005),
        ("get_per_1000", 0.0004),
    )
}


def test_break_even_is_where_the_two_costs_meet():
    names = ["a", "b", "c"]
    s = models.break_even_size(PRICES, names, 12, 1)
    assert s is not None and s > 0
    nss = models.cost_per_file("nss", int(s), PRICES, names, 12, 1)["total"]
    cop = models.cost_per_file("copies3", int(s), PRICES, names, 12, 1)["total"]
    assert nss == pytest.approx(cop, rel=1e-3)


def test_reads_are_served_from_the_cheapest_egress_clouds_for_every_scheme():
    prices = {k: dict(v) for k, v in PRICES.items()}
    prices["egress_per_gb"] = {"a": 0.12, "b": 0.087, "c": 0.114}
    names = ["a", "b", "c"]
    assert models.cost_per_file("copies3", 1 << 20, prices, names, 12, 1)["read_from"] == ["b"]
    assert models.cost_per_file("nss", 1 << 20, prices, names, 12, 1)["read_from"] == ["b", "c"]
    assert models.cost_per_file("plain", 1 << 20, prices, names, 12, 1)["read_from"] == ["b"]
