# NSS-EC-FINAL

Nested secret sharing with erasure coding for three clouds, with an owner key in an HSM (simulated with SoftHSM2).

`core/` is frozen and verified by a manifest, a pin and CI. See `docs/ARCHITECTURE.md` and `docs/CODING_STANDARD.md`.

## Setup
```
pip install -r requirements.txt
sudo apt install softhsm2
scripts/softhsm_init.sh                       # two tokens: primary and standby
export SOFTHSM2_CONF=$PWD/.softhsm/softhsm2.conf
cp config/owner.example.json config/owner.json        # set the library path and PINs
python3 -m owner.ceremony create config/owner.json
cp config/endpoints.example.json config/endpoints.json  # S3 endpoints of the three clouds
scripts/run_services.sh
```

## Tests
```
python -m tools.freeze_core --verify
python -m unittest discover -s tests -v
NSS_PKCS11_LIB=/usr/lib/softhsm/libsofthsm2.so NSS_TEST_TOKEN=nss-primary NSS_TEST_PIN=user-change-me \
  python -m unittest tests.test_pkcs11_softhsm -v
```
