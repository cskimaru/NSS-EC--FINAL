"""Verify or record the locked agent skills.

    python -m tools.verify_skills --verify   exit 1 if a vendored file differs from the lock
    python -m tools.verify_skills --write    recompute the file hashes (owner only)

skills.lock.json pins each source repository to a commit and records a SHA-256 for every
vendored file.
The vendored copies are byte-identical to upstream and must not be edited.
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "skills.lock.json"


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _files(rel: str) -> dict[str, str]:
    base = ROOT / rel
    paths = [base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file())
    return {p.relative_to(ROOT).as_posix(): _hash(p) for p in paths}


def write() -> None:
    lock = json.loads(LOCK.read_text())
    for source in lock["vendored"]:
        source["files"] = {}
        for rel in source["paths"]:
            source["files"].update(_files(rel))
    LOCK.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n")
    print(f"recorded {sum(len(s['files']) for s in lock['vendored'])} files in {LOCK.name}")


def problems() -> list[str]:
    lock = json.loads(LOCK.read_text())
    out: list[str] = []
    for source in lock["vendored"]:
        recorded = source["files"]
        current: dict[str, str] = {}
        for rel in source["paths"]:
            current.update(_files(rel))
        out.extend(
            f"{source['name']}: {name} changed, added or removed"
            for name in sorted(set(recorded) | set(current))
            if recorded.get(name) != current.get(name)
        )
    return out


def main(argv: list[str]) -> int:
    if "--write" in argv:
        write()
        return 0
    if "--verify" in argv:
        bad = problems()
        if bad:
            print("LOCKED SKILLS CHANGED:\n  " + "\n  ".join(bad), file=sys.stderr)
            return 1
        print("locked skills intact")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
