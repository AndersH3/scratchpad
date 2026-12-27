# Typed forwarding boundary for the installed Deal contract library.

"""Typed entry points for Deal's predicate decorators.

Deal's runtime accepts a general validator and returns the original
function's type. Express that interface for the boolean predicates used by
Scratchpad instead of duplicating (or replacing) the validation mechanism.
The returned decorator is still Deal's own decorator.
"""

from collections.abc import Callable
from typing import Protocol, TypeVar, runtime_checkable

import deal

__all__ = ["chain", "ensure", "has", "pre", "raises"]

# Keep markers as the original library functions, not wrappers.
chain = deal.chain
has = deal.has
raises = deal.raises

_Function = TypeVar("_Function", bound=Callable[..., object])


@runtime_checkable
class _PredicateAPI(Protocol):
    """The subset of installed Deal's decorator API used by this project."""

    # Describe the installed library's precondition callable without
    # reimplementing it.
    def pre(
        self, validator: Callable[..., bool], *, message: str
    ) -> Callable[[_Function], _Function]:
        """Build an actual Deal precondition decorator."""
        raise NotImplementedError

    # Describe the installed library's postcondition callable without replacing
    # it.
    def ensure(
        self, validator: Callable[..., bool], *, message: str
    ) -> Callable[[_Function], _Function]:
        """Build an actual Deal postcondition decorator."""
        raise NotImplementedError


# Deal 4.24.6 accepts general validators, but its own type information does
# not describe their callable signature. Narrow the installed module at one
# checked boundary to the documented boolean-validator subset we actually use.
# Fail early if the installed library does not provide the typed boundary.
def _require_predicate_api(library: object) -> _PredicateAPI:
    """Check the documented entry points before using their typed subset."""
    if not isinstance(library, _PredicateAPI):
        raise TypeError("Deal lacks the required predicate decorator API")
    return library


_predicates = _require_predicate_api(deal)


# Forward the predicate and message to Deal's own runtime precondition builder.
def pre(
    predicate: Callable[..., bool], *, message: str
) -> Callable[[_Function], _Function]:
    """Attach an actual Deal precondition without changing its signature."""
    return _predicates.pre(predicate, message=message)


# Forward the result predicate to Deal while retaining the original callable
# type.
def ensure(
    predicate: Callable[..., bool], *, message: str
) -> Callable[[_Function], _Function]:
    """Attach an actual Deal postcondition without changing its signature."""
    return _predicates.ensure(predicate, message=message)
