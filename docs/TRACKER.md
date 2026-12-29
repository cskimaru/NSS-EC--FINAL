# Tracker

The living record of what is done, what is next and what changed. It is updated in the same commit as every change, and a copy is kept in the claude.ai Project at `nss-ec-final/TRACKER.md`.

Last update: 2026-12-25 (large run done, grid plan added), branch `standards-and-skills`.

## Rule for every experiment
An experiment counts only if real bytes reached all three clouds. After each upload the harness lists every bucket and checks that each cloud holds 3 shards of the exact expected size and 1 share. If not, the run is saved with status `INVALID` and its numbers are never quoted. Every result file carries the per-cloud object names and bytes as evidence. Test objects are deleted at the end of the run and anything left behind is written into the file.

## Experiments
Ids are ordered by goal: S safety, V sovereignty, C cost, R resilience. The Old test column maps to the earlier repository.

Status values. `ported` means written and checked against in-memory clouds only. `run` means the owner ran it on the workstation and the file is in `results/`.

| Id | Old test | Goal | Folder | Status | Notes |
|---|---|---|---|---|---|
| S01_roundtrip | T14 | Safety | experiments/safety | reworked to the thesis design, not yet run | 5 sizes from 1 KiB to 128 MiB, 50 runs each, mismatches with exact bound, goodput median and interval |
| S02_tamper_detection | T03 tamper, T15 | Safety | experiments/safety | reworked to the thesis design, not yet run | nonce, ciphertext and tag strata for each shard, shares, swaps and cross-file moves, time to detection |
| S03_ciphertext_entropy | T05 entropy | Safety | experiments/safety | reworked to the thesis design, not yet run | zeros, repeated text and random plaintext, entropy gap, chi-square, SP 800-22 tests 2.1 and 2.3 |
| S04_erasure_recovery | T04 | Safety | experiments/safety | reworked to the thesis design, not yet run | all 512 subsets, 130 expected to decode, decode time by missing data shards, 8 outage sets |
| V01_placement | T01 key placement | Sovereignty | experiments/sovereignty | reworked to the thesis design, not yet run | 2^10 to 2^27 bytes, f_max and Herfindahl index. The old test sent nothing to the clouds, this one is void if it does not |
| V02_collusion | T02, T05 adversary | Sovereignty | experiments/sovereignty | reworked to the thesis design, not yet run | 10,000 key guesses per coalition size, Hamming distance against Binomial(256, 1/2), shard opens, bound q/2^256 |
| V03_end_to_end | new | Sovereignty | experiments/sovereignty | reworked to the thesis design, not yet run | window and hash scan, metadata names, bytes by data location and company country, one and two clouds excluded |
| C01_storage_overhead | T10 | Cost | experiments/cost | reworked to the thesis design, not yet run | measured against the model 9(ceil(S/6)+28) plus shares, 2^10 to 2^27 |
| C02_scheme_comparison | T11 | Cost | experiments/cost | reworked to the thesis design, not yet run | five schemes in random order, outages survived, clouds needed to collude, median times with interval |
| C03_monthly_cost | new | Cost | experiments/cost | reworked, needs prices, not yet run | cost of one file from supplied prices, break-even size, ±50% sensitivity. Needs `config/prices.json` |
| R01_one_cloud_down | T06 | Resilience | experiments/resilience | reworked to the thesis design, not yet run | paired reads in random order, ratio of medians with bootstrap interval |
| R02_two_clouds_down | T07 | Resilience | experiments/resilience | reworked to the thesis design, not yet run | plaintext bytes returned and time until the error |
| R03_stage_timing | T03 overhead, T01 parallel encode | Resilience | experiments/resilience | reworked to the thesis design, not yet run | per-stage times from the orchestrator trace, five sizes |
| R04_parallel_transfer | T12 | Resilience | experiments/resilience | reworked to the thesis design, not yet run | paired randomised blocks, speedup with bootstrap interval |
| R05_concurrent_clients | T16 | Resilience | experiments/resilience | reworked to the thesis design, not yet run | 1 to 32 clients, 3 sessions, at least 300 requests per level |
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
| 2026-12-23 | `experiments/stats.py` with order-statistic intervals, bootstrap, Clopper-Pearson, chi-square, entropy and SP 800-22 tests 2.1 and 2.3 | every figure carries an interval or a bound |
| 2026-12-23 | `PLANS` with `pilot` and `thesis` in every experiment, `--plan`, `python -m experiments plan --write` | the thesis run is fixed in `docs/PREREGISTRATION.md` before it starts |
| 2026-12-23 | `experiments/models.py` and `python -m experiments model` | availability, cost, break-even, key-custody loss and concentration from stated inputs |
| 2026-12-23 | `Orchestrator.trace` (timing only) | per-stage times for R03 |
| 2026-12-23 | Service listen queue 5 to 512 in `services/bus.py`, `tests/unit/test_bus_concurrency.py` | the first pilot on the clouds showed 1 second stalls in parallel uploads (R04, S01, R03) and a connection reset in R05. Reproduced locally with 64 parallel callers: worst call 1.1 s and resets before, 0.12 s after |
| 2026-12-23 | `docs/EXPERIMENT_DESIGN.md` | the design in one place, with what the runs cannot show |

