"""The bucket cleaner removes only what it is told to and reports what it could not remove."""

from experiments.harness import MemoryView
from services.memory_connector import MemoryClouds
from tools.clean_buckets import DEFAULT_PREFIXES, delete, find, report


def _filled() -> MemoryView:
    view = MemoryView(MemoryClouds())
    view.write(0, "exp-v01-aa/shard_0", b"x" * 10)
    view.write(0, "diag-writes/1-0-0", b"y" * 5)
    view.write(0, "keep-me/data", b"z" * 3)
    view.write(1, "exp-v01-aa/share_1", b"s" * 2)
    return view


def test_find_returns_only_the_given_prefixes():
    found = find(_filled(), DEFAULT_PREFIXES)
    assert [[n for n, _ in objs] for objs in found] == [
        ["diag-writes/1-0-0", "exp-v01-aa/shard_0"],
        ["exp-v01-aa/share_1"],
        [],
    ]


def test_delete_removes_them_and_leaves_the_rest():
    view = _filled()
    assert delete(view, find(view, DEFAULT_PREFIXES)) == []
    assert find(view, DEFAULT_PREFIXES) == [[], [], []]
    assert view.listing(0, "") == [("keep-me/data", 3)]


def test_a_failed_delete_is_reported_and_the_others_still_go():
    class Stubborn(MemoryView):
        def delete(self, csp, name):
            if name.endswith("shard_0"):
                raise RuntimeError("drives offline")
            super().delete(csp, name)

    view = Stubborn(MemoryClouds())
    view.write(0, "exp-a/shard_0", b"1")
    view.write(0, "exp-a/share_0", b"2")
    failed = delete(view, find(view, DEFAULT_PREFIXES))
    assert len(failed) == 1 and "exp-a/shard_0" in failed[0]
    assert view.listing(0, "") == [("exp-a/shard_0", 1)]


def test_report_gives_objects_and_bytes_per_cloud():
    view = _filled()
    text = report(view.names, find(view, DEFAULT_PREFIXES))
    assert "mem-0: 2 objects, 15 bytes" in text
    assert "mem-1: 1 objects, 2 bytes" in text
    assert "mem-2: 0 objects, 0 bytes" in text
