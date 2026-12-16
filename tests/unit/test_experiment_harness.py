"""The harness must void any run that did not put the expected objects on all three clouds."""

import os
import tempfile
import unittest
from pathlib import Path
from typing import Any, cast

from experiments.harness import InvalidRun, MemoryView, Rig, execute, shard_size


class Harness(unittest.TestCase):
    def test_upload_is_verified_on_every_cloud(self):
        rig = Rig.memory()
        data = os.urandom(100_000)
        ev = rig.put(rig.new_id("x"), data)
        self.assertEqual([c["shards"] for c in ev["clouds"]], [3, 3, 3])
        self.assertEqual([c["shares"] for c in ev["clouds"]], [1, 1, 1])
        self.assertTrue(all(c["bytes"] > 3 * shard_size(len(data)) for c in ev["clouds"]))

    def test_run_that_sends_nothing_to_a_cloud_is_invalid(self):
        rig = Rig.memory()
        clouds = cast(MemoryView, rig.view).clouds
        bus: Any = rig.orch.bus
        real_put = bus.services["connector"].routes["put"]

        def lossy_put(meta, payload):  # cloud 1 silently drops everything
            return ({}, b"") if meta["csp"] == 1 else real_put(meta, payload)

        bus.services["connector"].routes["put"] = lossy_put
        with self.assertRaises(InvalidRun):
            rig.put(rig.new_id("x"), os.urandom(50_000))
        self.assertEqual(clouds.stores[1], {})

    def test_run_without_evidence_is_saved_as_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, record, path = execute(
                "TX", "empty", "safety", lambda ctx: None, Rig.memory(), {}, Path(tmp)
            )
            self.assertEqual(status, "INVALID")
            self.assertIn("no data reached", record["reason"])
            self.assertTrue(path.exists())

    def test_cleanup_leaves_the_buckets_empty(self):
        rig = Rig.memory()
        rig.put(rig.new_id("x"), os.urandom(20_000))
        self.assertEqual(rig.drop_all(), [])
        self.assertTrue(all(not s for s in cast(MemoryView, rig.view).clouds.stores))


if __name__ == "__main__":
    unittest.main()