## Decisions
- Cloud outages in S04, R01, R02 and V03 are modelled by reading with a cloud excluded. The clouds themselves are not switched off.
- Sizes and repetitions come from the plan, `pilot` by default and `thesis` for the reported run. The plan, its SHA-256 and the seed are recorded in each file.
- Money is computed only from measured bytes and request counts times the owner's prices.

## Next actions for the owner
0. First test: pull the branch, start the services, `python -m experiments check`, then `python -m experiments run V01_placement --plan pilot`. Thesis run: `python -m experiments plan --write`, commit and tag it, then `nohup systemd-inhibit --what=idle:sleep scripts/run_overnight.sh > /dev/null 2>&1 &` and read `results/SUMMARY.md`.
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

## Log 2026-12-24
- The first start of the thesis run (2026-12-23 19:23) was killed when the VS Code window was reloaded, after V01, V02 and V03. S01 to R05 and C03 were run again from `logs/resume.sh` (2026-12-24 18:01 to about 19:00), commit ed0ef13. Leftover objects of the killed S01 upload remain in the buckets (AWS-Japan 3, GCP-APAC 1, Azure-US 1 extra objects) and are to be removed by prefix `exp-` after the large run.
- Findings to handle in the thesis. S02 shares: 46 of 306 changes not noticed, the read still returned the original data, 0 plaintext bytes released, to be split by changed field. C02 baselines uploaded one object after another, NSS-EC in parallel, fixed in the code and C02 is to be rerun. R02 time to error (0.7 ms) is the client refusing at once and is not reported. S04 decode times are pooled over three sizes and are reported per size. R05 at 16 clients is slower than at 8 and 32 and the cause is unknown, the 1 second stall seen in the pilot is the suspect.
- Added the `large` plan (256 MiB, 512 MiB, 1 GiB) for S01, S04, V01, C01, C02, C03, R01, R03, R04, `scripts/probe_large.sh`, `scripts/run_large.sh`, `docs/PREREGISTRATION_LARGE.md` and plan-aware summaries (`results/SUMMARY.md` for the thesis plan, `results/SUMMARY_large.md`).
- Measured results are now tracked in git, `.gitignore` ignores only `results/_smoke/`.

