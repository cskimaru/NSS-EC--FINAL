"""Statistics used to report every experiment. Pure Python, no third-party packages.

Methods and sources are listed in docs/EXPERIMENT_DESIGN.md. In short:
- timings: median with the distribution-free order-statistic 95% interval (Le Boudec), IQR, p95,
  p99 only when n >= 299 so that the largest sample bounds the 99th percentile
- ratios and speedups: percentile bootstrap of the ratio of medians
- counts: exact Clopper-Pearson interval, and the 3/N rule of three when nothing was observed
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from typing import Any


def quantile(values: Sequence[float], q: float) -> float:
    """Linear-interpolation quantile (the usual 'type 7')."""
    xs = sorted(values)
    if not xs:
        raise ValueError("no values")
    pos = (len(xs) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def median_ci(values: Sequence[float], z: float = 1.96) -> tuple[float, float, float]:
    """Median with a distribution-free 95% interval from order statistics.

    j = floor(0.5 n - z sqrt(n) / 2), k = ceil(0.5 n + 1 + z sqrt(n) / 2), interval [X(j), X(k)].
    For z = 1.96 this is Le Boudec's 0.980 sqrt(n). For n = 50 it is [X(18), X(33)].
    Below n = 6 no interval exists at 95%, and the range of the sample is returned.
    """
    xs = sorted(values)
    n = len(xs)
    med = quantile(xs, 0.5)
    j = math.floor(0.5 * n - z * math.sqrt(n) / 2)
    k = math.ceil(0.5 * n + 1 + z * math.sqrt(n) / 2)
    if j < 1 or k > n:
        return med, xs[0], xs[-1]
    return med, xs[j - 1], xs[k - 1]


def bootstrap_ci(
    values: Sequence[float],
    statistic,
    reps: int = 4999,
    seed: int = 1,
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Percentile bootstrap interval of any statistic of one sample."""
    rng = random.Random(seed)
    n = len(values)
    out = sorted(statistic([values[rng.randrange(n)] for _ in range(n)]) for _ in range(reps))
    return quantile(out, alpha / 2), quantile(out, 1 - alpha / 2)


def median_of(xs: Sequence[float]) -> float:
    return quantile(xs, 0.5)


def ratio_of_medians(
    a: Sequence[float],
    b: Sequence[float],
    paired: bool = False,
    reps: int = 4999,
    seed: int = 1,
) -> dict:
    """median(a) / median(b) with a percentile bootstrap 95% interval.

    With paired=True the pairs (a_i, b_i) are resampled together.
    """
    if paired and len(a) != len(b):
        raise ValueError("paired samples must have equal length")
    rng = random.Random(seed)
    na, nb = len(a), len(b)
    out = []
    for _ in range(reps):
        if paired:
            idx = [rng.randrange(na) for _ in range(na)]
            ra, rb = [a[i] for i in idx], [b[i] for i in idx]
        else:
            ra = [a[rng.randrange(na)] for _ in range(na)]
            rb = [b[rng.randrange(nb)] for _ in range(nb)]
        out.append(median_of(ra) / median_of(rb))
    out.sort()
    return {
        "ratio": median_of(a) / median_of(b),
        "ci95_low": quantile(out, 0.025),
        "ci95_high": quantile(out, 0.975),
        "median_a": median_of(a),
        "median_b": median_of(b),
        "bootstrap_reps": reps,
    }


def summarize(values: Sequence[float], unit: str = "") -> dict:
    """Median, interval, IQR, p95 and p99 (p99 only where n supports it), plus mean and spread."""
    n = len(values)
    if n == 0:
        return {"n": 0}
    med, lo, hi = median_ci(values)
    out: dict[str, Any] = {
        "n": n,
        "median": med,
        "median_ci95_low": lo,
        "median_ci95_high": hi,
        "iqr": quantile(values, 0.75) - quantile(values, 0.25),
        "p95": quantile(values, 0.95) if n >= 59 else None,
        "p99": quantile(values, 0.99) if n >= 299 else None,
        "min": min(values),
        "max": max(values),
        "mean": sum(values) / n,
        "stdev": statistics_stdev(values),
    }
    if unit:
        out["unit"] = unit
    return out


