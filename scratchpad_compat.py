"""Python-version compatibility for runtime and test overrides."""

# Use the standard library when possible and the official backport on
# Python 3.10/3.11. Both users share this single compatibility boundary.
import sys

if sys.version_info >= (3, 12):
    from typing import override
else:
    from typing_extensions import override

__all__ = ["override"]
