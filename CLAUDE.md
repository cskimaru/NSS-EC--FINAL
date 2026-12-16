# NSS-EC-FINAL rules

## The core is frozen
- `core/` is the foundation and the key code (primitives, key schedule, object layout, pipeline). **Never edit, add to, rename or delete anything in `core/`.**
- Also frozen: `tools/freeze_core.py` and `.github/CORE_PIN`. `python -m tools.freeze_core --write` records the core. It is run by the owner only, and never again after the tag `core-v1.0.0` exists. Until the owner has run the tests on the workstation and created that tag, the core is a release candidate.
- `python -m tools.freeze_core --verify` must pass before and after any change. CI runs it, and CI rejects pull requests that touch these files unless the title starts with `[CORE-CHANGE]`.
- If a feature seems to need a change in `core/`, stop and tell the owner. A change to the core changes every key and object format, so it would be a new major version in a new package, not an edit.

## Layers
- `core/` frozen. `owner/` owner-key providers, ceremony and custodian backup. `services/` the independent services and the orchestrator. `tests/` unit and sovereignty tests.
- The core never sees the owner key K. It only receives the owner tag K' through an `OwnerTagProvider`.

## Working rules
- No secrets in git. `config/endpoints.json`, `config/owner.json`, `.softhsm/` and `custodian_shares/` are ignored.
- Tests and benchmarks run on the owner's workstation, not in the cloud container.
- Push to a branch and open a pull request. Do not push to `main` without the owner's permission.
