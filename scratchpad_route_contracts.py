# Closed keyboard route vocabulary and payload validation.

"""Validate action, native message, text and ignore routes before dispatch."""

import unicodedata
from collections.abc import Callable
from operator import is_
from typing import TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_key_helpers import INSERTABLE_TEXT, NATIVE_COMMANDS, SHORTCUTS

# The only native messages that a route may deliver to the editor.
_ROUTE_NATIVE_MESSAGES = frozenset(NATIVE_COMMANDS.values())
_ROUTE_ACTIONS = frozenset(SHORTCUTS.values())
_ROUTE_TAGS = frozenset(("action", "native", "text", "ignore"))


class _ValidRouteSpec(TypedDict):
    """Independent result checks for the closed route vocabulary."""

    candidate: object
    result: bool


_VALID_ROUTE_CHECKS: tuple[Callable[[_ValidRouteSpec], bool], ...] = (
    # A validator must return a real Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # Never approve non-tuple route containers.
    lambda _: isinstance(_["candidate"], tuple) or not _["result"],
    # Never approve a route with missing or surplus fields.
    lambda _: (
        not _["result"] or len(cast(tuple[object, ...], _["candidate"])) == 2
    ),
    # A successful route has a textual tag.
    lambda _: (
        not _["result"]
        or isinstance(cast(tuple[object, ...], _["candidate"])[0], str)
    ),
    # No unknown tag can reach the native dispatcher.
    lambda _: (
        not _["result"]
        or cast(tuple[str, object], _["candidate"])[0] in _ROUTE_TAGS
    ),
    # Action payloads must be strings.
    lambda _: (
        not _["result"]
        or (
            (items := cast(tuple[str, object], _["candidate"]))[0] != "action"
            or isinstance(items[1], str)
        )
    ),
    # Action payloads must be in the declared shortcut table.
    lambda _: (
        not _["result"]
        or (
            (items := cast(tuple[str, str], _["candidate"]))[0] != "action"
            or items[1] in _ROUTE_ACTIONS
        )
    ),
    # Every recognized action pair is a valid route.
    lambda _: (
        _["result"]
        or not (
            isinstance(_["candidate"], tuple)
            and len(items := cast(tuple[object, ...], _["candidate"])) == 2
            and isinstance(items[0], str)
            and items[0] == "action"
            and isinstance(items[1], str)
            and items[1] in _ROUTE_ACTIONS
        )
    ),
    # Native message IDs must be exact integers, not Boolean flags.
    lambda _: (
        not _["result"]
        or (
            (items := cast(tuple[str, object], _["candidate"]))[0] != "native"
            or is_(type(items[1]), int)
        )
    ),
    # Native message IDs must come from the supported movement/edit tables.
    lambda _: (
        not _["result"]
        or (
            (items := cast(tuple[str, int], _["candidate"]))[0] != "native"
            or items[1] in _ROUTE_NATIVE_MESSAGES
        )
    ),
    # Every allowed exact native message pair is a valid route.
    lambda _: (
        _["result"]
        or not (
            isinstance(_["candidate"], tuple)
            and len(items := cast(tuple[object, ...], _["candidate"])) == 2
            and isinstance(items[0], str)
            and items[0] == "native"
            and is_(type(items[1]), int)
            and items[1] in _ROUTE_NATIVE_MESSAGES
        )
    ),
    # Text routes must carry actual Unicode strings.
    lambda _: (
        not _["result"]
        or (
            (items := cast(tuple[str, object], _["candidate"]))[0] != "text"
            or isinstance(items[1], str)
        )
    ),
    # Empty text cannot be dispatched for insertion.
    lambda _: (
        not _["result"]
        or (
            (items := cast(tuple[str, str], _["candidate"]))[0] != "text"
            or bool(items[1])
        )
    ),
    # Control text cannot bypass native editing commands.
    lambda _: (
        not _["result"]
        or (
            (items := cast(tuple[str, str], _["candidate"]))[0] != "text"
            or all(unicodedata.category(c) != "Cc" for c in items[1])
        )
    ),
    # Unpaired surrogates cannot reach the UTF-8 encoder.
    lambda _: (
        not _["result"]
        or (
            (items := cast(tuple[str, str], _["candidate"]))[0] != "text"
            or all(unicodedata.category(c) != "Cs" for c in items[1])
        )
    ),
    # Every nonempty insertable Unicode payload is structurally valid.
    lambda _: (
        _["result"]
        or not (
            isinstance(_["candidate"], tuple)
            and len(items := cast(tuple[object, ...], _["candidate"])) == 2
            and isinstance(items[0], str)
            and items[0] == "text"
            and isinstance(items[1], str)
            and INSERTABLE_TEXT.fullmatch(items[1]) is not None
        )
    ),
    # Ignore routes cannot carry a payload.
    lambda _: (
        not _["result"]
        or (
            (items := cast(tuple[str, object], _["candidate"]))[0] != "ignore"
            or items[1] is None
        )
    ),
    # The exact ignore sentinel is always valid.
    lambda _: (
        _["result"]
        or not (
            isinstance(_["candidate"], tuple)
            and len(items := cast(tuple[object, ...], _["candidate"])) == 2
            and isinstance(items[0], str)
            and items[0] == "ignore"
            and items[1] is None
        )
    ),
)


