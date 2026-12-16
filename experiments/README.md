# Experiments

Measured runs. Each one writes one JSON file to `results/<id>/run_NN.json` and appends a line to `results/RUN_LOG.jsonl`.

```
python -m experiments list
python -m experiments check
python -m experiments run T01_placement
python -m experiments run T14_roundtrip --sizes-mb 1,10,100 --reps 5
python -m experiments run all
```

The services must be running (`scripts/run_services.sh`) and `config/endpoints.json` must exist.

| Folder | Goal | Experiments |
|---|---|---|
| safety | data safety | T14, T15, T05, T04 |
| sovereignty | sovereignty | T01, T02, T17 |
| cost | lowest cost | T10, T11, T18 |
| resilience | failure and load | T06, T07, T03, T12, T16 |

Every run lists the three buckets after uploading. If a cloud does not hold 3 shards of the exact expected size and 1 share, the run is saved as `INVALID` and its numbers are void. Each file holds the date, the commit, the parameters, the rows, the per-cloud evidence and the environment.

`--memory` runs against in-memory clouds. It only checks the harness, writes to `results/_smoke/`, and its numbers are never used.

Status of every experiment is in `docs/TRACKER.md`.
