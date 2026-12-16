"""NSS-EC foundation. FROZEN: do not edit any file in this package.

See CLAUDE.md and tools/freeze_core.py. A change here changes every key and object format.
"""
from .constants import *  # noqa: F401,F403
from .errors import CoreError, ErasureError, IntegrityError, ShamirError  # noqa: F401
from .pipeline import Encoded, decode, encode  # noqa: F401

CORE_VERSION = "1.0.0"
