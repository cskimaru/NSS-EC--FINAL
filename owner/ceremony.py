"""Key ceremony: create the owner key K, load it into the HSMs, and split it among custodians.

    python -m owner.ceremony create  config/owner.json
    python -m owner.ceremony restore config/owner.json custodian_shares/custodian_1.share ...

K is generated in memory once, imported into every token as a non-extractable key, split with
Shamir m-of-n (default 3-of-5) into custodian share files, and then dropped. A hardware HSM would
normally do the backup with its own wrap and unwrap. This simulation uses Shamir on K itself, so
K is in memory for the duration of the ceremony.
"""

import json
import secrets
import sys
from pathlib import Path

from core import shamir
from core.constants import KEY_LEN
from core.kdf import hmac_sha256
from owner.provider import KEY_LABEL

CHECK_MESSAGE = b"nss-ec-final/v1/ceremony-check"


def _check_value(k: bytes) -> str:
    return hmac_sha256(k, CHECK_MESSAGE).hex()


def import_key(lib_path: str, token_label: str, pin: str, k: bytes, label: str = KEY_LABEL) -> None:
    """Store K in a token as a sensitive, non-extractable generic secret key usable for HMAC."""
    import pkcs11
    from pkcs11 import Attribute, KeyType, ObjectClass

    token = pkcs11.lib(lib_path).get_token(token_label=token_label)
    with token.open(rw=True, user_pin=pin) as session:
        session.create_object(
            {
                Attribute.CLASS: ObjectClass.SECRET_KEY,
                Attribute.KEY_TYPE: KeyType.GENERIC_SECRET,
                Attribute.VALUE: k,
                Attribute.LABEL: label,
                Attribute.TOKEN: True,
                Attribute.SENSITIVE: True,
                Attribute.EXTRACTABLE: False,
                Attribute.SIGN: True,
                Attribute.VERIFY: True,
                Attribute.ENCRYPT: False,
                Attribute.DECRYPT: False,
                Attribute.WRAP: False,
                Attribute.UNWRAP: False,
                Attribute.DERIVE: False,
            }
        )


def create(cfg: dict) -> None:
    k = secrets.token_bytes(KEY_LEN)
    for role in ("primary", "standby"):
        if role in cfg:
            import_key(cfg["lib"], cfg[role]["token_label"], cfg[role]["pin"], k)
            print(f"loaded K into the {role} token {cfg[role]['token_label']}")
    m, n = cfg["custodians"]["m"], cfg["custodians"]["n"]
    out = Path(cfg["custodians"]["out_dir"])
    out.mkdir(parents=True, exist_ok=True)
    check = _check_value(k)
    for x, y in shamir.split(k, m, n):
        (out / f"custodian_{x}.share").write_text(
            json.dumps({"m": m, "n": n, "x": x, "y": hex(y), "check": check})
        )
    print(f"wrote {n} custodian shares to {out}, any {m} restore K")


def restore(cfg: dict, share_files: list[str]) -> None:
    recs = [json.loads(Path(f).read_text()) for f in share_files]
    m = recs[0]["m"]
    k = shamir.reconstruct([(r["x"], int(r["y"], 16)) for r in recs], k=m)
    if _check_value(k) != recs[0]["check"]:
        raise SystemExit(
            "restored key does not match the ceremony check value, wrong or damaged shares"
        )
    import_key(cfg["lib"], cfg["restore_into"]["token_label"], cfg["restore_into"]["pin"], k)
    print(f"restored K into token {cfg['restore_into']['token_label']}")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "create":
        create(json.loads(Path(sys.argv[2]).read_text()))
    elif len(sys.argv) >= 4 and sys.argv[1] == "restore":
        restore(json.loads(Path(sys.argv[2]).read_text()), sys.argv[3:])
    else:
        print(__doc__)
        raise SystemExit(2)
