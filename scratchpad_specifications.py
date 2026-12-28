# Independent contracted specifications for byte and interval policies.
"""Read-only validation of normalization, interval geometry and edit plans."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from itertools import chain, pairwise
from operator import is_
from typing import Literal, TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_geometry import Range, Ranges

HORIZONTAL = b" \t"
_LINE_BREAK = re.compile(rb"\r\n|\r|\n")


class _ContentLinesSpec(TypedDict):
    """Deal argument namespace for content_lines."""

    data: bytes
    result: list[bytes]


_CONTENT_LINES_CHECKS: tuple[Callable[[_ContentLinesSpec], bool], ...] = (
    # Require data to be bytes.
    lambda _: isinstance(cast(object, _["data"]), bytes),
    # Return a materialized list.
    lambda _: isinstance(cast(object, _["result"]), list),
    # Retain only byte lines.
    lambda _: all(
        isinstance(cast(object, line), bytes) for line in _["result"]
    ),
    # Keep line separators outside the returned bodies.
    lambda _: all(
        b"\r" not in line and b"\n" not in line for line in _["result"]
    ),
    # Exclude leading blank lines.
    lambda _: not _["result"] or bool(_["result"][0].strip(HORIZONTAL)),
    # Exclude trailing blank lines.
    lambda _: not _["result"] or bool(_["result"][-1].strip(HORIZONTAL)),
    # Only whitespace input may have no content envelope.
    lambda _: bool(_["result"]) == bool(_["data"].strip(b" \t\r\n")),
    # Preserve every byte in the retained envelope.
    lambda _: (
        b"\n".join(_["result"])
        in _["data"].replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    ),
    # First retained line matches source body.
    lambda _: (
        not _["result"]
        or _["result"][0]
        == next(
            (
                line
                for line in _["data"].splitlines()
                if line.strip(HORIZONTAL)
            ),
            b"",
        )
    ),
    # Last retained line matches source body.
    lambda _: (
        not _["result"]
        or _["result"][-1]
        == next(
            (
                line
                for line in reversed(_["data"].splitlines())
                if line.strip(HORIZONTAL)
            ),
            b"",
        )
    ),
    # Retained line count matches nonblank envelope.
    lambda _: (
        len(_["result"])
        == (
            max(indices) - min(indices) + 1
            if (
                indices := [
                    i
                    for i, line in enumerate(_["data"].splitlines())
                    if line.strip(HORIZONTAL)
                ]
            )
            else 0
        )
    ),
    # Interior blank lines retain horizontal bytes.
    lambda _: (
        not _["result"]
        or [line for line in _["result"] if not line.strip(HORIZONTAL)]
        == [
            line
            for line in _["data"].splitlines()[
                next(
                    i
                    for i, line in enumerate(_["data"].splitlines())
                    if line.strip(HORIZONTAL)
                ): len(_["data"].splitlines())
                - next(
                    i
                    for i, line in enumerate(reversed(_["data"].splitlines()))
                    if line.strip(HORIZONTAL)
                )
            ]
            if not line.strip(HORIZONTAL)
        ]
    ),
    # Meaningful lines remain in original order.
    lambda _: (
        [line for line in _["result"] if line.strip(HORIZONTAL)]
        == [line for line in _["data"].splitlines() if line.strip(HORIZONTAL)]
    ),
)


# First retained line matches source body.
@deal.ensure(
    _CONTENT_LINES_CHECKS[8], message="first retained line matches source body"
)
# Last retained line matches source body.
@deal.ensure(
    _CONTENT_LINES_CHECKS[9], message="last retained line matches source body"
)
# Retained line count matches nonblank envelope.
@deal.ensure(
    _CONTENT_LINES_CHECKS[10],
    message="retained line count matches nonblank envelope",
)
# Interior blank lines retain horizontal bytes.
@deal.ensure(
    _CONTENT_LINES_CHECKS[11],
    message="interior blank lines retain horizontal bytes",
)
# Meaningful lines remain in original order.
@deal.ensure(
    _CONTENT_LINES_CHECKS[12],
    message="meaningful lines remain in original order",
)
# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# Preserve every byte in the retained envelope.
@deal.ensure(
    _CONTENT_LINES_CHECKS[7],
    message="preserve every byte in the retained envelope",
)
# Only whitespace input may have no content envelope.
@deal.ensure(
    _CONTENT_LINES_CHECKS[6],
    message="only whitespace input may have no content envelope",
)
# Exclude trailing blank lines.
@deal.ensure(
    _CONTENT_LINES_CHECKS[5],
    message="exclude trailing blank lines",
)
# Exclude leading blank lines.
@deal.ensure(
    _CONTENT_LINES_CHECKS[4],
    message="exclude leading blank lines",
)
# Keep line separators outside the returned bodies.
@deal.ensure(
    _CONTENT_LINES_CHECKS[3],
    message="keep line separators outside the returned bodies",
)
# Retain only byte lines.
@deal.ensure(
    _CONTENT_LINES_CHECKS[2],
    message="retain only byte lines",
)
# Return a materialized list.
@deal.ensure(
    _CONTENT_LINES_CHECKS[1],
    message="return a materialized list",
)
# Require data to be bytes.
@deal.pre(
    _CONTENT_LINES_CHECKS[0],
    message="require data to be bytes",
)
# Identify the retained content envelope independently of the normalizer.
def content_lines(data: bytes) -> list[bytes]:
    """Specification helper: locate the first and last nonblank input lines."""
    lines = _LINE_BREAK.split(data)
    # Find only the two ends of the content envelope, not every nonblank
    # index. Keep the regex-based specification independent of normalize.
    first = next(
        (i for i, line in enumerate(lines) if line.strip(HORIZONTAL)),
        len(lines),
    )
    if first == len(lines):
        return []
    trailing = next(
        i for i, line in enumerate(reversed(lines)) if line.strip(HORIZONTAL)
    )
    return lines[first: len(lines) - trailing]


BodyZone = Literal["first", "last", "middle"]


class _BodyMatchSpec(TypedDict):
    """Arguments and result for the shared line-body comparison."""

    data: bytes
    candidate: bytes
    zone: BodyZone
    result: bool


_BODY_MATCH_CHECKS: tuple[Callable[[_BodyMatchSpec], bool], ...] = (
    # Input content is a byte document.
    lambda _: isinstance(cast(object, _["data"]), bytes),
    # Candidate output is a byte document.
    lambda _: isinstance(cast(object, _["candidate"]), bytes),
    # The three roles have different permitted whitespace transformations.
    lambda _: _["zone"] in ("first", "last", "middle"),
    # The comparison returns a Boolean, not a byte string.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # An empty envelope has no first content body.
    lambda _: (
        _["zone"] != "first" or bool(content_lines(_["data"])) or _["result"]
    ),
    # Existing first bodies with matching meaningful bytes agree.
    lambda _: (
        _["zone"] != "first"
        or not (lines := content_lines(_["data"]))
        or lines[0].strip(HORIZONTAL)
        != _["candidate"].partition(b"\n")[0].strip(HORIZONTAL)
        or _["result"]
    ),
    # A changed first content body cannot agree.
    lambda _: (
        _["zone"] != "first"
        or not (lines := content_lines(_["data"]))
        or lines[0].strip(HORIZONTAL)
        == _["candidate"].partition(b"\n")[0].strip(HORIZONTAL)
        or not _["result"]
    ),
    # A zero- or one-line envelope has no distinct final body.
    lambda _: (
        _["zone"] != "last"
        or len(content_lines(_["data"])) >= 2
        or _["result"]
    ),
    # Equal final body and indentation must agree.
    lambda _: (
        _["zone"] != "last"
        or len(lines := content_lines(_["data"])) < 2
        or lines[-1].rstrip(HORIZONTAL)
        != _["candidate"].rpartition(b"\n")[-1].rstrip(HORIZONTAL)
        or _["result"]
    ),
    # Lost last-line indentation or bytes must disagree.
    lambda _: (
        _["zone"] != "last"
        or len(lines := content_lines(_["data"])) < 2
        or lines[-1].rstrip(HORIZONTAL)
        == _["candidate"].rpartition(b"\n")[-1].rstrip(HORIZONTAL)
        or not _["result"]
    ),
    # Two absent interiors agree.
    lambda _: (
        _["zone"] != "middle"
        or len(content_lines(_["data"])) > 2
        or _["candidate"].count(b"\n") > 1
        or _["result"]
    ),
    # Inserting or deleting an interior line cannot preserve the interior.
    lambda _: (
        _["zone"] != "middle"
        or max(0, len(content_lines(_["data"])) - 2)
        == max(0, _["candidate"].count(b"\n") - 1)
        or not _["result"]
    ),
    # At equal nonzero interior counts, every matching trimmed line agrees.
    lambda _: (
        _["zone"] != "middle"
        or not (lines := content_lines(_["data"])[1:-1])
        or len(lines) != len(parts := _["candidate"].split(b"\n")[1:-1])
        or not all(
            a.rstrip(HORIZONTAL) == b.rstrip(HORIZONTAL)
            for a, b in zip(lines, parts, strict=True)
        )
        or _["result"]
    ),
    # A different corresponding body or indentation cannot agree.
    lambda _: (
        _["zone"] != "middle"
        or all(
            a.rstrip(HORIZONTAL) == b.rstrip(HORIZONTAL)
            for a, b in zip(
                content_lines(_["data"])[1:-1],
                _["candidate"].split(b"\n")[1:-1],
            )
        )
        or not _["result"]
    ),
)


# Read-only byte comparison.
@deal.has()
# Supported zones and byte inputs complete normally.
@deal.raises()
# Changed corresponding interior body disagrees.
@deal.ensure(
    _BODY_MATCH_CHECKS[13],
    message="changed corresponding interior body disagrees",
)
# Matching nonempty interiors agree.
@deal.ensure(
    _BODY_MATCH_CHECKS[12], message="matching nonempty interiors agree"
)
# Different interior counts disagree.
@deal.ensure(
    _BODY_MATCH_CHECKS[11], message="different interior counts disagree"
)
# Empty interiors agree.
@deal.ensure(_BODY_MATCH_CHECKS[10], message="empty interiors agree")
# Changed last body or indentation disagrees.
@deal.ensure(
    _BODY_MATCH_CHECKS[9], message="changed last body or indentation disagrees"
)
# Matching last indentation and bytes agree.
@deal.ensure(
    _BODY_MATCH_CHECKS[8], message="matching last indentation and bytes agree"
)
# No distinct last body agrees.
@deal.ensure(_BODY_MATCH_CHECKS[7], message="no distinct last body agrees")
# Changed first body disagrees.
@deal.ensure(_BODY_MATCH_CHECKS[6], message="changed first body disagrees")
# Matching first meaningful bytes agree.
@deal.ensure(
    _BODY_MATCH_CHECKS[5], message="matching first meaningful bytes agree"
)
# Empty first body agrees.
@deal.ensure(_BODY_MATCH_CHECKS[4], message="empty first body agrees")
# Explicit comparison outcome.
@deal.ensure(_BODY_MATCH_CHECKS[3], message="explicit comparison outcome")
# Reject unrecognized whitespace policies before splitting input.
@deal.pre(_BODY_MATCH_CHECKS[2], message="recognized body zone")
# Candidate must be a byte document.
@deal.pre(_BODY_MATCH_CHECKS[1], message="candidate is bytes")
# Source must be a byte document.
@deal.pre(_BODY_MATCH_CHECKS[0], message="source is bytes")
# Share the source-envelope and candidate splitting across the three roles.
def body_matches(data: bytes, candidate: bytes, zone: BodyZone) -> bool:
    """Compare the specified line bodies, retaining independent edge rules."""
    lines = content_lines(data)
    parts = candidate.split(b"\n")
    if zone == "first":
        return not lines or parts[0].strip(HORIZONTAL) == lines[0].strip(
            HORIZONTAL
        )
    if zone == "last":
        return len(lines) < 2 or parts[-1].rstrip(HORIZONTAL) == lines[
            -1
        ].rstrip(HORIZONTAL)
    return [line.rstrip(HORIZONTAL) for line in parts[1:-1]] == [
        line.rstrip(HORIZONTAL) for line in lines[1:-1]
    ]


class _PairsSpec(TypedDict):
    """Deal argument namespace for pairs."""

    ranges: Iterable[object]
    result: bool


_PAIRS_CHECKS: tuple[Callable[[_PairsSpec], bool], ...] = (
    # Require ranges to be Iterable.
    lambda _: isinstance(cast(object, _["ranges"]), Iterable),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # An empty reusable snapshot has no malformed entry.
    lambda _: (
        not isinstance(_["ranges"], (tuple, list))
        or bool(_["ranges"])
        or _["result"]
    ),
    # Reject a reusable snapshot with a non-tuple entry.
    lambda _: (
        not isinstance(_["ranges"], (tuple, list))
        or all(isinstance(pair, tuple) for pair in _["ranges"])
        or not _["result"]
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Reject a reusable snapshot with a non-tuple entry.
@deal.ensure(
    _PAIRS_CHECKS[3],
    message="reject a reusable snapshot with a non-tuple entry",
)
# An empty reusable snapshot has no malformed entry.
@deal.ensure(
    _PAIRS_CHECKS[2],
    message="an empty reusable snapshot has no malformed entry",
)
# Return an actual Boolean.
@deal.ensure(
    _PAIRS_CHECKS[1],
    message="return an actual boolean",
)
# Require ranges to be Iterable.
@deal.pre(
    _PAIRS_CHECKS[0],
    message="require ranges to be iterable",
)
# Check interval shape before dependent validators unpack coordinates.
def pairs(ranges: Iterable[object]) -> bool:
    """Check pair shape before coordinate arithmetic."""
    # A native tuple can contain any object until the coordinate checks
    # run; only its arity is tested here.
    return all(
        isinstance(pair, tuple) and len(cast(tuple[object, ...], pair)) == 2
        for pair in ranges
    )


class _IntegersSpec(TypedDict):
    """Deal argument namespace for integers."""

    ranges: Ranges
    result: bool


_INTEGERS_CHECKS: tuple[Callable[[_IntegersSpec], bool], ...] = (
    # Require a reusable ranges snapshot.
    lambda _: isinstance(cast(object, _["ranges"]), (list, tuple)),
    # Require pair-shaped ranges entries.
    lambda _: pairs(_["ranges"]),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # A malformed numeric coordinate must fail.
    lambda _: (
        all(is_(type(x), int) for pair in _["ranges"] for x in pair)
        or not _["result"]
    ),
    # An empty snapshot contains no invalid coordinates.
    lambda _: bool(_["ranges"]) or _["result"],
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# An empty snapshot contains no invalid coordinates.
@deal.ensure(
    _INTEGERS_CHECKS[4],
    message="an empty snapshot contains no invalid coordinates",
)
# A malformed numeric coordinate must fail.
@deal.ensure(
    _INTEGERS_CHECKS[3],
    message="a malformed numeric coordinate must fail",
)
# Return an actual Boolean.
@deal.ensure(
    _INTEGERS_CHECKS[2],
    message="return an actual boolean",
)
# Require pair-shaped ranges entries.
@deal.pre(
    _INTEGERS_CHECKS[1],
    message="require pair-shaped ranges entries",
)
# Require a reusable ranges snapshot.
@deal.pre(
    _INTEGERS_CHECKS[0],
    message="require a reusable ranges snapshot",
)
# Check all endpoints without coercing malformed coordinates to integers.
def integers(ranges: Ranges) -> bool:
    """Require exact integer offsets, excluding booleans and subclasses."""
    # bool is a subclass of int, but it is not a valid byte coordinate.
    return all(is_(type(value), int) for value in chain.from_iterable(ranges))


class _SeparateSpec(TypedDict):
    """Deal argument namespace for separate."""

    ranges: Ranges
    result: bool


_SEPARATE_CHECKS: tuple[Callable[[_SeparateSpec], bool], ...] = (
    # Require a reusable ranges snapshot.
    lambda _: isinstance(cast(object, _["ranges"]), (list, tuple)),
    # Require pair-shaped ranges entries.
    lambda _: pairs(_["ranges"]),
    # Require integer ranges endpoints.
    lambda _: integers(_["ranges"]),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # A single interval or no intervals cannot touch a neighbor.
    lambda _: len(_["ranges"]) > 1 or _["result"],
    # Touching neighbors cannot be separate.
    lambda _: (
        all(a[1] != b[0] for a, b in pairwise(_["ranges"])) or not _["result"]
    ),
    # Overlapping neighbors cannot be separate.
    lambda _: (
        all(a[1] <= b[0] for a, b in pairwise(_["ranges"])) or not _["result"]
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# Overlapping neighbors cannot be separate.
@deal.ensure(
    _SEPARATE_CHECKS[6],
    message="overlapping neighbors cannot be separate",
)
# Touching neighbors cannot be separate.
@deal.ensure(
    _SEPARATE_CHECKS[5],
    message="touching neighbors cannot be separate",
)
# A single interval or no intervals cannot touch a neighbor.
@deal.ensure(
    _SEPARATE_CHECKS[4],
    message="a single interval or no intervals cannot touch a neighbor",
)
# Return an actual Boolean.
@deal.ensure(
    _SEPARATE_CHECKS[3],
    message="return an actual boolean",
)
# Require integer ranges endpoints.
@deal.pre(
    _SEPARATE_CHECKS[2],
    message="require integer ranges endpoints",
)
# Require pair-shaped ranges entries.
@deal.pre(
    _SEPARATE_CHECKS[1],
    message="require pair-shaped ranges entries",
)
# Require a reusable ranges snapshot.
@deal.pre(
    _SEPARATE_CHECKS[0],
    message="require a reusable ranges snapshot",
)
# Require strictly positive gaps for canonical sorted interval components.
def separate(ranges: Ranges) -> bool:
    """Canonical intervals have a positive gap; touching ranges must merge."""
    return all(left[1] < right[0] for left, right in pairwise(ranges))


class _ActiveChecks(TypedDict):
    """Arguments and exact result of oriented range preparation."""

    ranges: Ranges
    keep_empty: bool
    result: list[Range]


_ACTIVE_CHECKS: tuple[Callable[[_ActiveChecks], bool], ...] = (
    # Range snapshot must be reusable for verification.
    lambda _: isinstance(cast(object, _["ranges"]), (list, tuple)),
    # Caret retention is an explicit flag.
    lambda _: isinstance(cast(object, _["keep_empty"]), bool),
    # Every input interval has two endpoints before arithmetic.
    lambda _: pairs(_["ranges"]),
    # Input offsets are exact integers, not booleans.
    lambda _: integers(_["ranges"]),
    # Return a newly materialized mutable list.
    lambda _: isinstance(cast(object, _["result"]), list),
    # Result cannot alias a mutable input list.
    lambda _: _["result"] is not _["ranges"],
    # Every retained interval has two endpoints.
    lambda _: pairs(_["result"]),
    # Retained coordinate type is preserved.
    lambda _: integers(_["result"]),
    # One output for each retained input pair.
    lambda _: (
        len(_["result"])
        == sum(_["keep_empty"] or a != b for a, b in _["ranges"])
    ),
    # Orient all retained intervals forward.
    lambda _: all(a <= b for a, b in _["result"]),
    # Discarded carets cannot remain in output.
    lambda _: _["keep_empty"] or all(a != b for a, b in _["result"]),
    # Preserve the lower endpoint of every retained pair in input order.
    lambda _: (
        [start for start, _end in _["result"]]
        == [
            min(a, b)
            for a, b in _["ranges"]
            if _["keep_empty"] or a != b
        ]
    ),
    # Preserve the upper endpoint of every retained pair in input order.
    lambda _: (
        [end for _start, end in _["result"]]
        == [
            max(b, a)
            for a, b in _["ranges"]
            if _["keep_empty"] or a != b
        ]
    ),
)


# The transformation is pure and accepts every valid pair snapshot.
@deal.has()
# No application exception is permitted for valid coordinates.
@deal.raises()
# Ordered upper endpoints preserved.
@deal.ensure(_ACTIVE_CHECKS[12], message="ordered upper endpoints preserved")
# Ordered lower endpoints preserved.
@deal.ensure(_ACTIVE_CHECKS[11], message="ordered lower endpoints preserved")
# Discarded carets cannot remain in output.
@deal.ensure(
    _ACTIVE_CHECKS[10], message="discarded carets cannot remain in output"
)
# Retained pairs are oriented forward.
@deal.ensure(_ACTIVE_CHECKS[9], message="retained pairs are oriented forward")
# One output for each retained input range.
@deal.ensure(
    _ACTIVE_CHECKS[8], message="one output for each retained input range"
)
# Output offsets are exact integers.
@deal.ensure(_ACTIVE_CHECKS[7], message="output offsets are exact integers")
# Output intervals have two endpoints.
@deal.ensure(_ACTIVE_CHECKS[6], message="output intervals have two endpoints")
# Output does not alias source.
@deal.ensure(_ACTIVE_CHECKS[5], message="output does not alias source")
# Output is a mutable list.
@deal.ensure(_ACTIVE_CHECKS[4], message="output is a mutable list")
# Input offsets are exact integers.
@deal.pre(_ACTIVE_CHECKS[3], message="input offsets are exact integers")
# Input intervals have two endpoints.
@deal.pre(_ACTIVE_CHECKS[2], message="input intervals have two endpoints")
# Caret retention is boolean.
@deal.pre(_ACTIVE_CHECKS[1], message="caret retention is boolean")
# Range snapshot is reusable.
@deal.pre(_ACTIVE_CHECKS[0], message="range snapshot is reusable")
# Compose an oriented input list using the explicit empty-caret policy.
def active(ranges: Ranges, keep_empty: bool) -> list[Range]:
    """Orient retained intervals without changing endpoints."""
    return [(min(a, b), max(a, b)) for a, b in ranges if keep_empty or a != b]
