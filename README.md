# NSS-EC-FINAL

Nested secret sharing with erasure coding across three clouds, with the owner key held in an HSM (simulated with SoftHSM2). The aim is data safety and sovereignty for an organization at the lowest possible cost.

## Layout
| Folder | Purpose |
|---|---|
| `core/` | Frozen foundation. Primitives, key schedule, object layout, pipeline. |
| `owner/` | Owner-key providers, key ceremony, custodian backup. |
| `services/` | Eight small services and the orchestrator. |
| `tests/` | Pass or fail checks: `unit`, `sovereignty`, `hsm`, `guards`. |
| `experiments/` | Measured runs grouped as `safety`, `sovereignty`, `cost`, `resilience`. |
| `results/` | Output of the experiments, one folder per id. |
| `config/` | Example configuration. Real files are git-ignored. |
| `scripts/` | HSM setup and service launch. |
| `tools/` | Checks for the frozen core and the locked skills. |
| `docs/` | Architecture, test plan, coding standard, workstation guide, handoff. |

## Start here
1. `docs/WORKSTATION_SETUP.md` to install the simulator and run everything.
2. `docs/TEST_PLAN.md` for what each test proves, and `docs/TRACKER.md` for the current status.
3. `docs/HANDOFF.md` for the research history and current state.

## Quick checks
```
python -m tools.freeze_core --verify
python -m tools.verify_skills --verify
python -m unittest discover -s tests -t . -v
```
