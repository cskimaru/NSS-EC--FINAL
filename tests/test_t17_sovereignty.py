"""T17 sovereignty tests on the full service stack with in-memory clouds."""
import itertools
import os
import unittest

from core import decode, encode
from core.constants import RS_N
from core.errors import IntegrityError
from owner.provider import SoftwareOwnerKey
from services import local
from services.bus import ServiceError
from services.memory_connector import MemoryClouds


def stack(owner=None):
    clouds = MemoryClouds()
    owner = owner or SoftwareOwnerKey()
    orch, bus = local.build(owner, clouds.build())
    return orch, clouds, owner


class Sovereignty(unittest.TestCase):
    def test_upload_download_round_trip(self):
        orch, _, _ = stack()
        data = os.urandom(300_001)
        orch.upload("doc-1", data)
        self.assertEqual(orch.download("doc-1"), data)

    def test_three_clouds_with_everything_they_hold_cannot_decrypt_without_owner_key(self):
        orch, clouds, _ = stack()
        data = os.urandom(50_000)
        orch.upload("doc-2", data)
        attacker = SoftwareOwnerKey()                       # same code, different owner key
        orch2, bus2 = local.build(attacker, clouds.build())
        with self.assertRaises(IntegrityError):
            orch2.download("doc-2")

    def test_owner_key_plus_any_two_clouds_decrypt(self):
        orch, clouds, _ = stack()
        data = os.urandom(50_000)
        orch.upload("doc-3", data)
        for down in range(3):
            clouds.down = {down}
            self.assertEqual(orch.download("doc-3"), data)

    def test_owner_key_plus_one_cloud_fails(self):
        orch, clouds, _ = stack()
        orch.upload("doc-4", os.urandom(50_000))
        clouds.down = {0, 1}
        with self.assertRaises(Exception):
            orch.download("doc-4")

    def test_destroyed_owner_key_makes_every_file_unreadable(self):
        orch, clouds, owner = stack()
        orch.upload("doc-5", os.urandom(50_000))
        owner.destroy()
        with self.assertRaises(Exception):
            orch.download("doc-5")

    def test_shares_alone_do_not_give_the_file_key(self):
        """Two clouds rebuild M, but without K' the shard keys cannot be derived."""
        from core import keys, shamir
        from core import layout
        orch, clouds, owner = stack()
        orch.upload("doc-6", os.urandom(50_000))
        recs = [layout.unpack_share(clouds.stores[j]["doc-6/share_%d" % j]) for j in (0, 1)]
        master = shamir.reconstruct([(r.x, r.y) for r in recs])
        wrong_root = keys.derive_root(master, bytes(32))   # attacker guesses the tag
        nonce, ct = layout.unpack_shard(clouds.stores[0]["doc-6/shard_0"])
        from core import aead
        with self.assertRaises(IntegrityError):
            aead.open_(keys.shard_key(wrong_root, 0), nonce, ct, keys.shard_aad("doc-6", 0))

    def test_share_object_holds_no_plain_file_hash(self):
        import hashlib
        orch, clouds, _ = stack()
        data = os.urandom(10_000)
        orch.upload("doc-7", data)
        blob = clouds.stores[0]["doc-7/share_0"]
        self.assertNotIn(hashlib.sha256(data).hexdigest().encode(), blob)


if __name__ == "__main__":
    unittest.main()
