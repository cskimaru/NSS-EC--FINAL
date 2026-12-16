"""Key schedule. Part of the frozen core.

    M  (master key, 32 random bytes, new for every file, split with Shamir across the clouds)
    K' (owner tag, 32 bytes, HMAC-SHA256(K, file_id), computed inside the owner's HSM)

    R   = HKDF(M, salt = K', info = root label)
    k_i = HKDF(R, info = shard label + i)       AES-256 key of shard i
    k_m = HKDF(R, info = integrity label)       HMAC key for the file integrity tag

Whoever lacks K' cannot compute R, even when all three clouds give up their shares and M is rebuilt.
"""
import secrets
from typing import Protocol

from .constants import AAD_PREFIX, INFO_INTEGRITY, INFO_ROOT, INFO_SHARD, KEY_LEN, OWNER_TAG_PREFIX
from .kdf import hkdf


class OwnerTagProvider(Protocol):
    """Anything that returns the 32-byte owner tag K' for a file id.
    Implemented in owner/ (SoftHSM, software). The core never sees the owner key K."""

    def tag(self, file_id: str) -> bytes: ...


def owner_tag_message(file_id: str) -> bytes:
    """The message the owner key signs: K' = HMAC-SHA256(K, owner_tag_message(file_id))."""
    return OWNER_TAG_PREFIX + file_id.encode()


def new_master_key() -> bytes:
    return secrets.token_bytes(KEY_LEN)


def derive_root(master_key: bytes, owner_tag: bytes) -> bytes:
    if len(master_key) != KEY_LEN or len(owner_tag) != KEY_LEN:
        raise ValueError("master key and owner tag must be 32 bytes")
    return hkdf(master_key, owner_tag, INFO_ROOT)


def shard_key(root: bytes, index: int) -> bytes:
    return hkdf(root, None, INFO_SHARD + str(index).encode())


def integrity_key(root: bytes) -> bytes:
    return hkdf(root, None, INFO_INTEGRITY)


def shard_aad(file_id: str, index: int) -> bytes:
    """Associated data. Binds each shard to its file and position, so shards cannot be swapped."""
    return AAD_PREFIX + file_id.encode() + b"|" + str(index).encode()
