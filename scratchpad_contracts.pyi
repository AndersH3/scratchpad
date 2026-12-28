# Declare the typed boolean-validator subset of the installed Deal API.
from collections.abc import Callable
from typing import TypeVar

import deal

has = deal.has
raises = deal.raises

_F = TypeVar("_F", bound=Callable[..., object])


# Declare Deal's precondition decorator while preserving callable signatures.
def pre(
    predicate: Callable[..., bool], *, message: str
) -> Callable[[_F], _F]: ...


# Declare Deal's result decorator while preserving callable signatures.
def ensure(
    predicate: Callable[..., bool], *, message: str
) -> Callable[[_F], _F]: ...


# Declare the conditions under which a documented exception is allowed.
def reason(
    event: type[Exception], predicate: Callable[..., bool], *, message: str
) -> Callable[[_F], _F]: ...
