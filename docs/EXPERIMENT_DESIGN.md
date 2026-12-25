# Experimental design

What is measured, how often and how it is summarised. The thesis plan of every experiment is frozen in `docs/PREREGISTRATION.md` (`python -m experiments plan --write`) before the thesis runs. The plans live in the `PLANS` dictionary of each experiment module, `pilot` for a first look and `thesis` for the reported run.

## Rules for every run
1. Real bytes reach all three clouds. After every upload the harness lists the three buckets and requires 3 shards of the exact expected size and 1 share at each. Otherwise the run is saved as INVALID and never quoted.
2. Five warm-up runs are discarded. At least 50 measured runs per cell for timing. A cell is one experiment, one size and one condition.
3. Sizes: 1 KiB, 64 KiB, 1 MiB, 16 MiB, 128 MiB. Deterministic quantities (stored bytes, object sizes) use every power of two from 2^10 to 2^27 with 10 files each.
4. Timing uses `perf_counter_ns`. The order of schemes, modes and paired reads is random, with the seed recorded in the result file. A and B conditions are measured in interleaved pairs.
5. Outliers are kept. The only exclusions are those written in the pre-registration.
6. Each result file records the commit, the plan and its SHA-256, the library versions, CPU model, governor, memory and clock resolution.

## Statistics
| Quantity | Summary | Reason |
|---|---|---|
| Time | median with a distribution-free 95% interval from order statistics (n=50 gives the 18th and 33rd, n=100 the 40th and 61st), IQR | no normality assumed |
| p95 and p99 | reported only when n is at least 59 and 299 | smaller samples cannot support them |
| Ratios and speedups | ratio of medians with a percentile bootstrap, 4999 resamples, paired where the design is paired | |
| Rates (MiB/s) | harmonic mean of the per-round rates | the correct mean for rates |
| Counts of events | Clopper-Pearson exact 95% interval, and when zero events the one-sided bound 1 - 0.05^(1/N), about 3/N | "none seen" is a bound, not a proof |
| Costs | Student-t interval, from the model, ±50% sensitivity on each price | |
| Hamming distance of keys | mean with interval and chi-square goodness of fit to Binomial(256, 1/2) (mean 128, SD 8) | independent keys |
| Ciphertext randomness | plug-in entropy against 8 - 255/(2N ln 2) for N bytes, chi-square on the byte histogram with 255 degrees of freedom, SP 800-22 frequency and runs tests at alpha 0.01 on 10^6 bits, proportion of passing sequences against the acceptance band | |

## Experiments
| Id | Question | Measured | Thesis plan |
|---|---|---|---|
| S01 | Does every file come back identical? | SHA-256 mismatches with exact bound, upload and download goodput | 5 sizes, 50 per size, 5 warm-up |
| S02 | Is a changed bit always noticed? | detected out of attacked by region (nonce, ciphertext, tag), by shard, by share, swap and cross-file substitutions, plaintext bytes released, time to detection | 102 trials per shard (918 in all) and per share (306 in all), 30 substitutions of each kind |
| S03 | Do stored shards look random? | entropy gap, chi-square, SP 800-22 tests 2.1 and 2.3 for zeros, repeated text and random plaintext | 112 files per type, 1008 sequences |
| S04 | Which shard subsets decode? | all 512 subsets, 130 expected to decode and 382 not, decode time by missing data shards, the 8 cloud outage sets | 30 files at 64 KiB, 1 MiB, 16 MiB |
| V01 | What does each cloud hold? | bytes per cloud, f_max, Herfindahl index, clouds able to rebuild alone | 2^10 to 2^27, 10 files per size |
| V02 | What do colluding clouds learn without K? | 10,000 key guesses per coalition size, Hamming distance, shard opens, bound q/2^256 | 1, 2 and 3 clouds |
| V03 | Is anything readable at a cloud? | 16-byte window and hash scan, metadata names, bytes by data location and by company country, reads with one and two clouds excluded | 30 low-entropy and 30 random files |
| C01 | What does storage cost in bytes? | stored bytes against the model 9(ceil(S/6)+28) plus shares | 2^10 to 2^27 |
| C02 | How does NSS-EC compare with simpler schemes? | stored bytes per file byte, objects, upload and download time, outages survived, clouds needed to collude | 5 schemes, 3 sizes, 50 rounds |
| C03 | What does it cost in money? | cost of one file from supplied prices, ratio to three copies, break-even size, ±50% sensitivity | needs `config/prices.json` |
| R01 | Is a read slower with one cloud out? | paired read time, ratio of medians | 4 sizes, 50 pairs per cell |
| R02 | Does a read with two clouds out fail safely? | plaintext bytes returned, time to error | 3 sizes, 50 reps |
| R03 | Where does the time go? | time per stage from the orchestrator trace | 5 sizes, 50 runs |
| R04 | Does parallel upload help? | paired speedup | 4 sizes, 50 pairs |
| R05 | How does it scale with clients? | latency and aggregate rate at 1, 2, 4, 8, 16, 32 clients | 3 sessions, 300 requests per level |

