"""Freeze and verify the core package.

    python -m tools.freeze_core --write    record SHA-256 of every core/*.py in core/MANIFEST.sha256
                                           and the digest of the manifest in .github/CORE_PIN
    python -m tools.freeze_core --verify   exit 1 if any core file, the manifest or the pin differs

--write is run once when the core is released. After that it must not be run again.
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "core"
MANIFEST = CORE / "MANIFEST.sha256"
PIN = ROOT / ".github" / "CORE_PIN"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _manifest_text() -> str:
    files = sorted(p for p in CORE.glob("*.py"))
    return "".join(f"{_sha(p)}  core/{p.name}\n" for p in files)


def write() -> None:
    text = _manifest_text()
    MANIFEST.write_text(text)
    PIN.parent.mkdir(exist_ok=True)
    PIN.write_text(hashlib.sha256(text.encode()).hexdigest() + "\n")
    print(f"wrote {MANIFEST.relative_to(ROOT)} and {PIN.relative_to(ROOT)}")


def problems() -> list[str]:
    out = []
    if not MANIFEST.exists() or not PIN.exists():
        return ["manifest or pin is missing"]
    recorded = MANIFEST.read_text()
    if hashlib.sha256(recorded.encode()).hexdigest() != PIN.read_text().strip():
        out.append("MANIFEST.sha256 does not match .github/CORE_PIN")
    current = _manifest_text()
    if current != recorded:
        rec = dict(line.split("  ", 1)[::-1] for line in recorded.splitlines())
        cur = dict(line.split("  ", 1)[::-1] for line in current.splitlines())
        for name in sorted(set(rec) | set(cur)):
            if rec.get(name) != cur.get(name):
                out.append(f"{name} changed, added or removed")
    return out


def verify_or_exit() -> None:
    bad = problems()
    if bad:
        print("CORE IS NOT INTACT:\n  " + "\n  ".join(bad), file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    if "--write" in sys.argv:
        write()
    elif "--verify" in sys.argv:
        verify_or_exit()
        print("core intact")
    else:
        print(__doc__)
        raise SystemExit(2)
