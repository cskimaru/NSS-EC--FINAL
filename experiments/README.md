# Experiments

Measured runs. Each one writes one JSON file to `results/<id>/run_NN.json` and appends a line to `results/RUN_LOG.jsonl`.

```
python -m experiments list
python -m experiments check
python -m experiments run V01_placement
python -m experiments run S01_roundtrip --sizes-mb 1,10,100 --reps 5
python -m experiments run all
```

The services must be running (`scripts/run_services.sh`) and `config/endpoints.json` must exist.

| Folder | Goal | Experiments |
|---|---|---|
| safety | data safety | S01 to S04 |
| sovereignty | sovereignty | V01 to V03 |
| cost | lowest cost | C01 to C03 |
| resilience | failure and load | R01 to R05 |

Every run lists the three buckets after uploading. Output is numbers only: bytes confirmed stored at each cloud and counts out of totals. There are no pass or fail labels. If a cloud does not hold 3 shards of the exact expected size and 1 share, the run is saved as `INVALID` and its numbers are void. Each file holds the date, the commit, the parameters, the rows, the per-cloud evidence and the environment.

`--memory` runs against in-memory clouds. It only checks the harness, writes to `results/_smoke/`, and its numbers are never used.

Status of every experiment is in `docs/TRACKER.md`.

Ids are ordered by goal. S safety, V sovereignty, C cost, R resilience. The old test number is in each file's first line and in `docs/TRACKER.md`.