## Large files, the `large` plan
The thesis plan stops at 128 MiB. Cloud storage is used for large objects, so a second plan covers 256 MiB, 512 MiB and 1 GiB. It is a separate plan with its own pre-registration (`docs/PREREGISTRATION_LARGE.md`, `python -m experiments plan --write --plan large`) and its own summary (`results/SUMMARY_large.md`). These three sizes were chosen by the author for run time and because V01 and C01 use powers of two. They are not the grid of the earlier research, which is the `grid` plan below. The large run is kept as an additional measurement at 256 MiB, 512 MiB and 1 GiB.

| Id | Large plan | Why this many |
|---|---|---|
| S01 | 256, 512, 1024 MiB, 20 runs, 2 warm-up | a run at 1 GiB takes about a minute |
| S04 | 256, 512, 1024 MiB, 2 files, all 512 subsets | each decodable subset is a full 1 GiB decode |
| V01, C01 | 2^28, 2^29, 2^30 bytes, 3 files per size | stored bytes are deterministic, three files show it |
| C02 | 256, 512, 1024 MiB, 10 rounds, 1 warm-up | five schemes per round, three full copies at 1 GiB |
| C03 | 2^28 and 2^30 bytes | cost from the measured bytes |
| R01 | 256, 512, 1024 MiB, 10 pairs per cloud | |
| R03, R04 | 256, 512, 1024 MiB, 20 runs, 2 warm-up | |

With 20 runs the 95% interval of a median is the 6th and 15th ordered value, with 10 runs the 2nd and 9th. P95 and p99 are not reported. Only the number of runs changes, the statistics are the ones above. S02, S03, V02, V03, R02 and R05 do not depend on file size and are not repeated.
The estimate of 3 to 7 hours is from the 128 MiB medians scaled by size, it is not a measurement. `scripts/probe_large.sh` runs one 1 GiB round trip first and shows the memory it needs.

## The grid of the earlier research, the `grid` plan
The earlier research measured 100 to 1000 MB in steps of 100 (T01 with 10 sizes and 30 runs each, T10 with 7 of them and 10 runs each). In that code 1 MB is 1024 * 1024 bytes, so the `grid` plan uses 100, 200, ... 1000 MiB (`GRID_MB` in `experiments/harness.py`). It has its own pre-registration (`docs/PREREGISTRATION_GRID.md`, `python -m experiments plan --write --plan grid`), its own summary (`results/SUMMARY_grid.md`) and its own script (`scripts/run_grid.sh`). The plans of the other experiments are not changed.

| Id | Grid plan |
|---|---|
| S01, R03, R04 | 10 sizes, 20 runs, 2 warm-up |
| R01, C02 | 10 sizes, 10 runs (10 pairs per cloud in R01), 1 warm-up |
| S04 | 10 sizes, 1 file per size, all 512 subsets |
| V01, C01 | 10 sizes, 3 files per size |
| C03 | 10 sizes, one file per size |

The number of runs is inside the range of the earlier tests (10 to 30). The data written per run is about 3 times that of the large plan, so the estimate is 15 to 18 hours. It is scaled from the durations of the large run (4 hours 53 minutes up to the start of C03) and is not a measurement.

## Baselines upload in parallel (C02)
NSS-EC sends its 12 objects to the clouds in parallel. The first thesis run of C02 wrote the objects of the baselines one after another, which made NSS-EC look faster than RS(9,6) without encryption (530 ms against 783 ms at 16 MiB). That cannot be real, NSS-EC does strictly more work. The baselines now use the same parallel transfer, and C02 is run again. The first C02 run stays on file and is marked superseded.

## Closed-form models
`python -m experiments model` prints read and write availability for given cloud availabilities (no built-in numbers). `experiments/models.py` also holds the cost model, break-even size, key-custody loss for 3 of 5 custodians, the guessing bound and the concentration measures f_max and HHI. They are arithmetic on stated inputs and are never presented as measurements.

## What these runs do not show
- WAN behaviour. The three clouds are MinIO instances on one local network.
- Independent provider failure. Outages are modelled by excluding a cloud on the client side.
- HSM non-extractability. SoftHSM2 is software.
- Cryptographic strength. Randomness tests only expose gross errors such as a repeated nonce. SP 800-90B does not apply to ciphertext, and only SP 800-22 tests 2.1 and 2.3 are run.
- Rollback of a whole stored version. The per-shard authenticated data does not prevent replay of an older complete version.
- Legal sovereignty. The bucket region is not a legal position. AWS, Google and Microsoft are all US companies, so corporate concentration is 1.0.
- S02 does not name which share was altered. That is internal to the core, which is frozen.
- Not ported yet: provider replacement (needs a fourth bucket) and the network delay sweep (needs `tc netem` with sudo).
