import itertools
import os
import unittest

from core import aead, decode, encode, shamir
from core.constants import RS_N
from core.errors import ErasureError, IntegrityError, ShamirError
from owner.provider import SoftwareOwnerKey


def round_trip(data, owner, drop=()):
    enc = encode(data, "f1", owner)
    keep = [i for i in range(RS_N) if i not in drop]
    return decode(
        "f1",
        [enc.shards[i] for i in keep],
        keep,
        [enc.nonces[i] for i in keep],
        enc.shares[:2],
        enc.padding,
        enc.mac,
        owner,
    )


class ShamirTests(unittest.TestCase):
    def test_every_pair_rebuilds(self):
        secret = os.urandom(32)
        shares = shamir.split(secret)
        for pair in itertools.combinations(shares, 2):
            self.assertEqual(shamir.reconstruct(list(pair)), secret)

    def test_one_share_is_refused(self):
        with self.assertRaises(ShamirError):
            shamir.reconstruct(shamir.split(os.urandom(32))[:1])

    def test_custodian_3_of_5(self):
        secret = os.urandom(32)
        shares = shamir.split(secret, 3, 5)
        for trio in itertools.combinations(shares, 3):
            self.assertEqual(shamir.reconstruct(list(trio), k=3), secret)
        with self.assertRaises(ShamirError):
            shamir.reconstruct(shares[:2], k=3)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.owner = SoftwareOwnerKey()

    def test_round_trip_all_padding_cases(self):
        for size in [*range(1, 14), 1000, 4096, 100003]:
            data = os.urandom(size)
            self.assertEqual(round_trip(data, self.owner), data, size)

    def test_any_three_shards_may_be_missing(self):
        data = os.urandom(5000)
        for drop in itertools.combinations(range(RS_N), 3):
            self.assertEqual(round_trip(data, self.owner, drop), data)

    def test_four_missing_shards_fail(self):
        with self.assertRaises(ErasureError):
            round_trip(os.urandom(5000), self.owner, (0, 1, 2, 3))

    def test_tampered_shard_is_detected(self):
        enc = encode(os.urandom(2000), "f1", self.owner)
        bad = bytearray(enc.shards[0])
        bad[0] ^= 1
        shards = [bytes(bad), *enc.shards[1:6]]
        with self.assertRaises(IntegrityError):
            decode(
                "f1",
                shards,
                list(range(6)),
                enc.nonces[:6],
                enc.shares[:2],
                enc.padding,
                enc.mac,
                self.owner,
            )

    def test_shards_cannot_be_swapped(self):
        enc = encode(os.urandom(2000), "f1", self.owner)
        shards = [enc.shards[1], enc.shards[0], *enc.shards[2:6]]
        nonces = [enc.nonces[1], enc.nonces[0], *enc.nonces[2:6]]
        with self.assertRaises(IntegrityError):
            decode(
                "f1",
                shards,
                list(range(6)),
                nonces,
                enc.shares[:2],
                enc.padding,
                enc.mac,
                self.owner,
            )

    def test_shard_of_one_file_does_not_open_in_another(self):
        enc = encode(os.urandom(2000), "f1", self.owner)
        with self.assertRaises(IntegrityError):
            decode(
                "f2",
                enc.shards[:6],
                list(range(6)),
                enc.nonces[:6],
                enc.shares[:2],
                enc.padding,
                enc.mac,
                self.owner,
            )

    def test_aead_rejects_wrong_aad(self):
        nonce, ct = aead.seal(os.urandom(32), b"x" * 10, b"a")
        with self.assertRaises(IntegrityError):
            aead.open_(os.urandom(32), nonce, ct, b"b")


if __name__ == "__main__":
    unittest.main()