def statistics_stdev(values: Sequence[float]) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    m = sum(values) / n
    return math.sqrt(sum((v - m) ** 2 for v in values) / (n - 1))


def harmonic_mean(values: Sequence[float]) -> float:
    return len(values) / sum(1 / v for v in values)


def runs_needed(cov: float, relative_half_width: float) -> int:
    """n = (1.96 CoV / e)^2, the runs needed for a 95% interval of relative half-width e."""
    return math.ceil((1.96 * cov / relative_half_width) ** 2)


# ---- proportions -------------------------------------------------------------------------------


def _binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p), summed in log space."""
    if p <= 0:
        return 1.0
    if p >= 1:
        return 1.0 if k >= n else 0.0
    total = 0.0
    for i in range(k + 1):
        logp = (
            math.lgamma(n + 1)
            - math.lgamma(i + 1)
            - math.lgamma(n - i + 1)
            + i * math.log(p)
            + (n - i) * math.log1p(-p)
        )
        total += math.exp(logp)
    return min(total, 1.0)


def clopper_pearson(x: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact two-sided interval for a binomial proportion x/n at confidence 1 - alpha."""
    if n <= 0:
        raise ValueError("n must be positive")
    lo = 0.0
    hi = 1.0
    if x > 0:  # lower: P(X >= x | p) = alpha/2
        a, b = 0.0, x / n
        for _ in range(80):
            m = (a + b) / 2
            if 1 - _binom_cdf(x - 1, n, m) < alpha / 2:
                a = m
            else:
                b = m
        lo = (a + b) / 2
    if x < n:  # upper: P(X <= x | p) = alpha/2
        a, b = x / n, 1.0
        for _ in range(80):
            m = (a + b) / 2
            if _binom_cdf(x, n, m) > alpha / 2:
                a = m
            else:
                b = m
        hi = (a + b) / 2
    return lo, hi


def upper_bound_zero_events(n: int, confidence: float = 0.95) -> float:
    """Exact one-sided upper bound on a rate after 0 events in n trials, 1 - (1-c)^(1/n)."""
    return 1 - (1 - confidence) ** (1 / n)


def rule_of_three(n: int) -> float:
    return 3 / n


def proportion(x: int, n: int) -> dict:
    """x of n with the exact interval, and the one-sided upper bound when x is 0."""
    lo, hi = clopper_pearson(x, n)
    out = {
        "count": x,
        "of": n,
        "fraction": x / n,
        "clopper_pearson_95_low": lo,
        "clopper_pearson_95_high": hi,
    }
    if x == 0:
        out["upper_95_bound_on_rate_if_zero_events"] = upper_bound_zero_events(n)
    return out


# ---- distributions -----------------------------------------------------------------------------


def _gamma_q(a: float, x: float) -> float:
    """Regularized upper incomplete gamma Q(a, x), series and continued fraction."""
    if x <= 0:
        return 1.0
    if x < a + 1:
        term = total = 1 / a
        ap = a
        for _ in range(10000):
            ap += 1
            term *= x / ap
            total += term
            if abs(term) < abs(total) * 1e-15:
                break
        return 1 - total * math.exp(-x + a * math.log(x) - math.lgamma(a))
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / b
    h = d
    for i in range(1, 10000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def chi2_sf(x: float, df: int) -> float:
    """P(chi-square with df degrees of freedom >= x)."""
    return _gamma_q(df / 2, x / 2)


def chi2_byte_test(blob: bytes) -> tuple[float, float]:
    """Chi-square statistic and p-value of the 256-bin byte histogram against uniform."""
    n = len(blob)
    counts = [0] * 256
    for b in blob:
        counts[b] += 1
    expected = n / 256
    stat = sum((c - expected) ** 2 / expected for c in counts)
    return stat, chi2_sf(stat, 255)


def shannon_entropy(blob: bytes) -> float:
    n = len(blob)
    counts = [0] * 256
    for b in blob:
        counts[b] += 1
    return -sum(c / n * math.log2(c / n) for c in counts if c)


def expected_entropy_uniform(n_bytes: int) -> float:
    """Plug-in entropy expected for n uniform random bytes, 8 - 255 / (2 n ln 2) (Miller-Madow)."""
    return 8 - 255 / (2 * n_bytes * math.log(2))


def binomial_half_pmf(k: int, n: int = 256) -> float:
    return math.exp(
        math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) - n * math.log(2)
    )


