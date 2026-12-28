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


# Shape, integer and ordering checks share one policy over endpoint pairs.
RangeCheck = Literal["pairs", "integers", "separate"]


class _RangeCheckSpec(TypedDict):
    """Model the requested level of interval validation."""

    ranges: Iterable[object]
    check: RangeCheck
    result: bool


_RANGE_CHECKS: tuple[Callable[[_RangeCheckSpec], bool], ...] = (
    # Every mode takes iterable input.
    lambda _: isinstance(cast(object, _["ranges"]), Iterable),
    # Only the three meaningful validation levels are supported.
    lambda _: _["check"] in ("pairs", "integers", "separate"),
    # Numeric and ordering modes require a repeatable snapshot.
    lambda _: _["check"] == "pairs"
    or isinstance(_["ranges"], (list, tuple)),
    # Return an explicit decision rather than a range or count.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # Empty reusable snapshots satisfy all three validation levels.
    lambda _: not isinstance(_["ranges"], (list, tuple))
    or bool(_["ranges"]) or _["result"],
    # A reusable snapshot containing a non-tuple entry must fail.
    lambda _: not isinstance(_["ranges"], (list, tuple))
    or all(isinstance(pair, tuple) for pair in _["ranges"])
    or not _["result"],
    # A tuple with the wrong number of endpoints cannot be approved.
    lambda _: not isinstance(_["ranges"], (list, tuple))
    or all(
        not isinstance(pair, tuple) or len(cast(tuple[object, ...], pair)) == 2
        for pair in _["ranges"]
    ) or not _["result"],
    # Shape mode accepts all two-item tuples, regardless of coordinate types.
    lambda _: _["check"] != "pairs"
    or not isinstance(_["ranges"], (list, tuple))
    or not all(
        isinstance(pair, tuple) and len(cast(tuple[object, ...], pair)) == 2
        for pair in _["ranges"]
    ) or _["result"],
    # A positive numeric result must contain exact built-in integer starts.
    lambda _: _["check"] == "pairs" or not _["result"]
    or all(is_(type(a), int) for a, _ in cast(Ranges, _["ranges"])),
    # A positive numeric result must contain exact built-in integer ends.
    lambda _: _["check"] == "pairs" or not _["result"]
    or all(is_(type(b), int) for _, b in cast(Ranges, _["ranges"])),
    # Integer mode accepts all exact integer pairs, irrespective of direction.
    lambda _: _["check"] != "integers" or _["result"]
    or not all(
        isinstance(pair, tuple)
        and len(items := cast(tuple[object, ...], pair)) == 2
        and all(is_(type(item), int) for item in items)
        for pair in _["ranges"]
    ),
    # Separation mode rejects touching adjacent intervals.
    lambda _: _["check"] != "separate" or not _["result"]
    or all(a[1] != b[0] for a, b in pairwise(cast(Ranges, _["ranges"]))),
    # Separation mode rejects overlap between adjacent intervals.
    lambda _: _["check"] != "separate" or not _["result"]
    or all(a[1] <= b[0] for a, b in pairwise(cast(Ranges, _["ranges"]))),
    # A well-formed exact-integer snapshot with positive gaps must pass.
    lambda _: _["check"] != "separate" or _["result"]
    or not all(
        isinstance(pair, tuple)
        and len(items := cast(tuple[object, ...], pair)) == 2
        and all(is_(type(item), int) for item in items)
        for pair in _["ranges"]
    )
    or not all(a[1] < b[0] for a, b in pairwise(cast(Ranges, _["ranges"]))),
)


# Pure validation does not mutate or perform I/O.
@deal.has()
# Positive gaps in well-formed numeric input must pass.
@deal.ensure(_RANGE_CHECKS[13], message="positive gaps pass separation")
# Overlapping adjacent components fail the separation check.
@deal.ensure(_RANGE_CHECKS[12], message="overlapping neighbors fail")
# Touching adjacent components fail the separation check.
@deal.ensure(_RANGE_CHECKS[11], message="touching neighbors fail")
# Valid integer pairs must pass numeric-only checks.
@deal.ensure(_RANGE_CHECKS[10], message="exact integer pair snapshot passes")
# Endpoints on the right must be exact integers in numeric modes.
@deal.ensure(_RANGE_CHECKS[9], message="numeric ends are exact integers")
# Endpoints on the left must be exact integers in numeric modes.
@deal.ensure(_RANGE_CHECKS[8], message="numeric starts are exact integers")
# Shape-only checks do not reject nonnumeric endpoint values.
@deal.ensure(_RANGE_CHECKS[7], message="all two-item tuples pass shape check")
# A malformed tuple length cannot pass any level.
@deal.ensure(_RANGE_CHECKS[6], message="incorrect pair arity fails")
# A malformed entry container cannot pass any level.
@deal.ensure(_RANGE_CHECKS[5], message="non-tuple range entry fails")
# The empty reusable snapshot satisfies every mode.
@deal.ensure(_RANGE_CHECKS[4], message="empty snapshot passes")
# Results are actual Boolean decisions.
@deal.ensure(_RANGE_CHECKS[3], message="explicit Boolean range validity")
# Only shape-only validation may consume a one-shot iterator.
@deal.pre(_RANGE_CHECKS[2], message="numeric modes require reusable snapshot")
# Reject unsupported validation modes.
@deal.pre(_RANGE_CHECKS[1], message="recognized interval validation level")
# All validation modes accept iterable inputs.
@deal.pre(_RANGE_CHECKS[0], message="range input is iterable")
# Validate shape before unpacking, then only the requested numeric policy.
def range_check(ranges: Iterable[object], check: RangeCheck) -> bool:
    """Check tuple shape, exact numeric endpoints or strict adjacent gaps.

    Numeric levels include structural validity; they return False for
    malformed endpoint pairs. Shape-only checks may consume generators.
    The gap check intentionally does not constrain an individual interval's
    orientation or document bounds: the caller checks those separately.
    """
    if not all(
        isinstance(pair, tuple) and len(cast(tuple[object, ...], pair)) == 2
        for pair in ranges
    ):
        return False
    if check == "pairs":
        return True
    pairs = cast(Ranges, ranges)
    if not all(is_(type(x), int) for x in chain.from_iterable(pairs)):
        return False
    return check == "integers" or all(
        a[1] < b[0] for a, b in pairwise(pairs)
    )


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
    lambda _: range_check(_["ranges"], "pairs"),
    # Input offsets are exact integers, not booleans.
    lambda _: range_check(_["ranges"], "integers"),
    # Return a newly materialized mutable list.
    lambda _: isinstance(cast(object, _["result"]), list),
    # Result cannot alias a mutable input list.
    lambda _: _["result"] is not _["ranges"],
    # Every retained interval has two endpoints.
    lambda _: range_check(_["result"], "pairs"),
    # Retained coordinate type is preserved.
    lambda _: range_check(_["result"], "integers"),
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
