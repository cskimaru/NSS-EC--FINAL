"""Owner key providers. K' = HMAC-SHA256(K, owner_tag_message(file_id)).

Pkcs11OwnerKey   K lives in a PKCS#11 token (SoftHSM2 in the simulation, a real HSM in production).
                 K is created non-extractable, so only K' can leave the device.
SoftwareOwnerKey K lives in process memory. For unit tests only. It is NOT an HSM.
"""

import secrets
import threading
from typing import Any

from core.constants import KEY_LEN
from core.kdf import hmac_sha256
from core.keys import owner_tag_message

KEY_LABEL = "nss-owner-key"


class SoftwareOwnerKey:
    """Test double. Never use it to protect real data."""

    def __init__(self, key: bytes | None = None):
        self._key: bytes | None = key if key is not None else secrets.token_bytes(KEY_LEN)

    def tag(self, file_id: str) -> bytes:
        if self._key is None:
            raise RuntimeError("owner key has been destroyed")
        return hmac_sha256(self._key, owner_tag_message(file_id))

    def destroy(self) -> None:
        self._key = None


class Pkcs11OwnerKey:
    """Owner key held in a PKCS#11 token. Signs with the CKM_SHA256_HMAC mechanism."""

    def __init__(self, lib_path: str, token_label: str, pin: str, key_label: str = KEY_LABEL):
        import pkcs11
        from pkcs11 import KeyType, ObjectClass

        self._lib = pkcs11.lib(lib_path)
        self._token = self._lib.get_token(token_label=token_label)
        self._session = self._token.open(user_pin=pin)
        self._lock = threading.Lock()  # PKCS#11 sessions are not thread safe
        # The token returns a secret key object that supports sign, typed loosely by the library.
        self._key: Any = self._session.get_key(
            object_class=ObjectClass.SECRET_KEY, key_type=KeyType.GENERIC_SECRET, label=key_label
        )

    def tag(self, file_id: str) -> bytes:
        from pkcs11 import Mechanism

        with self._lock:
            return bytes(
                self._key.sign(owner_tag_message(file_id), mechanism=Mechanism.SHA256_HMAC)
            )

    def close(self) -> None:
        self._session.close()


def from_config(cfg: dict):
    """Build a provider from a config dict.

    {"type": "pkcs11", "lib": ..., "token_label": ..., "pin": ...} or {"type": "software"}.
    """
    if cfg.get("type") == "software":
        return SoftwareOwnerKey()
    return Pkcs11OwnerKey(
        cfg["lib"], cfg["token_label"], cfg["pin"], cfg.get("key_label", KEY_LABEL)
    )
