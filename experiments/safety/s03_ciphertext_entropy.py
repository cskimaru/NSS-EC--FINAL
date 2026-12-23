"""S03 (was T05) Statistical look of the stored shards.

The plaintext is deliberately structured (all zeros, a repeated text, and random for reference),
so that a leak of structure would show. Per shard: plug-in Shannon entropy against the value
expected for uniform random bytes of the same length, the chi-square test of the byte histogram,
and NIST SP 800-22 tests 2.1 (frequency) and 2.3 (runs) on the first 10^6 bits. SP 800-22 results
are reported as the proportion of sequences that pass at alpha = 0.01 against the acceptance band.
Only these two of the 15 SP 800-22 tests are run. SP 800-90B does not apply to ciphertext. A
randomness test on AES-GCM output only exposes gross errors such as a fixed key or nonce reuse.
"""

from core.constants import RS_N, SHARDS_PER_CSP
from experiments.harness import MB, RunContext, size_label
from experiments.stats import (
    acceptable_proportion_band,
    chi2_byte_test,
    expected_entropy_uniform,
    shannon_entropy,
    sp800_22_frequency,
    sp800_22_runs,
    summarize,
)

ID = "S03_ciphertext_entropy"
TITLE = "Entropy and randomness tests of the stored shards"
GOAL = "safety"
PLANS = {
    "pilot": {"size_mb": 1, "files_per_type": 2},
    "thesis": {"size_mb": 1, "files_per_type": 112},
}
DEFAULTS = PLANS["pilot"]
TEXT = (b"NSS-EC confidential record 0123456789 salary payroll ledger " * 20)[:1024]
SEQ_BYTES = 125_000  # 10^6 bits


def _plaintext(kind: str, n: int) -> bytes:
    import os

    if kind == "zeros":
        return bytes(n)
    if kind == "repeated_text":
        return (TEXT * (n // len(TEXT) + 1))[:n]
    return os.urandom(n)


def run(ctx: RunContext) -> None:
    n = int(ctx.params["size_mb"] * MB)
    for kind in ("zeros", "repeated_text", "random"):
        gaps, chi_p, freq_p, runs_p, plain_h = [], [], [], [], []
        for _ in range(ctx.params["files_per_type"]):
            data = _plaintext(kind, n)
            fid = ctx.rig.new_id("s03")
            ctx.put(fid, data)
            plain_h.append(shannon_entropy(data))
            for i in range(RS_N):
                blob = ctx.rig.view.read(i // SHARDS_PER_CSP, f"{fid}/shard_{i}")
                gaps.append(shannon_entropy(blob) - expected_entropy_uniform(len(blob)))
                chi_p.append(chi2_byte_test(blob)[1])
                freq_p.append(sp800_22_frequency(blob[:SEQ_BYTES]))
                runs_p.append(sp800_22_runs(blob[:SEQ_BYTES]))
            ctx.rig.drop(fid)
        m = len(freq_p)
        lo, hi = acceptable_proportion_band(m)
        deciles = [sorted(chi_p)[min(m - 1, int(m * q / 10))] for q in range(1, 10)]
        ctx.summary[f"plaintext_entropy_bits_per_byte[{kind}]"] = summarize(plain_h, "bits/byte")
        ctx.summary[f"shard_entropy_minus_uniform_expectation[{kind}]"] = summarize(
            gaps, "bits/byte"
        )
        ctx.summary[f"chi2_byte_test_p_below_0.01[{kind}]"] = {
            "shards": m,
            "p_below_0.01": sum(p < 0.01 for p in chi_p),
            "expected_if_uniform": round(m * 0.01, 2),
            "p_value_deciles_expected_0.1_to_0.9": [round(d, 3) for d in deciles],
        }
        for name, ps in (("frequency", freq_p), ("runs", runs_p)):
            passed = sum(p >= 0.01 for p in ps)
            ctx.summary[f"sp800_22_{name}[{kind}]"] = {
                "sequences": m,
                "passed_at_alpha_0.01": passed,
                "proportion": passed / m,
                "acceptance_band": [round(lo, 4), round(hi, 4)],
                "inside_band": lo <= passed / m <= hi,
            }
    ctx.notes.append(
        f"file size {size_label(ctx.params['size_mb'])}; one 10^6-bit sequence per shard; "
        "SP 800-22 tests 2.1 and 2.3 only"
    )
