# Compatibility import for the standard override decorator and backport.

"""Shared standard typing override, with the supported backport."""

# Detect the API rather than hard-coding interpreter version numbers.
# Python 3.10/3.11 take the official backport; later interpreters
# normally use the standard library without an extra runtime dependency.
try:
    from typing import override
except ImportError:
    from typing_extensions import override

__all__ = ["override"]
