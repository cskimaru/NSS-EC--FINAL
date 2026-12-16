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

## Measured experiments
They are written and live in `experiments/`. The table of every one, with its status, is in `docs/TRACKER.md`. Each uploads to the three real clouds, lists the buckets and is void if the expected objects are not there.

| Folder | Goal | Experiments |
|---|---|---|
| experiments/safety | Safety | T14 round trip, T15 tamper, T05 entropy, T04 erasure |
| experiments/sovereignty | Sovereignty | T01 placement, T02 threshold and collusion, T17 sovereignty |
| experiments/cost | Cost | T10 storage, T11 baselines, T18 monthly cost |
| experiments/resilience | Resilience | T06 recovery, T07 cascading, T03 overhead, T12 parallel, T16 concurrent |

Not ported yet: T09 provider replacement (needs a fourth bucket) and T13 TCP retransmission timeout (needs `tc netem`). T08 re-keying is dropped because this design has no key rotation.

## Rules for every experiment
- One command runs it, and it writes one JSON file per run under `results/<id>/`.
- The file records the date, the commit, the parameters, the raw numbers and the environment, so the figure can be traced.
- No price, rate or size is hardcoded. They come from `config/` or the command line.
- A run that fails is kept in the log, not deleted.
- Data must reach all three clouds. A run that does not is saved as INVALID.
