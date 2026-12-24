# Pre-registration of the large runs

Written by `python -m experiments plan --write --plan large` from each experiment's `large` plan.
The commit that contains this file is tagged before the large runs start. Outliers are
kept. Only a run not recorded as a result may be repeated, and the repeat is logged.

## S01_roundtrip, Round trip on the real clouds

S01 (was T14) Round trip. Does every file come back bit-identical, and at what rate.

```json
{
  "sizes_mb": [
    256,
    512,
    1024
  ],
  "reps": 20,
  "warmup": 2
}
```
sha256 of the plan: `d77611ab820ebe8604613ef26c968696b98a293284d2082c9f00a8568ed4ebb7`

## S04_erasure_recovery, RS(9,6) recovery census over every shard subset

S04 (was T04) Erasure recovery census.

```json
{
  "sizes_mb": [
    256,
    512,
    1024
  ],
  "files": 2
}
```
sha256 of the plan: `fe5154cee5f871570494d8dfc5637ec040741caad71f2fad8b47be8492baf35f`

## V01_placement, Objects and bytes held by each cloud

V01 (was T01) Placement. What each cloud really holds, over a fine grid of file sizes.

```json
{
  "exponents": [
    28,
    29,
    30
  ],
  "files_per_size": 3
}
```
sha256 of the plan: `e040b91315ecf59c3f03ccf8a3c66142f932253f005192ab5ce588b6bf6c66e8`

## C01_storage_overhead, Measured storage overhead against the model

C01 (was T10) Storage. Bytes stored at the clouds against the size of the file.

```json
{
  "exponents": [
    28,
    29,
    30
  ],
  "files_per_size": 3
}
```
sha256 of the plan: `e040b91315ecf59c3f03ccf8a3c66142f932253f005192ab5ce588b6bf6c66e8`

## C02_scheme_comparison, NSS-EC against simpler storage schemes

C02 (was T11) Baselines. The same file stored five ways on the same clouds.

```json
{
  "sizes_mb": [
    256,
    512,
    1024
  ],
  "reps": 10,
  "warmup": 1
}
```
sha256 of the plan: `a9762ff503f1f5ad139af62b2e7a142c67ad8bd4188e71c3ce3095c23f0e1b82`

## C03_monthly_cost, Cost of one file from measured bytes and supplied prices

C03 (was T18) Cost. Measured bytes and request counts times prices the owner supplies.

```json
{
  "exponents": [
    28,
    30
  ],
  "prices": "config/prices.json",
  "months": 12,
  "reads_per_month": 1
}
```
sha256 of the plan: `39574ca0324d0b827b4ef7cc1aba88454e4bd328b682de8256d6fdf6a60a7133`

## R01_one_cloud_down, Read with one cloud unavailable

R01 (was T06) Read with one cloud unavailable.

```json
{
  "sizes_mb": [
    256,
    512,
    1024
  ],
  "reps": 10,
  "warmup": 1
}
```
sha256 of the plan: `a9762ff503f1f5ad139af62b2e7a142c67ad8bd4188e71c3ce3095c23f0e1b82`

## R03_stage_timing, Time per stage of the pipeline

R03 (was T03) Time per stage of the pipeline.

```json
{
  "sizes_mb": [
    256,
    512,
    1024
  ],
  "reps": 20,
  "warmup": 2
}
```
sha256 of the plan: `d77611ab820ebe8604613ef26c968696b98a293284d2082c9f00a8568ed4ebb7`

## R04_parallel_transfer, Parallel and sequential transfer to the clouds

R04 (was T12) Parallel against sequential upload of the 12 objects.

```json
{
  "sizes_mb": [
    256,
    512,
    1024
  ],
  "reps": 20,
  "warmup": 2
}
```
sha256 of the plan: `d77611ab820ebe8604613ef26c968696b98a293284d2082c9f00a8568ed4ebb7`
