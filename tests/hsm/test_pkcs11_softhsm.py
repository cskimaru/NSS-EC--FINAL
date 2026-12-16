"""Runs only when SoftHSM2 is set up (see scripts/softhsm_init.sh). Compares the token's HMAC
with the software HMAC of the same key, so the PKCS#11 path is proven to give the same K'.

    export SOFTHSM2_CONF=$PWD/.softhsm/softhsm2.conf
    export NSS_PKCS11_LIB=/usr/lib/softhsm/libsofthsm2.so
    export NSS_TEST_TOKEN=nss-primary NSS_TEST_PIN=user-change-me
"""

import os
import unittest
import uuid

try:
    import pkcs11
    from pkcs11 import Attribute, KeyType, ObjectClass

    from owner.ceremony import import_key
    from owner.provider import Pkcs11OwnerKey, SoftwareOwnerKey
except ImportError:  # python-pkcs11 is optional, the test is then skipped
    HAVE_PKCS11 = False
else:
    HAVE_PKCS11 = True

LIB, TOKEN, PIN = (
    os.environ.get("NSS_PKCS11_LIB"),
    os.environ.get("NSS_TEST_TOKEN"),
    os.environ.get("NSS_TEST_PIN"),
)


@unittest.skipUnless(HAVE_PKCS11 and LIB and TOKEN and PIN, "SoftHSM2 environment not set")
class SoftHsm(unittest.TestCase):
    def _remove_test_key(self, label: str) -> None:
        """Delete the key this test created so the token holds only the owner key afterwards."""
        assert LIB and TOKEN and PIN
        token = pkcs11.lib(LIB).get_token(token_label=TOKEN)
        with token.open(rw=True, user_pin=PIN) as session:
            session.get_key(
                object_class=ObjectClass.SECRET_KEY,
                key_type=KeyType.GENERIC_SECRET,
                label=label,
            ).destroy()

    def test_token_tag_equals_software_tag_and_key_is_not_extractable(self):
        assert LIB and TOKEN and PIN
        k, label = os.urandom(32), "test-" + uuid.uuid4().hex[:8]
        import_key(LIB, TOKEN, PIN, k, label)
        self.addCleanup(self._remove_test_key, label)
        hsm = Pkcs11OwnerKey(LIB, TOKEN, PIN, label)
        self.addCleanup(hsm.close)  # runs before the key is removed
        self.assertEqual(hsm.tag("file-1"), SoftwareOwnerKey(k).tag("file-1"))

        key = hsm._session.get_key(
            object_class=ObjectClass.SECRET_KEY, key_type=KeyType.GENERIC_SECRET, label=label
        )
        self.assertFalse(key[Attribute.EXTRACTABLE])
        for usage in (Attribute.ENCRYPT, Attribute.DECRYPT, Attribute.WRAP, Attribute.UNWRAP):
            self.assertFalse(key[usage])
        with self.assertRaises(pkcs11.exceptions.PKCS11Error):
            key[Attribute.VALUE]


if __name__ == "__main__":
    unittest.main()
