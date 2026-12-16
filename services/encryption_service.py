"""Encryption service: AES-256-GCM of shards. It receives keys per call and keeps nothing."""

from concurrent.futures import ThreadPoolExecutor

from core import aead
from core.keys import shard_aad

from .bus import Service


def build() -> Service:
    def seal(meta, payload):
        file_id, size, keys = meta["file_id"], meta["size"], meta["keys"]
        n = len(keys)
        raws = [payload[i * size : (i + 1) * size] for i in range(n)]
        with ThreadPoolExecutor(max_workers=n) as ex:
            out = list(
                ex.map(
                    lambda i: aead.seal(bytes.fromhex(keys[i]), raws[i], shard_aad(file_id, i)),
                    range(n),
                )
            )
        return {"nonces": [nonce.hex() for nonce, _ in out]}, b"".join(ct for _, ct in out)

    def open_(meta, payload):
        file_id, size, indices = meta["file_id"], meta["size"], meta["indices"]
        keys, nonces = meta["keys"], meta["nonces"]  # keys: one hex key per entry of indices
        cts = [payload[i * size : (i + 1) * size] for i in range(len(indices))]
        with ThreadPoolExecutor(max_workers=len(indices)) as ex:
            out = list(
                ex.map(
                    lambda p: aead.open_(
                        bytes.fromhex(keys[p]),
                        bytes.fromhex(nonces[p]),
                        cts[p],
                        shard_aad(file_id, indices[p]),
                    ),
                    range(len(indices)),
                )
            )
        return {"size": len(out[0])}, b"".join(out)

    return Service("encryption", {"seal": seal, "open": open_})
