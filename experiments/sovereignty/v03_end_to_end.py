"""V03 (was T17) Sovereignty on the real clouds, end to end.

(a) Window scan. The first and middle 16-byte windows of the plaintext, its SHA-256 digest in raw
and hex form, are searched in every stored object. Structured (low entropy) files are used so a
leak would show. (b) Metadata inventory. The names, sizes and listing fields every cloud can see.
(c) Bytes by data-location jurisdiction and by the jurisdiction of the company that runs the
cloud. The companies behind the three simulated clouds are all United States companies, so the
corporate concentration is 1.0 whatever the bucket region is (18 U.S.C. 2713 reaches data held
abroad). The bucket region is not a legal statement. (d) Reads with one and with two clouds
unavailable, by client-side exclusion.
"""

import hashlib

from core.constants import NUM_CSP
from experiments.harness import RunContext, payload_bytes
from experiments.stats import proportion

ID = "V03_end_to_end"
TITLE = "Sovereignty properties on the real clouds"
GOAL = "sovereignty"
PLANS = {
    "pilot": {"low_entropy_files": 2, "random_files": 2, "file_bytes": 1 << 18},
    "thesis": {"low_entropy_files": 30, "random_files": 30, "file_bytes": 1 << 20},
}
DEFAULTS = PLANS["pilot"]
TEXT = b"CONFIDENTIAL payroll ledger 2026 account 000123456789 "
# Data-location region of each simulated cloud, and the country of the company that runs it.
CLOUD_REGION = ["Japan", "Asia-Pacific", "United States"]
CLOUD_COMPANY_COUNTRY = ["United States", "United States", "United States"]


def run(ctx: RunContext) -> None:
    view = ctx.rig.view
    scanned = leaks = 0
    metadata: set[str] = set()
    by_region: dict[str, int] = {}
    by_company: dict[str, int] = {}
    reads_one = [0, 0]
    reads_two = [0, 0]
    plaintext_released = 0
    kinds = [
        ("low_entropy", ctx.params["low_entropy_files"]),
        ("random", ctx.params["random_files"]),
    ]
    for kind, count in kinds:
        for _ in range(count):
            n = ctx.params["file_bytes"]
            data = (TEXT * (n // len(TEXT) + 1))[:n] if kind == "low_entropy" else payload_bytes(n)
            fid = ctx.rig.new_id("v03")
            ev = ctx.put(fid, data, detail=True)
            digest = hashlib.sha256(data).digest()
            needles = [digest, digest.hex().encode(), data[:16], data[n // 2 : n // 2 + 16]]
            for csp, c in enumerate(ev["clouds"]):
                by_region[CLOUD_REGION[csp]] = by_region.get(CLOUD_REGION[csp], 0) + c["bytes"]
                company = CLOUD_COMPANY_COUNTRY[csp]
                by_company[company] = by_company.get(company, 0) + c["bytes"]
                for obj in c["objects_detail"]:
                    blob = view.read(csp, obj["name"])
                    metadata.add(obj["name"].split("/", 1)[1].rsplit("_", 1)[0])
                    for needle in needles:
                        scanned += 1
                        leaks += needle in blob
            for down in range(NUM_CSP):
                back, _ = ctx.rig.get(fid, [c for c in range(NUM_CSP) if c != down])
                reads_one = [reads_one[0] + (back == data), reads_one[1] + 1]
            for alive in range(NUM_CSP):
                reads_two[1] += 1
                try:
                    back, _ = ctx.rig.get(fid, [alive])
                    plaintext_released += len(back)
                    reads_two[0] += back == data
                except Exception:
                    pass
            ctx.rig.drop(fid)
    total = sum(by_region.values())
    ctx.summary["plaintext_windows_and_hashes_found_in_stored_objects"] = proportion(leaks, scanned)
    ctx.summary["object_name_kinds_visible_to_every_cloud"] = sorted(metadata)
    ctx.summary["bytes_by_data_location"] = {
        k: {"bytes": v, "fraction": v / total} for k, v in sorted(by_region.items())
    }
    ctx.summary["bytes_by_company_country"] = {
        k: {"bytes": v, "fraction": v / total} for k, v in sorted(by_company.items())
    }
    ctx.summary["reads_with_one_cloud_excluded"] = {
        "correct": reads_one[0],
        "attempts": reads_one[1],
    }
    ctx.summary["reads_with_two_clouds_excluded"] = {
        "correct": reads_two[0],
        "attempts": reads_two[1],
        "plaintext_bytes_returned": plaintext_released,
    }
    ctx.notes.append("jurisdiction table is the owner's mapping in this file, not a legal opinion")
