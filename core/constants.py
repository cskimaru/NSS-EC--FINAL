"""Fixed parameters of NSS-EC. Part of the frozen core."""

FORMAT_VERSION = 1

RS_K = 6                      # shards needed to rebuild a file
RS_M = 3                      # parity shards
RS_N = RS_K + RS_M            # 9 shards in total

NUM_CSP = 3                   # cloud providers
SHARDS_PER_CSP = RS_N // NUM_CSP

SHAMIR_K = 2                  # shares needed to rebuild a secret
SHAMIR_N = 3                  # one share per cloud
SHAMIR_PRIME = (1 << 521) - 1  # Mersenne prime 2^521 - 1

KEY_LEN = 32                  # AES-256 key, master key, owner key and tag are 32 bytes
NONCE_LEN = 12                # AES-GCM nonce
TAG_LEN = 16                  # AES-GCM authentication tag

# HKDF labels. A change to any label changes every derived key.
INFO_ROOT = b"nss-ec-final/v1/root"
INFO_SHARD = b"nss-ec-final/v1/shard/"
INFO_INTEGRITY = b"nss-ec-final/v1/integrity"
AAD_PREFIX = b"nss-ec-final/v1/aad|"
OWNER_TAG_PREFIX = b"nss-ec-final/v1/owner-tag|"
