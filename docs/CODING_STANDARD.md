# Coding standard

## Principles
- Small independent services. Each has one job, a typed interface and no hidden state shared with another service.
- Secrets never appear in code, logs, error messages, test output or git. The key K never leaves the HSM, the core only sees K' through an `OwnerTagProvider`.
- Fail closed. An unexpected condition raises, it never returns partial or unauthenticated data.
- Cryptography uses the primitives in `core/` only. No new algorithm, no new key derivation and no comparison of secrets with `==` outside `core.kdf.constant_time_equal`.
- No clever code. A reader should follow a function without running it.

## Layout and ownership
- `core/` frozen. `owner/` owner key providers and ceremony. `services/` services and the orchestrator. `tools/` repository tooling. `tests/` pass or fail checks, `experiments/` measured runs, `results/` their output. See `docs/TEST_PLAN.md`.
- Dependencies point one way: `services` and `owner` may import `core`, `core` imports nothing from the rest.

## Python
- Python 3.12. Standard library first. A new dependency needs a written reason in the pull request.
- Public functions have type hints and a one line docstring that states behaviour, not implementation.
- Names are descriptive. Symbols from the design keep their design names where they appear in a formula (`M`, `R`, `K'`).
- Functions stay short. More than about 40 lines or more than five parameters means it should be split or take a dataclass.
- Exceptions are specific. No bare `except`, no `except Exception` unless the reason is written next to it.
- No `print` in library code. Command line entry points may print.
- No commented out code, no TODO without an issue number, no dead code.

## Tooling (checked by CI)
- `ruff check .` and `ruff format --check` with the rules in `pyproject.toml`. Line length 100.
- `mypy` with the configuration in `pyproject.toml`.
- `python -m tools.freeze_core --verify` and `python -m tools.verify_skills --verify`.
- `python -m unittest discover -s tests -t .`.
- `core/` is checked by ruff for findings but never reformatted or fixed automatically, because any byte change breaks the frozen manifest.

## Tests
- A test comes before the code it covers. Each security property has a test that tries to break it (wrong owner key, tampered object, swapped shard, missing clouds).
- Tests do not use the network or real credentials. Cloud access is replaced by `MemoryClouds`. Tests that need SoftHSM are skipped unless the environment is set.
- A test never asserts a blind `Exception`.

## Git
- Work happens on a branch and goes through a pull request. Nothing is pushed to `main` without the owner's permission.
- Commit messages are an imperative summary line and a short body that says why. One logical change per commit.
- Pull requests that touch frozen files must start the title with `[CORE-CHANGE]`.
- No secrets, no generated files, no large binaries.
