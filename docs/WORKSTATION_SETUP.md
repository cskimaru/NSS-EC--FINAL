# Workstation setup and test run

Linux is assumed (Ubuntu or Debian). On Windows use WSL2. Nothing here needs a paid service. The HSM is simulated by SoftHSM2 and the three clouds are the three MinIO instances on Silo S3.

## 1. System packages
```bash
sudo apt update
sudo apt install -y git python3 python3-venv python3-dev build-essential softhsm2
softhsm2-util --version
ls /usr/lib/softhsm/libsofthsm2.so /usr/lib/x86_64-linux-gnu/softhsm/libsofthsm2.so 2>/dev/null
```
Keep the path that exists. It goes into `config/owner.json` as `lib`.

## 2. Code and Python environment
```bash
git clone https://github.com/cskimaru/nss-ec--final && cd nss-ec--final
git checkout <branch with the work>      # see the note at the end
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt ruff mypy
python -m tools.freeze_core --verify
python -m tools.verify_skills --verify
```
`zfec` and `python-pkcs11` compile during install, which is why `python3-dev` and `build-essential` are needed.

## 3. Unit and sovereignty tests (no HSM, no network)
```bash
python -m unittest discover -s tests -t . -v
ruff check . && mypy
```
These cover the core round trips, tamper and swap detection, the T17 sovereignty cases on in-memory clouds, and the frozen core.

## 4. Create the HSM simulator
```bash
export SO_PIN='<choose>' USER_PIN='<choose>'
scripts/softhsm_init.sh
export SOFTHSM2_CONF="$PWD/.softhsm/softhsm2.conf"
```
This creates two tokens, `nss-primary` and `nss-standby`.

## 5. Test the HSM path
```bash
export NSS_PKCS11_LIB=<library path from step 1>
export NSS_TEST_TOKEN=nss-primary NSS_TEST_PIN="$USER_PIN"
python -m unittest tests.hsm.test_pkcs11_softhsm -v
```
It proves the token gives the same K' as software HMAC with the same key, and that the key cannot be read out of the token.

## 6. Key ceremony
```bash
cp config/owner.example.json config/owner.json     # set lib and the two PINs
python -m owner.ceremony create config/owner.json
```
K is loaded into both tokens and split 3-of-5 into `custodian_shares/`. Give each share to a different custodian on separate media, then remove the folder from the workstation. Both paths are git-ignored. Restore with `python -m owner.ceremony restore config/owner.json <three share files>`.

## 7. Connect the three clouds
```bash
cp config/endpoints.example.json config/endpoints.json   # three MinIO URLs, keys, buckets
```
Create the buckets `nss-aws`, `nss-gcp` and `nss-azure` on the three MinIO instances. Use a MinIO user limited to its own bucket, not the root account.

## 8. Run the services
```bash
scripts/run_services.sh
```
Eight processes start on localhost ports 7100 to 7107. Each one checks that the core is intact before it starts.

## 9. Evidence for the thesis
The research questions are data safety, sovereignty and low cost. Each needs a result that can be quoted.

| Claim | Test | Status |
|---|---|---|
| One cloud cannot read anything | T17 on in-memory clouds, T01 on real clouds | T17 here, T01 `run_real.py` in the old repo |
| Two or three clouds together still cannot decrypt without K' | T17 | here |
| Wrong owner key fails | T17 | here |
| Destroying K makes every file unreadable | T17 | here |
| One cloud down still reads, two down fails | T17, T07 | T17 here |
| Tampered or swapped objects are detected | tests/unit, T03 tamper, T15 | here and old repo |
| The HSM never exposes K | tests/hsm | here |
| Low cost | T10 storage efficiency | old repo, not yet ported |

The T01 to T16 benchmarks live in the old repo and are not ported to this one. Before the thesis uses them against this design, port them or repeat them here, so the results describe the same key schedule. Costs are computed from measured stored bytes multiplied by a price you enter, and no price is assumed in the code.

Tests and benchmarks run on the workstation only.

## Note on branches
The foundation is on `main`. The coding standard, skill lock and this guide are on the local branch `standards-and-skills` and reach the workstation only after that branch is pushed.