## Log 2026-12-25
- The large run (tag `prereg-large-v1`, commit 57057dc) ran 2026-12-24 20:41 to 2026-12-25 01:35. Seven experiments recorded a result (S01, S04, C01, C03, R01, R03, R04). V01 stopped at the start with `IncompleteBody` on a connector upload (run 6). C02 stopped after 40 minutes with `SlowDownWrite` from the storage server after 2 retries (run 5), its plain one-copy upload at 256 MiB already shows a slow tail (median 4.2 s, slowest 13.8 s). Neither wrote a result, and the final bucket check shows no objects left by them.
- A rerun of V01 (run 7) failed with `Connection refused` because the services were not running. It never reached the clouds. The results were copied to `~/results-backup-1225` on the workstation.
- Sizes. The large plan uses 256, 512 and 1024 MiB. That was the author's choice and not the grid of the earlier research (100 to 1000 MB in steps of 100, 1 MB = 1024 * 1024 bytes). The `grid` plan was added for S01, S04, V01, C01, C02, C03, R01, R03, R04 with 100 to 1000 MiB, `scripts/run_grid.sh` and `docs/PREREGISTRATION_GRID.md`. V01, C01 and C03 now accept `sizes_mb` as well as `exponents`.
- Findings of the large run to handle in the thesis. R01 reads are 10 to 12% slower with AWS-Japan or GCP-APAC down and unchanged with Azure-US down, likely because Azure holds only parity shards and nothing has to be decoded, not yet tested. Upload at 1 GiB is wide in R03 (median 17.0 s, IQR 7.1 s) and R04 (parallel IQR 8.3 s), while S01 was steady (IQR 0.4 MiB/s), and C02 met the write limit of the storage server. The cause is unknown, a slowdown of the NAS under sustained writes is one candidate. S01 adds 60 round trips without a mismatch, 0 in 310 with the thesis run. The upload time of S01 equals prepare plus upload of R03 at 1 GiB (37.3 s).

## Next
- Rerun V01 and C02 of the large plan with the services running (the failed runs stay on file). Rerun C02 of the thesis plan (the baselines upload in parallel now). Run the `grid` plan after tagging `prereg-grid-v1`.
- Remove the leftover `exp-` objects of the killed S01 upload after the runs, never the 4 `test-001` objects.

## Log 2026-12-25 (V01 rerun)

V01 of the large plan failed a second time (run 8, IncompleteBody at connector/put) with the services running, so the first failure was not a missing service. The S3 socket timeout was fixed at 120 s. A write that stalls longer than that on the NAS would end as an incomplete body. This is a candidate cause and is not confirmed. The connector now reads `NSS_S3_READ_TIMEOUT` (default 120). Runs started with the variable set record a deviation from the earlier setting. A timeout never changes the timing of a write that succeeds.

## Log 2026-12-28 (C02 of the large plan)

C02 failed three times (runs 5, 6, 7). Run 7 ran with the new code and `NSS_S3_READ_TIMEOUT=600` and still stopped, with `SlowDownWrite` ("reduce your request rate"), a reply sent by the storage server. The longer client timeout was therefore not the cause of that failure. C02 writes the most data of any experiment, about 150 GiB over the three large sizes. `NSS_S3_MAX_ATTEMPTS` (default 2) now sets the number of tries per S3 call. A retry gives the server time to recover. Runs that set it record a deviation from the pre-registration, applied to every scheme alike.

## Log 2026-12-28 (C02 run 8)

C02 of the large plan failed a fourth time (run 8, `SlowDownWrite`, "reached max retries: 2") although the services had `NSS_S3_MAX_ATTEMPTS=8`. The cause is in the test code. The four baselines of C02 write through the harness client (`S3View`), which did not read the two settings. It also set `read_timeout` 120 and the library default retries. `S3View` now uses the same timeout and tries as the connector. The settings must be exported in the shell that runs `python -m experiments`, as well as in the services. The failed runs 5 to 8 of C02 stay in `results/` as failed attempts.

## Log 2026-12-29 (grid run and the MinIO errors)

The grid run recorded 2 of 9 experiments (S04, C03). The other seven stopped with `IncompleteBody` at `connector/put`. V01 run 10 stopped on its twelfth file, a 400 MiB one, after 180 s, so the failure is not tied to a size. A rerun of V01 then failed on a list request with a MinIO `InternalError` ("listPathRaw: 0 drives provided"). The three MinIO health endpoints returned 200 a few minutes later. The errors are therefore intermittent and come from the MinIO servers, not from the test code. `tools/diagnose_writes.py` writes large objects straight to each cloud and lists every failure with its time, to find which instance fails. Experiments are not rerun until the cause is known.
