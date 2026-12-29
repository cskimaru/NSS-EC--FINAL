"""Lists leftovers in the three buckets and deletes them when asked.

Experiments name their objects exp-<id>/ and the write soak uses diag-writes/, so by default
only those are touched. Nothing is deleted without --delete.

    python -m tools.clean_buckets                 # list only
    python -m tools.clean_buckets --delete        # delete the exp- and diag-writes/ objects
    python -m tools.clean_buckets --all --delete  # everything in all three buckets, asks first
"""

import argparse
from collections.abc import Sequence
from typing import Any

from experiments.harness import S3View
from services.connector_service import load_endpoints

DEFAULT_PREFIXES = ("exp-", "diag-writes/")
SHOWN_PER_CLOUD = 40


def find(view: Any, prefixes: Sequence[str]) -> list[list[tuple[str, int]]]:
    """Per cloud, the sorted (name, bytes) of every object under any of the prefixes."""
    return [
        sorted({obj for prefix in prefixes for obj in view.listing(csp, prefix)})
        for csp in range(len(view.names))
    ]


def delete(view: Any, found: list[list[tuple[str, int]]]) -> list[str]:
    """Deletes every found object. Returns one line per object that could not be deleted."""
    problems: list[str] = []
    for csp, objects in enumerate(found):
        for name, _ in objects:
            try:
                view.delete(csp, name)
            except Exception as exc:  # the others must still be deleted
                problems.append(f"{view.names[csp]}/{name}: {type(exc).__name__}: {str(exc)[:100]}")
    return problems


def report(names: Sequence[str], found: list[list[tuple[str, int]]]) -> str:
    lines: list[str] = []
    for name, objects in zip(names, found, strict=True):
        total = sum(size for _, size in objects)
        lines.append(f"{name}: {len(objects)} objects, {total:,} bytes")
        lines += [f"    {key}  {size:,}" for key, size in objects[:SHOWN_PER_CLOUD]]
        if len(objects) > SHOWN_PER_CLOUD:
            lines.append(f"    and {len(objects) - SHOWN_PER_CLOUD} more")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--delete", action="store_true", help="delete what is listed")
    ap.add_argument(
        "--all", action="store_true", help="every object, not only exp- and diag-writes/"
    )
    args = ap.parse_args()
    view = S3View(load_endpoints())
    prefixes = ("",) if args.all else DEFAULT_PREFIXES
    found = find(view, prefixes)
    print(report(view.names, found))
    if not args.delete:
        print("Nothing deleted. Add --delete to remove the objects listed above.")
        return
    if args.all and input("Type yes to delete everything in all three buckets: ") != "yes":
        print("Nothing deleted.")
        return
    problems = delete(view, found)
    left = find(view, prefixes)
    print("Could not delete:" if problems else "Every listed object was deleted.")
    print("\n".join(problems))
    print(f"Objects left: {sum(len(objects) for objects in left)}")


if __name__ == "__main__":
    main()
