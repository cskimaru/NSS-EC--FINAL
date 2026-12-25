# Pre-registration of the grid runs

Written by `python -m experiments plan --write --plan grid` from each experiment's `grid` plan.
The commit that contains this file is tagged before the grid runs start. Outliers are
kept. Only a run not recorded as a result may be repeated, and the repeat is logged.

## S01_roundtrip, Round trip on the real clouds

S01 (was T14) Round trip. Does every file come back bit-identical, and at what rate.

```json
{
  "sizes_mb": [
    100,
    200,
    300,
    400,
    500,
    600,
    700,
    800,
    900,
    1000
  ],
  "reps": 20,
  "warmup": 2
}
```
sha256 of the plan: `96ae13f6ef2a14c6510592fa70132b8e444c3c661126b7cf6fd9f79784e9ef9b`

## S04_erasure_recovery, RS(9,6) recovery census over every shard subset

S04 (was T04) Erasure recovery census.

```json
{
  "sizes_mb": [
    100,
    200,
    300,
    400,
    500,
    600,
    700,
    800,
    900,
    1000
  ],
  "files": 1
}
```
sha256 of the plan: `80ae343cb6532d87c19e438861e8cba70a09da4a506259f4c92398152cebe98a`

## V01_placement, Objects and bytes held by each cloud

V01 (was T01) Placement. What each cloud really holds, over a fine grid of file sizes.

```json
{
  "sizes_mb": [
    100,
    200,
    300,
    400,
    500,
    600,
    700,
    800,
    900,
    1000
  ],
  "files_per_size": 3
}
```
sha256 of the plan: `1f178fc0b01d4e3d30bd99baf8b42297f05f962c534b1f9354df7c34628973cb`

## C01_storage_overhead, Measured storage overhead against the model

C01 (was T10) Storage. Bytes stored at the clouds against the size of the file.

```json
{
  "sizes_mb": [
    100,
    200,
    300,
    400,
    500,
    600,
    700,
    800,
    900,
    1000
  ],
  "files_per_size": 3
}
```
sha256 of the plan: `1f178fc0b01d4e3d30bd99baf8b42297f05f962c534b1f9354df7c34628973cb`

## C02_scheme_comparison, NSS-EC against simpler storage schemes

C02 (was T11) Baselines. The same file stored five ways on the same clouds.

```json
{
  "sizes_mb": [
    100,
    200,
    300,
    400,
    500,
    600,
    700,
    800,
    900,
    1000
  ],
  "reps": 10,
  "warmup": 1
}
```
sha256 of the plan: `112b7f605c1e7087a1e01a122044ef59da32139cd4abc314e2c6589636ef9e7c`

## C03_monthly_cost, Cost of one file from measured bytes and supplied prices

C03 (was T18) Cost. Measured bytes and request counts times prices the owner supplies.

```json
{
  "sizes_mb": [
    100,
    200,
    300,
    400,
    500,
    600,
    700,
    800,
    900,
    1000
  ],
  "prices": "config/prices.json",
  "months": 12,
  "reads_per_month": 1
}
```
sha256 of the plan: `75f2f52482f96cb057ac4bafd07a7b192bc5d706c0472a1fc63c8eda5a19cefc`

## R01_one_cloud_down, Read with one cloud unavailable

R01 (was T06) Read with one cloud unavailable.

```json
{
  "sizes_mb": [
    100,
    200,
    300,
    400,
    500,
    600,
    700,
    800,
    900,
    1000
  ],
  "reps": 10,
  "warmup": 1
}
```
sha256 of the plan: `112b7f605c1e7087a1e01a122044ef59da32139cd4abc314e2c6589636ef9e7c`

## R03_stage_timing, Time per stage of the pipeline

R03 (was T03) Time per stage of the pipeline.

```json
{
  "sizes_mb": [
    100,
    200,
    300,
    400,
    500,
    600,
    700,
    800,
    900,
    1000
  ],
  "reps": 20,
  "warmup": 2
}
```
sha256 of the plan: `96ae13f6ef2a14c6510592fa70132b8e444c3c661126b7cf6fd9f79784e9ef9b`

## R04_parallel_transfer, Parallel and sequential transfer to the clouds

R04 (was T12) Parallel against sequential upload of the 12 objects.

```json
{
  "sizes_mb": [
    100,
    200,
    300,
    400,
    500,
    600,
    700,
    800,
    900,
    1000
  ],
  "reps": 20,
  "warmup": 2
}
```
sha256 of the plan: `96ae13f6ef2a14c6510592fa70132b8e444c3c661126b7cf6fd9f79784e9ef9b`
