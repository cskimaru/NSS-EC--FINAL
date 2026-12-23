# Pre-registration of the thesis runs

Written by `python -m experiments plan --write` from each experiment's `thesis` plan.
The commit that contains this file is tagged before the thesis runs start. Outliers are
kept. Only a run not recorded as a result may be repeated, and the repeat is logged.

## S01_roundtrip, Round trip on the real clouds

S01 (was T14) Round trip. Does every file come back bit-identical, and at what rate.

```json
{
  "sizes_mb": [
    0.0009765625,
    0.0625,
    1,
    16,
    128
  ],
  "reps": 50,
  "warmup": 5
}
```
sha256 of the plan: `d3e47208eec8a52ca0e45f884cd8ec7634a45cf0b09bcd8864f6fafc7fa3fd96`

## S02_tamper_detection, One-bit tamper detection at the clouds

S02 (was T15) Tamper detection. One bit of a stored object is changed, then the file is read.

```json
{
  "sizes_mb": [
    1
  ],
  "files": 6,
  "trials_per_object": 102,
  "substitutions": 30
}
```
sha256 of the plan: `91cd4df61a8bb076c44b65b4d6dec8b7da993bac19f361597da9a28a116aeeb8`

## S03_ciphertext_entropy, Entropy and randomness tests of the stored shards

S03 (was T05) Statistical look of the stored shards.

```json
{
  "size_mb": 1,
  "files_per_type": 112
}
```
sha256 of the plan: `0217f6dfc2d6d10095a01e57c09b68bdad41098cb89d361046b8f229ccb7a9f3`

## S04_erasure_recovery, RS(9,6) recovery census over every shard subset

S04 (was T04) Erasure recovery census.

```json
{
  "sizes_mb": [
    0.0625,
    1,
    16
  ],
  "files": 30
}
```
sha256 of the plan: `6875f9be5651da1c481b555a697a7d95cea1f99395676f6731ae4594f4288e74`

## V01_placement, Objects and bytes held by each cloud

V01 (was T01) Placement. What each cloud really holds, over a fine grid of file sizes.

```json
{
  "exponents": [
    10,
    11,
    12,
    13,
    14,
    15,
    16,
    17,
    18,
    19,
    20,
    21,
    22,
    23,
    24,
    25,
    26,
    27
  ],
  "files_per_size": 10
}
```
sha256 of the plan: `6885164d3a09f7b6398fd0378316e3fb867a8e6c7bed6613e6bfa32bc38f60cd`

## V02_collusion, Collusion of clouds without the owner key

V02 (was T02) Collusion of clouds. What the bytes they hold are worth without the owner key.

```json
{
  "attempts_per_coalition_size": 10000,
  "files": 5,
  "file_bytes": 65536
}
```
sha256 of the plan: `31e7a92b35f2f251a69765ef2b0ec5dca7f7e3fe161ad3b26ce04847d295480e`

## V03_end_to_end, Sovereignty properties on the real clouds

V03 (was T17) Sovereignty on the real clouds, end to end.

```json
{
  "low_entropy_files": 30,
  "random_files": 30,
  "file_bytes": 1048576
}
```
sha256 of the plan: `f6c0d02c72ff1a8eb80ce34bfa89b0f87b8cfa2653afb7f47032d7c608dd25e7`

## C01_storage_overhead, Measured storage overhead against the model

C01 (was T10) Storage. Bytes stored at the clouds against the size of the file.

```json
{
  "exponents": [
    10,
    11,
    12,
    13,
    14,
    15,
    16,
    17,
    18,
    19,
    20,
    21,
    22,
    23,
    24,
    25,
    26,
    27
  ],
  "files_per_size": 10
}
```
sha256 of the plan: `6885164d3a09f7b6398fd0378316e3fb867a8e6c7bed6613e6bfa32bc38f60cd`

## C02_scheme_comparison, NSS-EC against simpler storage schemes

C02 (was T11) Baselines. The same file stored five ways on the same clouds.

```json
{
  "sizes_mb": [
    0.0625,
    1,
    16
  ],
  "reps": 50,
  "warmup": 5
}
```
sha256 of the plan: `6dd625fe4481e0640ff4d45a726277e4c24a659deb2a6b114c3598659bd6fd44`

## C03_monthly_cost, Cost of one file from measured bytes and supplied prices

C03 (was T18) Cost. Measured bytes and request counts times prices the owner supplies.

```json
{
  "exponents": [
    10,
    16,
    20,
    24,
    27
  ],
  "prices": "config/prices.json",
  "months": 12,
  "reads_per_month": 1
}
```
sha256 of the plan: `bd9076cf39e219a1b1222fd41dd7473f0e3186c9c107ff6c49c03d74cf35a19d`

## R01_one_cloud_down, Read with one cloud unavailable

R01 (was T06) Read with one cloud unavailable.

```json
{
  "sizes_mb": [
    0.0009765625,
    0.0625,
    1,
    16
  ],
  "reps": 50,
  "warmup": 5
}
```
sha256 of the plan: `2ed989bda21f9215af3f7741a2c43f5eacb0981120ebd6b6887ed1a6b61eb2e8`

## R02_two_clouds_down, Read with two clouds unavailable

R02 (was T08) Read with two clouds unavailable.

```json
{
  "sizes_mb": [
    0.0625,
    1,
    16
  ],
  "reps": 50
}
```
sha256 of the plan: `79ed3a7045899226623530434be71e7304cdb40a2e731daa6bef29691eb68b98`

## R03_stage_timing, Time per stage of the pipeline

R03 (was T03) Time per stage of the pipeline.

```json
{
  "sizes_mb": [
    0.0009765625,
    0.0625,
    1,
    16,
    128
  ],
  "reps": 50,
  "warmup": 5
}
```
sha256 of the plan: `d3e47208eec8a52ca0e45f884cd8ec7634a45cf0b09bcd8864f6fafc7fa3fd96`

## R04_parallel_transfer, Parallel and sequential transfer to the clouds

R04 (was T12) Parallel against sequential upload of the 12 objects.

```json
{
  "sizes_mb": [
    0.0625,
    1,
    16,
    128
  ],
  "reps": 50,
  "warmup": 5
}
```
sha256 of the plan: `720fb07f69dc5744df37fd75dd1a8b432dca1c9d16a98331f3eaaae601966bc8`

## R05_concurrent_clients, Aggregate throughput with several clients

R05 (was T16) Concurrent clients.

```json
{
  "size_mb": 1,
  "clients": [
    1,
    2,
    4,
    8,
    16,
    32
  ],
  "sessions": 3,
  "requests_per_session": 100
}
```
sha256 of the plan: `09c27695fb6ec742315882c1bf342dac20f700e29df5ec2d121c43fade10b644`
