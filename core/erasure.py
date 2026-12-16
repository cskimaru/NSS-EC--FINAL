"""Padding and Reed-Solomon coding with zfec, RS(9,6). Part of the frozen core."""
import zfec

from .constants import RS_K, RS_N
from .errors import ErasureError


def encode(data: bytes) -> tuple[list[bytes], int]:
    """Pad with 0 to 5 zero bytes, cut into 6 slices, add 3 parity shards.
    Returns (9 shards, padding). Shards 0 to 5 are the slices, 6 to 8 are parity."""
    padding = (RS_K - len(data) % RS_K) % RS_K
    padded = data + b"\x00" * padding
    size = len(padded) // RS_K
    shards = zfec.Encoder(RS_K, RS_N).encode([padded[i * size:(i + 1) * size] for i in range(RS_K)])
    return [bytes(s) for s in shards], padding


def decode(shards: list[bytes], indices: list[int], padding: int) -> bytes:
    """Rebuild the file from at least 6 distinct shards."""
    if len(shards) != len(indices):
        raise ErasureError("one index per shard is required")
    if len(set(indices)) < RS_K or any(not 0 <= i < RS_N for i in indices):
        raise ErasureError(f"need {RS_K} distinct shards with indices 0 to {RS_N - 1}")
    pairs = sorted(dict(zip(indices, shards)).items())[:RS_K]
    blocks = zfec.Decoder(RS_K, RS_N).decode([s for _, s in pairs], [i for i, _ in pairs])
    data = b"".join(bytes(b) for b in blocks)
    return data[:-padding] if padding else data
