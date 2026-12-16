# NSS-EC-FINAL rules

Read `docs/HANDOFF.md` first. It holds the research history and the current state.

## The core is frozen
- `core/` is the foundation and the key code (primitives, key schedule, object layout, pipeline). **Never edit, add to, rename or delete anything in `core/`.**
- Also frozen: `tools/freeze_core.py` and `.github/CORE_PIN`. `python -m tools.freeze_core --write` records the core. It is run by the owner only, and never again after the tag `core-v1.0.0` exists. Until the owner has run the tests on the workstation and created that tag, the core is a release candidate.
- `python -m tools.freeze_core --verify` must pass before and after any change. CI runs it, and CI rejects pull requests that touch these files unless the title starts with `[CORE-CHANGE]`.
- If a feature seems to need a change in `core/`, stop and tell the owner. A change to the core changes every key and object format, so it would be a new major version in a new package, not an edit.

## Layers
- `core/` frozen. `owner/` owner-key providers, ceremony and custodian backup. `services/` the independent services and the orchestrator. `tests/` pass or fail checks and `experiments/` measured runs, see `docs/TEST_PLAN.md`.
- The core never sees the owner key K. It only receives the owner tag K' through an `OwnerTagProvider`.

## Working rules
- No secrets in git. `config/endpoints.json`, `config/owner.json`, `.softhsm/` and `custodian_shares/` are ignored.
- Tests and benchmarks run on the owner's workstation, not in the cloud container.
- Push to a branch and open a pull request. Do not push to `main` without the owner's permission.

## Engineering workflow
- The agent skills in `.claude/skills` and `.claude/agents` are vendored, pinned to the commits in `skills.lock.json`, and locked. Do not edit, add or remove files there. `python -m tools.verify_skills --verify` must pass, CI runs it. Only the owner re-vendors and runs `--write`.
- Locked skills: superpowers (brainstorming, writing-plans, test-driven-development, requesting and receiving code review, verification-before-completion), grill-me and grill-with-docs, domain-modeling, improve-codebase-architecture, codebase-design, tdd, git-guardrails, code-simplifier, frontend-design. gstack is pinned as an external install, see `scripts/install_gstack.sh`.
- Order of work for every feature: brainstorm the design, write the plan, write a failing test, implement, review, simplify, verify. Say what was verified and what was not.
- Code follows `docs/CODING_STANDARD.md`. `ruff check .`, `ruff format --check` and `mypy` must pass outside `core/`.
- Tests are written here and run by the owner on the workstation.
