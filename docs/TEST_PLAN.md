# Test plan

The research question is whether nested secret sharing with erasure coding keeps an organization's data safe, keeps it sovereign, and does so at the lowest possible cost. Every test below exists to produce one quotable result for one of those three goals, or to show the system still works under failure.

Two kinds of test are kept apart on purpose.
- `tests/` are pass or fail checks. They are quick, need no real cloud, and run in CI after the owner has run them once on the workstation.
- `experiments/` are measured runs. They write result files to `results/` and the thesis quotes those files. A figure that is not in `results/` is not used.

Tests and experiments run on the workstation only. Nothing here uses invented numbers.

## Layout
```
tests/
  unit/          core round trips, tamper, swap, padding, thresholds
  sovereignty/   T17, what clouds can and cannot do, on in-memory clouds
  hsm/           SoftHSM2 and PKCS#11 checks, skipped unless the environment is set
  guards/        frozen core and locked skills
experiments/
  safety/        data safety
  sovereignty/   sovereignty on the real clouds
  cost/          storage and money
  resilience/    failure, recovery and performance under load
results/         one folder per experiment id, one JSON file per run, plus a run log
```

## Pass or fail checks (this repository)
| Id | Check | Goal | Folder |
|---|---|---|---|
| U1 | Round trip for every padding size, any 3 shards missing | Safety | tests/unit |
| U2 | Tampered shard, swapped shards and cross-file use are rejected | Safety | tests/unit |
| U3 | Shamir 2-of-3 and custodian 3-of-5 | Sovereignty | tests/unit |
| T17 | One cloud cannot decrypt. Two or three clouds without K' cannot decrypt. Wrong owner key fails. Destroyed K makes files unreadable. One cloud down reads, two down fails. No plain hash is stored. | Sovereignty | tests/sovereignty |
| H1 | The token gives the same K' as software HMAC and K cannot be read out | Safety | tests/hsm |
| G1 | The core and the locked skills are unchanged | Integrity of the work | tests/guards |

## Measured experiments (to bring across from the earlier repository)
The earlier repository holds these for the previous key schedule. Each one is repeated against this design before the thesis quotes it. The goal column is taken from the test names and must be confirmed against each script when it is ported.

| Id | Experiment | Goal | Target folder |
|---|---|---|---|
| T03 tamper, T15 | Tamper detection rate | Safety | experiments/safety |
| T05 entropy | Randomness of stored shards | Safety | experiments/safety |
| T04 | Erasure coding behaviour | Safety | experiments/safety |
| T14 | Round trip on real files | Safety | experiments/safety |
| T01 | Where keys and shares sit on the clouds | Sovereignty | experiments/sovereignty |
| T02 | Threshold behaviour | Sovereignty | experiments/sovereignty |
| T05 adversary | What colluding clouds can learn | Sovereignty | experiments/sovereignty |
| T09 | Provider replacement | Sovereignty | experiments/sovereignty |
| T10 | Storage efficiency | Cost | experiments/cost |
| T11 | Comparison with baselines | Cost | experiments/cost |
| New | Money per month from measured bytes times a price the owner enters | Cost | experiments/cost |
| T06 | Recovery | Resilience | experiments/resilience |
| T07 | Cascading failure | Resilience | experiments/resilience |
| T03 overhead, T12, T16 | Pipeline overhead, parallelism, concurrency | Resilience | experiments/resilience |
| T13 | TCP retransmission timeout | Resilience | experiments/resilience |

T08 re-keying has no counterpart here. This design has no key rotation, and K' and crypto-shredding take its place. Its results are not carried across.

## Rules for every experiment
- One command runs it, and it writes one JSON file per run under `results/<id>/`.
- The file records the date, the commit, the parameters, the raw numbers and the environment, so the figure can be traced.
- No price, rate or size is hardcoded. They come from `config/` or the command line.
- A run that fails is kept in the log, not deleted.
