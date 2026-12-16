"""Integrity service: keyed integrity tag of a whole file."""

from core.kdf import constant_time_equal, hmac_sha256

from .bus import Service


def build() -> Service:
    def mac(meta, payload):
        return {"mac": hmac_sha256(bytes.fromhex(meta["key"]), payload).hex()}, b""

    def verify(meta, payload):
        ok = constant_time_equal(
            hmac_sha256(bytes.fromhex(meta["key"]), payload), bytes.fromhex(meta["mac"])
        )
        return {"ok": ok}, b""

    return Service("integrity", {"mac": mac, "verify": verify})
