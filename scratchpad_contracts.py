"""Typed entry points for Deal's predicate decorators.

Deal's runtime accepts a general validator and returns the original
function's type. Express that interface for the boolean predicates used by
Scratchpad instead of duplicating (or replacing) the validation mechanism.
The returned decorator is still Deal's own decorator.
"""

from collections.abc import Callable
from typing import TypeVar, cast

import deal

__all__ = ["ensure", "has", "pre", "raises"]

# Keep markers as the original library functions, not wrappers.
has = deal.has
raises = deal.raises

_Function = TypeVar("_Function", bound=Callable[..., object])


def pre(
    predicate: Callable[..., bool], *, message: str
) -> Callable[[_Function], _Function]:
    """Attach an actual Deal precondition without changing its signature."""
    return cast(
        Callable[[_Function], _Function], deal.pre(predicate, message=message)
    )


def ensure(
    predicate: Callable[..., bool], *, message: str
) -> Callable[[_Function], _Function]:
    """Attach an actual Deal postcondition without changing its signature."""
    return cast(
        Callable[[_Function], _Function],
        deal.ensure(predicate, message=message),
    )
