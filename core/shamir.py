"""Shamir secret sharing over GF(2^521 - 1) for 32-byte secrets. Part of the frozen core."""
import secrets

from .constants import KEY_LEN, SHAMIR_K, SHAMIR_N, SHAMIR_PRIME
from .errors import ShamirError

Share = tuple[int, int]


def split(secret: bytes, k: int = SHAMIR_K, n: int = SHAMIR_N) -> list[Share]:
    """Split a 32-byte secret into n shares. Any k shares rebuild it, fewer reveal nothing."""
    if len(secret) != KEY_LEN:
        raise ShamirError("secret must be 32 bytes")
    if not 1 < k <= n:
        raise ShamirError("need 1 < k <= n")
    coeffs = [int.from_bytes(secret, "big")] + [secrets.randbelow(SHAMIR_PRIME) for _ in range(k - 1)]
    shares = []
    for x in range(1, n + 1):
        y = 0
        for c in reversed(coeffs):          # Horner evaluation
            y = (y * x + c) % SHAMIR_PRIME
        shares.append((x, y))
    return shares


def reconstruct(shares: list[Share], k: int = SHAMIR_K) -> bytes:
    """Rebuild the secret from at least k shares. Raises ShamirError otherwise."""
    if len(shares) < k:
        raise ShamirError(f"need at least {k} shares, got {len(shares)}")
    use = shares[:k]
    xs = [x for x, _ in use]
    if len(set(xs)) != len(xs) or any(x <= 0 for x in xs):
        raise ShamirError("shares must have distinct positive x values")
    secret = 0
    for i, (xi, yi) in enumerate(use):
        num = den = 1
        for j, (xj, _) in enumerate(use):
            if i != j:
                num = (num * -xj) % SHAMIR_PRIME
                den = (den * (xi - xj)) % SHAMIR_PRIME
        secret = (secret + yi * num * pow(den, SHAMIR_PRIME - 2, SHAMIR_PRIME)) % SHAMIR_PRIME
    if secret >= 1 << (KEY_LEN * 8):
        raise ShamirError("shares do not belong to one 32-byte secret")
    return secret.to_bytes(KEY_LEN, "big")
