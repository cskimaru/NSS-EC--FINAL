"""The statistics are checked against values worked out by hand or fixed by the method."""

import math
import os
import unittest

from experiments import stats


class Stats(unittest.TestCase):
    def test_median_interval_indices_for_n_50(self):
        xs = list(range(1, 51))
        med, lo, hi = stats.median_ci(xs)
        self.assertEqual((lo, hi), (18, 33))  # X(18), X(33)
        self.assertAlmostEqual(med, 25.5)

    def test_median_interval_indices_for_n_100(self):
        _, lo, hi = stats.median_ci(list(range(1, 101)))
        self.assertEqual((lo, hi), (40, 61))

    def test_zero_event_bound_matches_rule_of_three(self):
        self.assertAlmostEqual(stats.upper_bound_zero_events(900), 0.003325, places=5)
        self.assertAlmostEqual(stats.rule_of_three(900), 0.003333, places=5)
        lo, hi = stats.clopper_pearson(0, 900)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 1 - 0.025 ** (1 / 900), places=6)

    def test_clopper_pearson_known_value(self):
        lo, hi = stats.clopper_pearson(5, 20)  # published exact interval 0.0866 to 0.4910
        self.assertAlmostEqual(lo, 0.0866, places=3)
        self.assertAlmostEqual(hi, 0.4910, places=3)

    def test_chi_square_tail(self):
        self.assertAlmostEqual(stats.chi2_sf(3.841458820694124, 1), 0.05, places=6)
        self.assertAlmostEqual(stats.chi2_sf(293.2478350807, 255), 0.05, places=3)

    def test_entropy_reference_and_random(self):
        blob = os.urandom(174_763)
        self.assertLess(
            abs(stats.shannon_entropy(blob) - stats.expected_entropy_uniform(len(blob))), 0.003
        )
        self.assertAlmostEqual(stats.expected_entropy_uniform(174_763), 7.99895, places=4)
        self.assertEqual(stats.shannon_entropy(bytes(1000)), 0.0)

    def test_sp800_22_band_for_1000_sequences(self):
        lo, hi = stats.acceptable_proportion_band(1000)
        self.assertAlmostEqual(lo, 0.98056, places=4)
        self.assertAlmostEqual(hi, 0.99944, places=4)

    def test_sp800_22_tests_on_random_and_constant(self):
        blob = os.urandom(125_000)
        self.assertGreater(stats.sp800_22_frequency(blob), 0.0001)
        self.assertEqual(stats.sp800_22_frequency(bytes(125_000)), 0.0)

    def test_hamming_of_independent_keys_looks_binomial(self):
        ds = [
            sum(bin(a ^ b).count("1") for a, b in zip(os.urandom(32), os.urandom(32), strict=True))
            for _ in range(3000)
        ]
        res = stats.hamming_gof(ds)
        self.assertLess(abs(res["mean_bits"] - 128), 1.0)
        self.assertGreater(res["p_value"], 1e-4)
        self.assertTrue(math.isclose(res["expected_stdev_bits"], 8.0))

    def test_ratio_of_medians(self):
        r = stats.ratio_of_medians([10.0] * 30, [5.0] * 30, reps=200)
        self.assertEqual((r["ratio"], r["ci95_low"], r["ci95_high"]), (2.0, 2.0, 2.0))

    def test_p99_only_with_enough_samples(self):
        self.assertIsNone(stats.summarize(list(range(100)))["p99"])
        self.assertIsNotNone(stats.summarize(list(range(300)))["p99"])

    def test_runs_needed(self):
        self.assertEqual(stats.runs_needed(0.10, 0.02), 97)


if __name__ == "__main__":
    unittest.main()
