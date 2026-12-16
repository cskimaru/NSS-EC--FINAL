# Handoff

Read this first in a new session. It carries the research history that is not in the code.

## Research topic (unchanged)
Nested secret sharing for safe cloud computing, called NSS-EC. A proof of concept for a 2026 thesis at Kyoto Institute of Technology. A file is erasure coded with Reed-Solomon (9,6), each shard is encrypted with AES-256-GCM, and a per-file master key M is split with Shamir 2-of-3 over three cloud providers (AWS, GCP, Azure). The clouds are simulated by three MinIO instances on a TrueNAS box called Silo S3.

The research must show three things clearly, and the thesis is written from them.
1. Data safety for the organization.
2. Sovereignty, meaning the cloud providers cannot read the data even together.
3. Lowest possible cost.

## Design of this repository
- M is 32 random bytes per file and is shared with Shamir 2-of-3 across the clouds.
- K is the owner key. It lives in an HSM, simulated by SoftHSM2 through PKCS#11, and never leaves it. A real HSM replaces the simulator by changing the library path.
- K' = HMAC-SHA256(K, "nss-ec-final/v1/owner-tag|" + file_id). The core only receives K' through an `OwnerTagProvider`.
- R = HKDF(M, salt = K'). Shard key kᵢ = HKDF(R, shard i). Integrity key = HKDF(R, integrity).
- Each shard uses AES-256-GCM with the file id and shard index as associated data. File integrity is a keyed HMAC, so no plain hash is stored at the clouds.
- Keys are never stored and there is no rotation. K' takes the place of rotation.
- Cloud i holds shards 3i to 3i+2 and share i.

Properties
- One cloud cannot decrypt.
- Two or three clouds rebuild M but lack K', so they cannot decrypt.
- One cloud down still reads. Two down fails.
- Destroying K destroys every file (crypto-shredding).
- K is backed up on a standby HSM token and as 3-of-5 Shamir shares held by custodians, created at a key ceremony.

Why this design. The original nested design stored random keys in bundles with rotation. It resists two colluding clouds, because they only decrypt 3 of the 6 shards needed, but it tolerates no cloud failure. The first code version derived keys with HKDF. It tolerates one failure but two colluding clouds could decrypt everything. The K' step keeps the failure tolerance and restores resistance to collusion.

## Repository layout
- `core/` is frozen. It is a release candidate until the owner has run the tests on the workstation and created the tag `core-v1.0.0`.
- `owner/` providers and the key ceremony. `services/` eight services over a small bus. `tests/` pass or fail checks. `docs/TEST_PLAN.md` lists every test and experiment.
- `tools/freeze_core.py` and `tools/verify_skills.py` guard the core and the locked skills.
- `docs/ARCHITECTURE.md`, `docs/TEST_PLAN.md`, `docs/CODING_STANDARD.md`, `docs/WORKSTATION_SETUP.md`.

## State
- Foundation is on `main`. Standard, skill lock, extra skills and docs are on the branch `standards-and-skills`.
- Nothing in this repository has been run. Only syntax, ruff and mypy were checked. Run the tests on the workstation first.
- The SoftHSM and PKCS#11 code was written from knowledge of the library and is unverified.
- T17 uses in-memory clouds. There is no end-to-end test on the real MinIO instances yet.

## Earlier repository
The old repository `nss-ec` holds the benchmarks T01 to T16, the thesis sources and the results. They target the previous key schedule. Port or repeat them against this design before the thesis uses them. Results still to be run and added to the reports include T11, T05 adversary, T03 tamper, T01 real run, T15, T16 and the T13 rerun.

## Open work
1. Run the unit, SoftHSM and sovereignty tests on the workstation.
2. Port T10 as a cost test, computed from measured stored bytes times a price the owner supplies.
3. Add an end-to-end test against the three MinIO instances.
4. Tag `core-v1.0.0` after the tests pass, then turn on branch protection.

## Rules
- Never invent data or numbers. Every figure comes from a run.
- Tests and benchmarks run on the workstation, never in a cloud container.
- No secrets in git. Do not push to `main` without the owner's permission. Use a branch and a pull request.
- Word reports use Times New Roman 12 pt. The owner writes reports to the supervisor in the first person, with few colons and semicolons.
- Commits carry the owner's identity only, with no tool author or trailers.

## Current status
The live status of every experiment, the improvements made and the next actions are in `docs/TRACKER.md`. Read it after this file.
