"""Where objects go and how they are written. Part of the frozen core."""
import json
from dataclasses import dataclass

from .constants import FORMAT_VERSION, NONCE_LEN, SHARDS_PER_CSP


def shard_object(file_id: str, index: int) -> str:
    return f"{file_id}/shard_{index}"


def share_object(file_id: str, csp: int) -> str:
    return f"{file_id}/share_{csp}"


def csp_of_shard(index: int) -> int:
    """Cloud 0 holds shards 0 to 2, cloud 1 shards 3 to 5, cloud 2 shards 6 to 8."""
    return index // SHARDS_PER_CSP


def shards_of_csp(csp: int) -> list[int]:
    return list(range(csp * SHARDS_PER_CSP, (csp + 1) * SHARDS_PER_CSP))


def pack_shard(nonce: bytes, ciphertext: bytes) -> bytes:
    return nonce + ciphertext


def unpack_shard(blob: bytes) -> tuple[bytes, bytes]:
    return blob[:NONCE_LEN], blob[NONCE_LEN:]


@dataclass(frozen=True)
class ShareRecord:
    file_id: str
    x: int
    y: int
    padding: int
    mac: bytes            # keyed integrity tag of the file, not a plain hash


def pack_share(rec: ShareRecord) -> bytes:
    return json.dumps({"v": FORMAT_VERSION, "file_id": rec.file_id, "x": rec.x, "y": hex(rec.y),
                       "padding": rec.padding, "mac": rec.mac.hex()}, sort_keys=True).encode()


def unpack_share(blob: bytes) -> ShareRecord:
    d = json.loads(blob)
    if d.get("v") != FORMAT_VERSION:
        raise ValueError(f"unsupported share format {d.get('v')}")
    return ShareRecord(d["file_id"], int(d["x"]), int(d["y"], 16), int(d["padding"]), bytes.fromhex(d["mac"]))