def hamming_gof(distances: Sequence[int], n_bits: int = 256) -> dict:
    """Chi-square goodness of fit of Hamming distances to Binomial(n_bits, 1/2).

    Bins in the tails are merged until each expected count is at least 5.
    """
    total = len(distances)
    observed = [0] * (n_bits + 1)
    for d in distances:
        observed[d] += 1
    bins: list[tuple[float, int]] = []
    exp_acc = obs_acc = 0.0
    for k in range(n_bits + 1):
        exp_acc += total * binomial_half_pmf(k, n_bits)
        obs_acc += observed[k]
        if exp_acc >= 5:
            bins.append((exp_acc, int(obs_acc)))
            exp_acc = obs_acc = 0.0
    if exp_acc or obs_acc:
        e, o = bins[-1]
        bins[-1] = (e + exp_acc, o + int(obs_acc))
    stat = sum((o - e) ** 2 / e for e, o in bins)
    df = len(bins) - 1
    mean = sum(distances) / total
    sd = statistics_stdev(list(distances))
    half = 1.96 * (n_bits**0.5 / 2) / math.sqrt(total)
    return {
        "n": total,
        "mean_bits": mean,
        "mean_ci95_low": mean - half,
        "mean_ci95_high": mean + half,
        "stdev_bits": sd,
        "expected_mean_bits": n_bits / 2,
        "expected_stdev_bits": math.sqrt(n_bits) / 2,
        "chi2": stat,
        "df": df,
        "p_value": chi2_sf(stat, df),
    }


# ---- NIST SP 800-22 tests 2.1 and 2.3 on one bit sequence ---------------------------------


def _sequence(blob: bytes, n_bits: int) -> int:
    """The first n_bits bits (n_bits a multiple of 8) as one integer, first bit most significant."""
    return int.from_bytes(blob[: n_bits // 8], "big")


def sp800_22_frequency(blob: bytes, n_bits: int = 1_000_000) -> float:
    """Frequency (monobit) test, p-value."""
    ones = _sequence(blob, n_bits).bit_count()
    s = 2 * ones - n_bits
    return math.erfc(abs(s) / math.sqrt(n_bits) / math.sqrt(2))


def sp800_22_runs(blob: bytes, n_bits: int = 1_000_000) -> float:
    """Runs test, p-value. Returns 0.0 when the frequency prerequisite fails."""
    x = _sequence(blob, n_bits)
    pi = x.bit_count() / n_bits
    if abs(pi - 0.5) >= 2 / math.sqrt(n_bits):
        return 0.0
    transitions = ((x ^ (x >> 1)) & ((1 << (n_bits - 1)) - 1)).bit_count()
    v = 1 + transitions
    return math.erfc(
        abs(v - 2 * n_bits * pi * (1 - pi)) / (2 * math.sqrt(2 * n_bits) * pi * (1 - pi))
    )


def acceptable_proportion_band(m: int, alpha: float = 0.01) -> tuple[float, float]:
    """SP 800-22 band for the proportion of sequences that pass, (1-a) +- 3 sqrt(a(1-a)/m)."""
    p = 1 - alpha
    d = 3 * math.sqrt(p * (1 - p) / m)
    return p - d, p + d
