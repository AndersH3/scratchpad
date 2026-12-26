"""Typed entry points for Deal's predicate decorators.

Deal's runtime accepts a general validator and returns the original
function's type. Express that interface for the boolean predicates used by
Scratchpad instead of duplicating (or replacing) the validation mechanism.
The returned decorator is still Deal's own decorator.
"""

from collections.abc import Callable
from typing import Protocol, TypeVar, runtime_checkable

import deal

__all__ = ["ensure", "has", "pre", "raises"]

# Keep markers as the original library functions, not wrappers.
has = deal.has
raises = deal.raises

_Function = TypeVar("_Function", bound=Callable[..., object])


@runtime_checkable
class _PredicateAPI(Protocol):
    """The subset of installed Deal's decorator API used by this project."""

    def pre(
        self, validator: Callable[..., bool], *, message: str
    ) -> Callable[[_Function], _Function]:
        """Build an actual Deal precondition decorator."""
        raise NotImplementedError

    def ensure(
        self, validator: Callable[..., bool], *, message: str
    ) -> Callable[[_Function], _Function]:
        """Build an actual Deal postcondition decorator."""
        raise NotImplementedError


# Deal 4.24.6 accepts general validators, but its own type information does
# not describe their callable signature. Narrow the installed module at one
# checked boundary to the documented boolean-validator subset we actually use.
def _require_predicate_api(library: object) -> _PredicateAPI:
    """Check the documented entry points before using their typed subset."""
    if not isinstance(library, _PredicateAPI):
        raise TypeError("Deal lacks the required predicate decorator API")
    return library


_predicates = _require_predicate_api(deal)


def pre(
    predicate: Callable[..., bool], *, message: str
) -> Callable[[_Function], _Function]:
    """Attach an actual Deal precondition without changing its signature."""
    return _predicates.pre(predicate, message=message)


def ensure(
    predicate: Callable[..., bool], *, message: str
) -> Callable[[_Function], _Function]:
    """Attach an actual Deal postcondition without changing its signature."""
    return _predicates.ensure(predicate, message=message)
