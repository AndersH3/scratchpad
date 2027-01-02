# Reject repeated decoded member names at the analyzer JSON boundary.
"""Preserve the complete ordered sequence of JSON object members."""

from collections.abc import Callable
from operator import is_
from typing import TypedDict, cast

import scratchpad_contracts as deal


class _MemberSpec(TypedDict):
    """Source pairs supplied by the decoder and the reconstructed object."""

    pairs: list[tuple[str, object]]
    result: dict[str, object]


_MEMBER_CHECKS: tuple[Callable[[_MemberSpec], bool], ...] = (
    # A decoder object consists of a reusable ordered list of pairs.
    lambda _: isinstance(cast(object, _["pairs"]), list),
    # Each member must be an actual tuple, not a text or mutable sequence.
    lambda _: all(isinstance(cast(object, pair), tuple)
                  for pair in _["pairs"]),
    # Every pair must have exactly a name and a value.
    lambda _: all(len(cast(tuple[object, ...], pair)) == 2
                  for pair in _["pairs"]),
    # Decoded names are text, including escaped Unicode characters.
    lambda _: all(isinstance(cast(object, name), str)
                  for name, _value in _["pairs"]),
    # Member values must belong to the decoder's JSON value domain.
    lambda _: all(type(value) in (dict, list, str, int, float, bool,
                                  type(None))
                  for _name, value in _["pairs"]),
    # Return an ordinary mapping rather than a sequence or custom object.
    lambda _: is_(type(_["result"]), dict),
    # Every source member has its own slot in the reconstructed mapping.
    lambda _: len(_["result"]) == len(_["pairs"]),
    # No source name may be absent.
    lambda _: all(name in _["result"] for name, _value in _["pairs"]),
    # No new name may be introduced by the reconstruction.
    lambda _: set(_["result"]) <= {name for name, _value in _["pairs"]},
    # Member order follows the original decoded order, not sorted order.
    lambda _: tuple(_["result"]) == tuple(
        name for name, _value in _["pairs"]
    ),
    # Preserve each already-decoded value by identity, including nested data.
    lambda _: all(_["result"].get(name) is value
                  for name, value in _["pairs"]),
    # A successful object cannot contain repeated names in the source pairs.
    lambda _: len({name for name, _value in _["pairs"]}) == len(_["pairs"]),
    # ValueError is reserved for an ambiguous member sequence.
    lambda _: len({name for name, _value in _["pairs"]}) < len(_["pairs"]),
)


# Object reconstruction requires no file reads, network or external state.
@deal.has()
# Duplicate member names are the data-dependent rejection condition.
@deal.raises(ValueError)
# The exception must correspond to repeated decoded member names.
@deal.reason(ValueError, _MEMBER_CHECKS[12], message="repeated source name")
# No successful object can originate from duplicate members.
@deal.ensure(_MEMBER_CHECKS[11], message="unique source names")
# Preserve each original value object.
@deal.ensure(_MEMBER_CHECKS[10], message="original member values")
# Preserve source insertion order.
@deal.ensure(_MEMBER_CHECKS[9], message="source member order")
# Prohibit fabricated names.
@deal.ensure(_MEMBER_CHECKS[8], message="no fabricated member")
# Prohibit missing names.
@deal.ensure(_MEMBER_CHECKS[7], message="every source member retained")
# Keep one slot per original member.
@deal.ensure(_MEMBER_CHECKS[6], message="exact member count")
# Return the ordinary mapping expected by downstream report readers.
@deal.ensure(_MEMBER_CHECKS[5], message="plain JSON object")
# Values are standard JSON decoder outputs.
@deal.pre(_MEMBER_CHECKS[4], message="JSON member value domain")
# Object member names must be decoded strings.
@deal.pre(_MEMBER_CHECKS[3], message="textual member names")
# Each pair has exactly two elements.
@deal.pre(_MEMBER_CHECKS[2], message="name and value pair")
# The decoder supplies tuples.
@deal.pre(_MEMBER_CHECKS[1], message="tuple members")
# The source maintains a reusable ordered list.
@deal.pre(_MEMBER_CHECKS[0], message="ordered member list")
# Reconcile the length before a last-wins dictionary can erase evidence.
def unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject repeated names, even when their values or escapes differ."""
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON object member name")
    return result
