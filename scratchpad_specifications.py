# Independent contracted specifications for byte and interval policies.
"""Read-only validation of normalization, interval geometry and edit plans."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from itertools import chain, pairwise
from operator import is_
from typing import TypedDict, cast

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


class _FirstBodySpec(TypedDict):
    """Deal argument namespace for first_body."""

    data: bytes
    candidate: bytes
    result: bool


_FIRST_BODY_CHECKS: tuple[Callable[[_FirstBodySpec], bool], ...] = (
    # Require data to be bytes.
    lambda _: isinstance(cast(object, _["data"]), bytes),
    # Require candidate to be bytes.
    lambda _: isinstance(cast(object, _["candidate"]), bytes),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # Whitespace-only input has no first body to lose.
    lambda _: bool(_["data"].strip(b" \t\r\n")) or _["result"],
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# Whitespace-only input has no first body to lose.
@deal.ensure(
    _FIRST_BODY_CHECKS[3],
    message="whitespace-only input has no first body to lose",
)
# Return an actual Boolean.
@deal.ensure(
    _FIRST_BODY_CHECKS[2],
    message="return an actual boolean",
)
# Require candidate to be bytes.
@deal.pre(
    _FIRST_BODY_CHECKS[1],
    message="require candidate to be bytes",
)
# Require data to be bytes.
@deal.pre(
    _FIRST_BODY_CHECKS[0],
    message="require data to be bytes",
)
# Check that trimming the first line leaves its meaningful byte content intact.
def first_body(data: bytes, candidate: bytes) -> bool:
    """Check first content line, allowing initial indentation removal."""
    lines = content_lines(data)
    return not lines or candidate.split(b"\n")[0].strip(HORIZONTAL) == lines[
        0
    ].strip(HORIZONTAL)


class _LastBodySpec(TypedDict):
    """Deal argument namespace for last_body."""

    data: bytes
    candidate: bytes
    result: bool


_LAST_BODY_CHECKS: tuple[Callable[[_LastBodySpec], bool], ...] = (
    # Require data to be bytes.
    lambda _: isinstance(cast(object, _["data"]), bytes),
    # Require candidate to be bytes.
    lambda _: isinstance(cast(object, _["candidate"]), bytes),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # A single retained line needs no separate last-body check.
    lambda _: len(content_lines(_["data"])) > 1 or _["result"],
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# A single retained line needs no separate last-body check.
@deal.ensure(
    _LAST_BODY_CHECKS[3],
    message="a single retained line needs no separate last-body check",
)
# Return an actual Boolean.
@deal.ensure(
    _LAST_BODY_CHECKS[2],
    message="return an actual boolean",
)
# Require candidate to be bytes.
@deal.pre(
    _LAST_BODY_CHECKS[1],
    message="require candidate to be bytes",
)
# Require data to be bytes.
@deal.pre(
    _LAST_BODY_CHECKS[0],
    message="require data to be bytes",
)
# Compare the trailing content line without accepting lost leading indentation.
def last_body(data: bytes, candidate: bytes) -> bool:
    """Check the final content line without altering its indentation."""
    lines = content_lines(data)
    return len(lines) < 2 or candidate.split(b"\n")[-1].rstrip(
        HORIZONTAL
    ) == lines[-1].rstrip(HORIZONTAL)


class _MiddleBodiesSpec(TypedDict):
    """Deal argument namespace for middle_bodies."""

    data: bytes
    candidate: bytes
    result: bool


_MIDDLE_BODIES_CHECKS: tuple[Callable[[_MiddleBodiesSpec], bool], ...] = (
    # Require data to be bytes.
    lambda _: isinstance(cast(object, _["data"]), bytes),
    # Require candidate to be bytes.
    lambda _: isinstance(cast(object, _["candidate"]), bytes),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # No input or output interior means matching interiors.
    lambda _: (
        len(content_lines(_["data"])) > 2
        or len(_["candidate"].split(b"\n")) > 2
        or _["result"]
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# No input or output interior means matching interiors.
@deal.ensure(
    _MIDDLE_BODIES_CHECKS[3],
    message="no input or output interior means matching interiors",
)
# Return an actual Boolean.
@deal.ensure(
    _MIDDLE_BODIES_CHECKS[2],
    message="return an actual boolean",
)
# Require candidate to be bytes.
@deal.pre(
    _MIDDLE_BODIES_CHECKS[1],
    message="require candidate to be bytes",
)
# Require data to be bytes.
@deal.pre(
    _MIDDLE_BODIES_CHECKS[0],
    message="require data to be bytes",
)
# Check preservation of intermediate lines while allowing horizontal edge
# trims.
def middle_bodies(data: bytes, candidate: bytes) -> bool:
    """Preserve intermediate content after horizontal trimming."""
    # Only horizontal trimming is allowed here, not indentation or blank
    # removal.
    return [
        line.rstrip(HORIZONTAL) for line in candidate.split(b"\n")[1:-1]
    ] == [line.rstrip(HORIZONTAL) for line in content_lines(data)[1:-1]]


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
    """Typed checks for active."""

    p_01: Callable[[object, object], bool]
    p_02: Callable[[object, object], bool]
    p_03: Callable[[Ranges, bool], bool]
    p_04: Callable[[Ranges, bool, list[Range]], bool]
    p_05: Callable[[Ranges, bool, list[Range]], bool]
    p_06: Callable[[Ranges, bool, list[Range]], bool]


_ACTIVE_CHECKS: _ActiveChecks = {
    # Range snapshot is reusable.
    "p_01": lambda ranges, keep_empty: isinstance(ranges, (list, tuple)),
    # Caret retention is Boolean.
    "p_02": lambda ranges, keep_empty: isinstance(keep_empty, bool),
    # Input consists of integer endpoint pairs.
    "p_03": lambda ranges, keep_empty: pairs(ranges) and integers(ranges),
    # One output for each retained input range.
    "p_04": lambda ranges, keep_empty, result: (
        len(result) == sum(keep_empty or a != b for a, b in ranges)
    ),
    # Retained pairs are oriented forward.
    "p_05": lambda ranges, keep_empty, result: all(a <= b for a, b in result),
    # Discarded carets cannot remain in output.
    "p_06": lambda ranges, keep_empty, result: (
        keep_empty or all(a != b for a, b in result)
    ),
}


# Declare the expected exception types for this input domain.
@deal.raises()
# Declare the allowed effects of this adapter.
@deal.has()
# Input consists of integer endpoint pairs.
@deal.pre(
    _ACTIVE_CHECKS["p_03"], message="input consists of integer endpoint pairs"
)
# Caret retention is Boolean.
@deal.pre(_ACTIVE_CHECKS["p_02"], message="caret retention is Boolean")
# Range snapshot is reusable.
@deal.pre(_ACTIVE_CHECKS["p_01"], message="range snapshot is reusable")
# Discarded carets cannot remain in output.
@deal.ensure(
    _ACTIVE_CHECKS["p_06"], message="discarded carets cannot remain in output"
)
# Retained pairs are oriented forward.
@deal.ensure(
    _ACTIVE_CHECKS["p_05"], message="retained pairs are oriented forward"
)
# One output for each retained input range.
@deal.ensure(
    _ACTIVE_CHECKS["p_04"], message="one output for each retained input range"
)
# Compose an oriented input list using the explicit empty-caret policy.
def active(ranges: Ranges, keep_empty: bool) -> list[Range]:
    """Orient retained intervals without changing endpoints."""
    return [(min(a, b), max(a, b)) for a, b in ranges if keep_empty or a != b]