# Classification performs no widget or clipboard I/O.
@deal.has()
# Arbitrary malformed ordinary route values return False.
@deal.raises()
# ignore sentinel is valid.
@deal.ensure(_VALID_ROUTE_CHECKS[17], message="ignore sentinel is valid")
# ignore payload is absent.
@deal.ensure(_VALID_ROUTE_CHECKS[16], message="ignore payload is absent")
# insertable text is valid.
@deal.ensure(_VALID_ROUTE_CHECKS[15], message="insertable text is valid")
# text payload excludes surrogates.
@deal.ensure(
    _VALID_ROUTE_CHECKS[14], message="text payload excludes surrogates"
)
# text payload excludes controls.
@deal.ensure(_VALID_ROUTE_CHECKS[13], message="text payload excludes controls")
# text payload is nonempty.
@deal.ensure(_VALID_ROUTE_CHECKS[12], message="text payload is nonempty")
# text payload is Unicode.
@deal.ensure(_VALID_ROUTE_CHECKS[11], message="text payload is Unicode")
# allowed native message is valid.
@deal.ensure(
    _VALID_ROUTE_CHECKS[10], message="allowed native message is valid"
)
# native message is allowed.
@deal.ensure(_VALID_ROUTE_CHECKS[9], message="native message is allowed")
# native message is exact integer.
@deal.ensure(_VALID_ROUTE_CHECKS[8], message="native message is exact integer")
# recognized action is valid.
@deal.ensure(_VALID_ROUTE_CHECKS[7], message="recognized action is valid")
# action payload is allowed.
@deal.ensure(_VALID_ROUTE_CHECKS[6], message="action payload is allowed")
# action payload is text.
@deal.ensure(_VALID_ROUTE_CHECKS[5], message="action payload is text")
# route tag is recognized.
@deal.ensure(_VALID_ROUTE_CHECKS[4], message="route tag is recognized")
# route tag is text.
@deal.ensure(_VALID_ROUTE_CHECKS[3], message="route tag is text")
# route arity is two.
@deal.ensure(_VALID_ROUTE_CHECKS[2], message="route arity is two")
# route container is tuple.
@deal.ensure(_VALID_ROUTE_CHECKS[1], message="route container is tuple")
# explicit Boolean route validity.
@deal.ensure(_VALID_ROUTE_CHECKS[0], message="explicit Boolean route validity")
# Validate both shape and the payload that dispatch would consume.
def validate_route(candidate: object) -> bool:
    """Recognize exactly the closed, typed, executable route vocabulary."""
    # Match a two-item tuple with a string tag before checking its payload.
    # The outer tuple check rejects list patterns and other sequences.
    if not isinstance(candidate, tuple):
        return False
    match cast(tuple[object, ...], candidate):
        case (str() as tag, payload):
            match tag:
                case "action":
                    return (
                        isinstance(payload, str) and payload in _ROUTE_ACTIONS
                    )
                case "native":
                    return (
                        is_(type(payload), int)
                        and payload in _ROUTE_NATIVE_MESSAGES
                    )
                case "text":
                    return (
                        isinstance(payload, str)
                        and INSERTABLE_TEXT.fullmatch(payload) is not None
                    )
                case "ignore":
                    return payload is None
                case _:
                    pass
        case _:
            pass
    return False
