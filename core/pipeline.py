"""Encode and decode. Part of the frozen core.

encode:  tag -> M -> R -> 9 keys | RS(9,6) | AES-256-GCM per shard | Shamir(M) | integrity tag
decode:  Shamir -> M | tag -> R -> keys | AES-256-GCM open | RS decode | integrity check
The owner tag K' comes from an OwnerTagProvider, so the core never touches the owner key.
"""
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from . import aead, erasure, keys, shamir
from .constants import RS_K, RS_N
from .errors import ErasureError, IntegrityError
from .kdf import constant_time_equal, hmac_sha256
from .shamir import Share


@dataclass(frozen=True)
class Encoded:
    file_id: str
    shards: list[bytes]          # 9 ciphertext shards (with GCM tag), no nonce
    nonces: list[bytes]          # 9 nonces
    shares: list[Share]          # 3 Shamir shares of M, one per cloud
    padding: int
    mac: bytes                   # keyed integrity tag of the plaintext file
    timings_ms: dict = field(default_factory=dict)


def encode(data: bytes, file_id: str, owner: keys.OwnerTagProvider, workers: int = RS_N) -> Encoded:
    t = {}
    t0 = time.perf_counter()
    master = keys.new_master_key()
    owner_tag = owner.tag(file_id)
    t["owner_tag_ms"] = (time.perf_counter() - t0) * 1000

    root = keys.derive_root(master, owner_tag)
    shard_keys = [keys.shard_key(root, i) for i in range(RS_N)]

    t1 = time.perf_counter()
    raw, padding = erasure.encode(data)
    t["erasure_ms"] = (time.perf_counter() - t1) * 1000

    t2 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        sealed = list(ex.map(lambda i: aead.seal(shard_keys[i], raw[i], keys.shard_aad(file_id, i)), range(RS_N)))
    t["aead_ms"] = (time.perf_counter() - t2) * 1000

    t3 = time.perf_counter()
    shares = shamir.split(master)
    t["shamir_ms"] = (time.perf_counter() - t3) * 1000

    mac = hmac_sha256(keys.integrity_key(root), data)
    t["total_ms"] = (time.perf_counter() - t0) * 1000
    return Encoded(file_id, [c for _, c in sealed], [n for n, _ in sealed], shares, padding, mac, t)


def decode(file_id: str, shards: list[bytes], indices: list[int], nonces: list[bytes],
           shares: list[Share], padding: int, mac: bytes, owner: keys.OwnerTagProvider,
           workers: int = RS_K) -> bytes:
    if len(set(indices)) < RS_K:
        raise ErasureError(f"need {RS_K} distinct shards")
    master = shamir.reconstruct(shares)
    root = keys.derive_root(master, owner.tag(file_id))

    chosen = list(dict(zip(indices, range(len(indices)))).items())[:RS_K]   # (shard index, position)

    def open_one(item):
        idx, pos = item
        return aead.open_(keys.shard_key(root, idx), nonces[pos], shards[pos], keys.shard_aad(file_id, idx))

    with ThreadPoolExecutor(max_workers=workers) as ex:
        plain = list(ex.map(open_one, chosen))
    data = erasure.decode(plain, [idx for idx, _ in chosen], padding)

    if not constant_time_equal(hmac_sha256(keys.integrity_key(root), data), mac):
        raise IntegrityError("file integrity tag does not match")
    return data
