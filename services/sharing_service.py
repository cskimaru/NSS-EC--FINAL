"""Secret-sharing service: Shamir 2-of-3 split and rebuild of M."""

from core import shamir

from .bus import Service


def build() -> Service:
    def split(meta, payload):
        return {
            "shares": [[x, hex(y)] for x, y in shamir.split(bytes.fromhex(meta["master"]))]
        }, b""

    def reconstruct(meta, payload):
        shares = [(x, int(y, 16)) for x, y in meta["shares"]]
        return {"master": shamir.reconstruct(shares).hex()}, b""

    return Service("sharing", {"split": split, "reconstruct": reconstruct})
