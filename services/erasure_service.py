"""Erasure-coding service: pad and Reed-Solomon RS(9,6), and the reverse."""
from core import erasure
from core.constants import RS_N
from .bus import Service


def build() -> Service:
    def encode(meta, payload):
        shards, padding = erasure.encode(payload)
        return {"padding": padding, "size": len(shards[0])}, b"".join(shards)

    def decode(meta, payload):
        size = meta["size"]
        shards = [payload[i * size:(i + 1) * size] for i in range(len(meta["indices"]))]
        return {}, erasure.decode(shards, meta["indices"], meta["padding"])

    return Service("erasure", {"encode": encode, "decode": decode})
