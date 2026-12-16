"""Exceptions raised by the core. Part of the frozen core."""


class CoreError(Exception):
    """Base class for all core errors."""


class ShamirError(CoreError):
    """Too few shares, repeated shares, or a share set that gives no valid secret."""


class ErasureError(CoreError):
    """Too few shards, or shard indices that do not fit the code."""


class IntegrityError(CoreError):
    """Decryption failed, or the rebuilt file does not match its integrity tag."""
