# Tracker

The living record of what is done, what is next and what changed. It is updated in the same commit as every change, and a copy is kept in the claude.ai Project at `nss-ec-final/TRACKER.md`.

Last update: 2026-12-16, branch `standards-and-skills`.

## Rule for every experiment
An experiment counts only if real bytes reached all three clouds. After each upload the harness lists every bucket and checks that each cloud holds 3 shards of the exact expected size and 1 share. If not, the run is saved with status `INVALID` and its numbers are never quoted. Every result file carries the per-cloud object names and bytes as evidence. Test objects are deleted at the end of the run and anything left behind is written into the file.

## Experiments
Ids are ordered by goal: S safety, V sovereignty, C cost, R resilience. The Old test column maps to the earlier repository.

Status values. `ported` means written and checked against in-memory clouds only. `run` means the owner ran it on the workstation and the file is in `results/`.

| Id | Old test | Goal | Folder | Status | Notes |
|---|---|---|---|---|---|
| S01_roundtrip | T14 | Safety | experiments/safety | ported | upload, download, hash match, MB/s, bytes per cloud |
| S02_tamper_detection | T03 tamper, T15 | Safety | experiments/safety | ported | 9 shards x 3 positions plus 3 shares per file, detection rate |
| S03_ciphertext_entropy | T05 entropy | Safety | experiments/safety | ported | structured plaintext so plaintext and shard entropy differ |
| S04_erasure_recovery | T04 | Safety | experiments/safety | ported | 84 combinations of 6, 126 of 5, seven cloud outage sets |
| V01_placement | T01 key placement | Sovereignty | experiments/sovereignty | ported | the old test sent nothing to the clouds, this one fails if it does not |
| V02_collusion | T02, T05 adversary | Sovereignty | experiments/sovereignty | ported | one, two, three colluding clouds without K'. T05 adversary is merged here |
| V03_end_to_end | new | Sovereignty | experiments/sovereignty | ported | no plain hash stored, one cloud down reads, two down fails safely, bytes by jurisdiction. Destroying K is not run on the real token |
| C01_storage_overhead | T10 | Cost | experiments/cost | ported | overhead ratio against 1.5 |
| C02_scheme_comparison | T11 | Cost | experiments/cost | ported | plain, AES-GCM, RS only, three copies, NSS-EC, all written to the clouds |
| C03_monthly_cost | new | Cost | experiments/cost | ported, needs prices | needs `config/prices.json` from the owner, otherwise INVALID |
| R01_one_cloud_down | T06 | Resilience | experiments/resilience | ported | each cloud left out in turn |
| R02_two_clouds_down | T07 | Resilience | experiments/resilience | ported | two or three clouds out, must refuse, never wrong data |
| R03_stage_timing | T03 overhead, T01 parallel encode | Resilience | experiments/resilience | ported | prepare, store, download times |
| R04_parallel_transfer | T12 | Resilience | experiments/resilience | ported | parallel against sequential, order alternated |
| R05_concurrent_clients | T16 | Resilience | experiments/resilience | ported | 1, 2, 4, 8 clients |
| T09 | T09 provider replacement | Sovereignty | not yet | blocked | needs a fourth bucket on Silo S3, owner to create `nss-azure-new` |
| T13 | T13 TCP RTO | Resilience | not yet | blocked | needs `tc netem` with sudo on the workstation, and a decision on the transport since the new design talks plain S3 |
| T08 | T08 rekeying | none | dropped | dropped | the design has no key rotation, K' and crypto-shredding replace it |

Pass or fail checks that run without the clouds are in `tests/` and are listed in `docs/TEST_PLAN.md`.

## Improvements made
| Date | Change | Why |
|---|---|---|
| 2026-12-16 | `experiments/` package with a shared harness | one place for evidence, results files and cleanup |
| 2026-12-16 | Real-cloud guard in `Rig.put` | a run that sends nothing is void, not a result |
| 2026-12-16 | `Orchestrator.prepare`, `store`, `download(available=...)` | stage timing, parallel against sequential, and modelled cloud outages without touching the clouds |
| 2026-12-16 | `tests/unit/test_experiment_harness.py` | proves a cloud that drops its objects makes the run INVALID |
| 2026-12-16 | No pass, fail or verdict words. Each run prints bytes confirmed at each cloud and counts out of totals | labels say nothing, numbers can be checked |
| 2026-12-16 | Headline measures per experiment: Hamming distance of real against adversary-derived shard keys (V02), upper 95% bound on miss rate when zero misses (S02, S04, V02), read latency change with one cloud down (R01) | each experiment reports a quantity the thesis can argue from |
| 2026-12-16 | `scripts/run_overnight.sh` and `python -m experiments summary` | one unattended run of every experiment, then `results/SUMMARY.md` |
| 2026-12-16 | `config/prices.example.json` with empty values | no price is built in, the owner enters them |

## Decisions
- Cloud outages in S04, R01, R02 and V03 are modelled by reading with a cloud excluded. The clouds themselves are not switched off.
- Sizes and repetitions are set on the command line. The defaults are small. The thesis runs use the owner's chosen sizes and are recorded in each file.
- Money is computed only from measured bytes and request counts times the owner's prices.

## Next actions for the owner
0. Overnight: `nohup systemd-inhibit --what=idle:sleep scripts/run_overnight.sh > /dev/null 2>&1 &`, then read `results/SUMMARY.md` and `logs/`.
1. Pull the branch on the workstation, start the services, run `python -m experiments check`.
2. Run one experiment first, `python -m experiments run V01_placement`, and read the per-cloud bytes in the result file.
3. Copy `config/prices.example.json` to `config/prices.json` and fill every value from the provider price pages.
4. Run the rest, then commit the files in `results/`.
5. Decide T09 (create the fourth bucket) and T13 (sudo for `tc netem`, and the transport question).

## Open items
- Nothing in this list has been run on the real clouds yet.
- `core/__init__.py` docstring mentions the assistant's instruction file. Changing it needs a re-freeze and a `[CORE-CHANGE]` pull request, owner decision pending.
- History rewrite of `main` commit fa9e40d to remove the assistant as author, only with the owner's explicit permission.
- Pull request for `standards-and-skills`, then first CI result.
- Tag `core-v1.0.0` after the tests pass on the workstation, then branch protection.
- Custodian shares: real distribution and a restore test.
- Rotate the MinIO credentials that were hardcoded in the earlier repository before anything public.
- Update the T01 report and the summary report from the new results, not from the old ones.
