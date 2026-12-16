"""AES-256-GCM seal and open. Part of the frozen core."""
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .constants import KEY_LEN, NONCE_LEN
from .errors import IntegrityError


def seal(key: bytes, plaintext: bytes, aad: bytes) -> tuple[bytes, bytes]:
    """Encrypt and authenticate. Returns (nonce, ciphertext_with_tag)."""
    if len(key) != KEY_LEN:
        raise ValueError("key must be 32 bytes")
    nonce = os.urandom(NONCE_LEN)
    return nonce, AESGCM(key).encrypt(nonce, plaintext, aad)


def open_(key: bytes, nonce: bytes, ciphertext: bytes, aad: bytes) -> bytes:
    """Verify and decrypt. Raises IntegrityError when the key, nonce, data or aad is wrong."""
    if len(key) != KEY_LEN:
        raise ValueError("key must be 32 bytes")
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, aad)
    except InvalidTag as exc:
        raise IntegrityError("authentication failed") from exc
