"""The write soak records every failure and cleans up after each round."""

from experiments.harness import MemoryView
from services.memory_connector import MemoryClouds
from tools.diagnose_writes import soak


def test_clean_run_records_every_write_and_leaves_nothing():
    view = MemoryView(MemoryClouds())
    out = soak(view, csp=1, rounds=2, size=1024, parallel=3)
    assert len(out) == 6
    assert all(r["error"] == "" for r in out)
    assert view.listing(1, "") == []


def test_failure_is_recorded_not_raised():
    class Broken(MemoryView):
        def write(self, csp, name, data):
            raise RuntimeError("drives offline")

    out = soak(Broken(MemoryClouds()), csp=0, rounds=2, size=16, parallel=1)
    assert [r["error"] for r in out] == ["RuntimeError: drives offline"] * 2


def test_custom_writer_is_used_instead_of_the_view():
    view = MemoryView(MemoryClouds())
    seen = []

    def writer(csp, key, data):
        seen.append((csp, len(data)))

    out = soak(view, csp=2, rounds=1, size=64, parallel=2, write=writer)
    assert seen == [(2, 64), (2, 64)]
    assert all(r["error"] == "" for r in out)
