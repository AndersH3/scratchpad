# Independent geometry and edit-plan specifications with direct Deal contracts.
"""Verify coverage, disjointness and intermediate selected byte segments."""

from bisect import bisect_right
from collections.abc import Callable
from itertools import accumulate, islice, pairwise
from operator import is_
from typing import TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_geometry import Ranges, TypingPlan
from scratchpad_specifications import active, range_check


class _ContainsInputsSpec(TypedDict):
    """Deal argument namespace for contains_inputs."""

    ranges: Ranges
    keep_empty: bool
    candidate: Ranges
    result: bool


_CONTAINS_INPUTS_CHECKS: tuple[Callable[[_ContainsInputsSpec], bool], ...] = (
    # Require a reusable ranges snapshot.
    lambda _: isinstance(cast(object, _["ranges"]), (list, tuple)),
    # Require pair-shaped ranges entries.
    lambda _: range_check(_["ranges"], "pairs"),
    # Require integer ranges endpoints.
    lambda _: range_check(_["ranges"], "integers"),
    # Require a reusable candidate snapshot.
    lambda _: isinstance(cast(object, _["candidate"]), (list, tuple)),
    # Require pair-shaped candidate entries.
    lambda _: range_check(_["candidate"], "pairs"),
    # Require integer candidate endpoints.
    lambda _: range_check(_["candidate"], "integers"),
    # Require keep_empty to be bool.
    lambda _: isinstance(cast(object, _["keep_empty"]), bool),
    # Require forward candidate intervals.
    lambda _: all(a <= b for a, b in _["candidate"]),
    # Require separated candidate intervals.
    lambda _: range_check(_["candidate"], "separate"),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # No retained sources are always contained.
    lambda _: (
        any(a != b or _["keep_empty"] for a, b in _["ranges"]) or _["result"]
    ),
    # A missing candidate cannot contain retained sources.
    lambda _: (
        bool(_["candidate"])
        or not any(a != b or _["keep_empty"] for a, b in _["ranges"])
        or not _["result"]
    ),
    # A positive answer covers each retained source.
    lambda _: (
        not _["result"]
        or all(
            any(c <= min(a, b) <= max(a, b) <= d for c, d in _["candidate"])
            for a, b in _["ranges"]
            if a != b or _["keep_empty"]
        )
    ),
    # A negative answer identifies an uncovered source.
    lambda _: (
        _["result"]
        or any(
            not any(
                c <= min(a, b) <= max(a, b) <= d for c, d in _["candidate"]
            )
            for a, b in _["ranges"]
            if a != b or _["keep_empty"]
        )
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# A negative answer identifies an uncovered source.
@deal.ensure(
    _CONTAINS_INPUTS_CHECKS[13],
    message="a negative answer identifies an uncovered source",
)
# A positive answer covers each retained source.
@deal.ensure(
    _CONTAINS_INPUTS_CHECKS[12],
    message="a positive answer covers each retained source",
)
# A missing candidate cannot contain retained sources.
@deal.ensure(
    _CONTAINS_INPUTS_CHECKS[11],
    message="a missing candidate cannot contain retained sources",
)
# No retained sources are always contained.
@deal.ensure(
    _CONTAINS_INPUTS_CHECKS[10],
    message="no retained sources are always contained",
)
# Return an actual Boolean.
@deal.ensure(
    _CONTAINS_INPUTS_CHECKS[9],
    message="return an actual boolean",
)
# Require separated candidate intervals.
@deal.pre(
    _CONTAINS_INPUTS_CHECKS[8],
    message="require separated candidate intervals",
)
# Require forward candidate intervals.
@deal.pre(
    _CONTAINS_INPUTS_CHECKS[7],
    message="require forward candidate intervals",
)
# Require keep_empty to be bool.
@deal.pre(
    _CONTAINS_INPUTS_CHECKS[6],
    message="require keep_empty to be bool",
)
# Require integer candidate endpoints.
@deal.pre(
    _CONTAINS_INPUTS_CHECKS[5],
    message="require integer candidate endpoints",
)
# Require pair-shaped candidate entries.
@deal.pre(
    _CONTAINS_INPUTS_CHECKS[4],
    message="require pair-shaped candidate entries",
)
# Require a reusable candidate snapshot.
@deal.pre(
    _CONTAINS_INPUTS_CHECKS[3],
    message="require a reusable candidate snapshot",
)
# Require integer ranges endpoints.
@deal.pre(
    _CONTAINS_INPUTS_CHECKS[2],
    message="require integer ranges endpoints",
)
# Require pair-shaped ranges entries.
@deal.pre(
    _CONTAINS_INPUTS_CHECKS[1],
    message="require pair-shaped ranges entries",
)
# Require a reusable ranges snapshot.
@deal.pre(
    _CONTAINS_INPUTS_CHECKS[0],
    message="require a reusable ranges snapshot",
)
# Search sorted output starts to verify that no retained source bytes are lost.
def contains_inputs(
    ranges: Ranges, keep_empty: bool, candidate: Ranges
) -> bool:
    """Binary search avoids checking every output interval for each source."""
    starts = [start for start, _ in candidate]
    for start, end in active(ranges, keep_empty):
        index = bisect_right(starts, start) - 1
        if index < 0 or candidate[index][1] < end:
            return False
    return True


class _NoFabricatedCoverageSpec(TypedDict):
    """Deal argument namespace for no_fabricated_coverage."""

    ranges: Ranges
    keep_empty: bool
    candidate: Ranges
    result: bool


_NO_FABRICATED_COVERAGE_CHECKS: tuple[
    Callable[[_NoFabricatedCoverageSpec], bool], ...
] = (
    # Require a reusable ranges snapshot.
    lambda _: isinstance(cast(object, _["ranges"]), (list, tuple)),
    # Require pair-shaped ranges entries.
    lambda _: range_check(_["ranges"], "pairs"),
    # Require integer ranges endpoints.
    lambda _: range_check(_["ranges"], "integers"),
    # Require a reusable candidate snapshot.
    lambda _: isinstance(cast(object, _["candidate"]), (list, tuple)),
    # Require pair-shaped candidate entries.
    lambda _: range_check(_["candidate"], "pairs"),
    # Require integer candidate endpoints.
    lambda _: range_check(_["candidate"], "integers"),
    # Require keep_empty to be bool.
    lambda _: isinstance(cast(object, _["keep_empty"]), bool),
    # Require forward candidate intervals.
    lambda _: all(a <= b for a, b in _["candidate"]),
    # Require separated candidate intervals.
    lambda _: range_check(_["candidate"], "separate"),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # Zero-measure source and candidate have equal coverage.
    lambda _: (
        any(a != b for a, b in _["ranges"])
        or any(a != b for a, b in _["candidate"])
        or _["result"]
    ),
    # Positive source with no positive candidate is unequal.
    lambda _: (
        not any(a != b for a, b in _["ranges"])
        or any(a != b for a, b in _["candidate"])
        or not _["result"]
    ),
    # Positive candidate with no positive source is unequal.
    lambda _: (
        not any(a != b for a, b in _["candidate"])
        or any(a != b for a, b in _["ranges"])
        or not _["result"]
    ),
    # Matching measure cannot exceed sum of source lengths.
    lambda _: (
        not _["result"]
        or sum(b - a for a, b in _["candidate"])
        <= sum(abs(b - a) for a, b in _["ranges"])
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# Matching measure cannot exceed sum of source lengths.
@deal.ensure(
    _NO_FABRICATED_COVERAGE_CHECKS[13],
    message="matching measure cannot exceed sum of source lengths",
)
# Positive candidate with no positive source is unequal.
@deal.ensure(
    _NO_FABRICATED_COVERAGE_CHECKS[12],
    message="positive candidate with no positive source is unequal",
)
# Positive source with no positive candidate is unequal.
@deal.ensure(
    _NO_FABRICATED_COVERAGE_CHECKS[11],
    message="positive source with no positive candidate is unequal",
)
# Zero-measure source and candidate have equal coverage.
@deal.ensure(
    _NO_FABRICATED_COVERAGE_CHECKS[10],
    message="zero-measure source and candidate have equal coverage",
)
# Return an actual Boolean.
@deal.ensure(
    _NO_FABRICATED_COVERAGE_CHECKS[9],
    message="return an actual boolean",
)
# Require separated candidate intervals.
@deal.pre(
    _NO_FABRICATED_COVERAGE_CHECKS[8],
    message="require separated candidate intervals",
)
# Require forward candidate intervals.
@deal.pre(
    _NO_FABRICATED_COVERAGE_CHECKS[7],
    message="require forward candidate intervals",
)
# Require keep_empty to be bool.
@deal.pre(
    _NO_FABRICATED_COVERAGE_CHECKS[6],
    message="require keep_empty to be bool",
)
# Require integer candidate endpoints.
@deal.pre(
    _NO_FABRICATED_COVERAGE_CHECKS[5],
    message="require integer candidate endpoints",
)
# Require pair-shaped candidate entries.
@deal.pre(
    _NO_FABRICATED_COVERAGE_CHECKS[4],
    message="require pair-shaped candidate entries",
)
# Require a reusable candidate snapshot.
@deal.pre(
    _NO_FABRICATED_COVERAGE_CHECKS[3],
    message="require a reusable candidate snapshot",
)
# Require integer ranges endpoints.
@deal.pre(
    _NO_FABRICATED_COVERAGE_CHECKS[2],
    message="require integer ranges endpoints",
)
# Require pair-shaped ranges entries.
@deal.pre(
    _NO_FABRICATED_COVERAGE_CHECKS[1],
    message="require pair-shaped ranges entries",
)
# Require a reusable ranges snapshot.
@deal.pre(
    _NO_FABRICATED_COVERAGE_CHECKS[0],
    message="require a reusable ranges snapshot",
)
# Measure the union by an independent event sweep to detect extra coverage.
def no_fabricated_coverage(
    ranges: Ranges, keep_empty: bool, candidate: Ranges
) -> bool:
    """An event sweep measures true union length independently of the merger.

    With containment and strict separation already required, equal measure
    forbids filling an unselected gap. Empty intervals have zero measure and
    are handled by separate endpoint/evidence checks.
    """
    events = sorted(
        (pos, delta)
        for start, end in active(ranges, keep_empty)
        if start != end
        for pos, delta in ((start, 1), (end, -1))
    )
    depth = total = previous = 0
    for pos, delta in events:
        if depth > 0:
            total += pos - previous
        depth += delta
        previous = pos
    return total == sum(end - start for start, end in candidate)


class _DisjointSpec(TypedDict):
    """Deal argument namespace for disjoint."""

    left: Ranges
    right: Ranges
    result: bool


_DISJOINT_CHECKS: tuple[Callable[[_DisjointSpec], bool], ...] = (
    # Require a reusable left snapshot.
    lambda _: isinstance(cast(object, _["left"]), (list, tuple)),
    # Require pair-shaped left entries.
    lambda _: range_check(_["left"], "pairs"),
    # Require integer left endpoints.
    lambda _: range_check(_["left"], "integers"),
    # Require a reusable right snapshot.
    lambda _: isinstance(cast(object, _["right"]), (list, tuple)),
    # Require pair-shaped right entries.
    lambda _: range_check(_["right"], "pairs"),
    # Require integer right endpoints.
    lambda _: range_check(_["right"], "integers"),
    # Require forward left intervals.
    lambda _: all(a <= b for a, b in _["left"]),
    # Require forward right intervals.
    lambda _: all(a <= b for a, b in _["right"]),
    # Require separated left intervals.
    lambda _: range_check(_["left"], "separate"),
    # Require separated right intervals.
    lambda _: range_check(_["right"], "separate"),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # No left intervals implies no intersection.
    lambda _: bool(_["left"]) or _["result"],
    # No right intervals implies no intersection.
    lambda _: bool(_["right"]) or _["result"],
    # A positive answer excludes pairwise overlap.
    lambda _: (
        not _["result"]
        or all(b <= c or d <= a for a, b in _["left"] for c, d in _["right"])
    ),
    # A negative answer identifies a conflicting pair.
    lambda _: (
        _["result"]
        or any(a < d and c < b for a, b in _["left"] for c, d in _["right"])
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# A negative answer identifies a conflicting pair.
@deal.ensure(
    _DISJOINT_CHECKS[14],
    message="a negative answer identifies a conflicting pair",
)
# A positive answer excludes pairwise overlap.
@deal.ensure(
    _DISJOINT_CHECKS[13],
    message="a positive answer excludes pairwise overlap",
)
# No right intervals implies no intersection.
@deal.ensure(
    _DISJOINT_CHECKS[12],
    message="no right intervals implies no intersection",
)
# No left intervals implies no intersection.
@deal.ensure(
    _DISJOINT_CHECKS[11],
    message="no left intervals implies no intersection",
)
# Return an actual Boolean.
@deal.ensure(
    _DISJOINT_CHECKS[10],
    message="return an actual boolean",
)
# Require separated right intervals.
@deal.pre(
    _DISJOINT_CHECKS[9],
    message="require separated right intervals",
)
# Require separated left intervals.
@deal.pre(
    _DISJOINT_CHECKS[8],
    message="require separated left intervals",
)
# Require forward right intervals.
@deal.pre(
    _DISJOINT_CHECKS[7],
    message="require forward right intervals",
)
# Require forward left intervals.
@deal.pre(
    _DISJOINT_CHECKS[6],
    message="require forward left intervals",
)
# Require integer right endpoints.
@deal.pre(
    _DISJOINT_CHECKS[5],
    message="require integer right endpoints",
)
# Require pair-shaped right entries.
@deal.pre(
    _DISJOINT_CHECKS[4],
    message="require pair-shaped right entries",
)
# Require a reusable right snapshot.
@deal.pre(
    _DISJOINT_CHECKS[3],
    message="require a reusable right snapshot",
)
# Require integer left endpoints.
@deal.pre(
    _DISJOINT_CHECKS[2],
    message="require integer left endpoints",
)
# Require pair-shaped left entries.
@deal.pre(
    _DISJOINT_CHECKS[1],
    message="require pair-shaped left entries",
)
# Require a reusable left snapshot.
@deal.pre(
    _DISJOINT_CHECKS[0],
    message="require a reusable left snapshot",
)
# Walk canonical streams together to detect overlaps without a Cartesian
# comparison.
def disjoint(left: Ranges, right: Ranges) -> bool:
    """Check overlaps in linear time by walking two sorted interval streams."""
    i = j = 0
    while i < len(left) and j < len(right):
        a, b = left[i]
        c, d = right[j]
        if a < d and c < b:
            return False
        if b <= d:
            i += 1
        else:
            j += 1
    return True


class _CaretsInDocumentSpec(TypedDict):
    """Deal argument namespace for carets_in_document."""

    ranges: Ranges
    size: int
    length: int
    candidate: TypingPlan
    result: bool


_CARETS_IN_DOCUMENT_CHECKS: tuple[
    Callable[[_CaretsInDocumentSpec], bool], ...
] = (
    # Require a reusable ranges snapshot.
    lambda _: isinstance(cast(object, _["ranges"]), (list, tuple)),
    # Require pair-shaped ranges entries.
    lambda _: range_check(_["ranges"], "pairs"),
    # Require integer ranges endpoints.
    lambda _: range_check(_["ranges"], "integers"),
    # Require forward ranges intervals.
    lambda _: all(a <= b for a, b in _["ranges"]),
    # Require a built-in integer size.
    lambda _: is_(type(_["size"]), int),
    # Require nonnegative size.
    lambda _: _["size"] >= 0,
    # Require a built-in integer length.
    lambda _: is_(type(_["length"]), int),
    # Require nonnegative length.
    lambda _: _["length"] >= 0,
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # No candidate caret means no out-of-bounds caret.
    lambda _: bool(_["candidate"].carets) or _["result"],
    # A negative position cannot be inside the document.
    lambda _: (
        all(a >= 0 for a, _b in _["candidate"].carets) or not _["result"]
    ),
    # Candidate supplies a typed edit plan.
    lambda _: isinstance(cast(object, _["candidate"]), TypingPlan),
    # Candidate positions are endpoint pairs.
    lambda _: range_check(_["candidate"].carets, "pairs"),
    # Candidate endpoints are exact integers.
    lambda _: range_check(_["candidate"].carets, "integers"),
    # Positions beyond predicted extent must fail.
    lambda _: (
        not _["result"]
        or all(
            a
            <= _["length"]
            + sum(_["size"] - (end - start) for start, end in _["ranges"])
            for a, _b in _["candidate"].carets
        )
    ),
)


# Candidate supplies a typed edit plan.
@deal.pre(
    _CARETS_IN_DOCUMENT_CHECKS[11],
    message="candidate supplies a typed edit plan",
)
# Candidate positions are endpoint pairs.
@deal.pre(
    _CARETS_IN_DOCUMENT_CHECKS[12],
    message="candidate positions are endpoint pairs",
)
# Candidate endpoints are exact integers.
@deal.pre(
    _CARETS_IN_DOCUMENT_CHECKS[13],
    message="candidate endpoints are exact integers",
)
# Positions beyond predicted extent must fail.
@deal.ensure(
    _CARETS_IN_DOCUMENT_CHECKS[14],
    message="positions beyond predicted extent must fail",
)
# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# A negative position cannot be inside the document.
@deal.ensure(
    _CARETS_IN_DOCUMENT_CHECKS[10],
    message="a negative position cannot be inside the document",
)
# No candidate caret means no out-of-bounds caret.
@deal.ensure(
    _CARETS_IN_DOCUMENT_CHECKS[9],
    message="no candidate caret means no out-of-bounds caret",
)
# Return an actual Boolean.
@deal.ensure(
    _CARETS_IN_DOCUMENT_CHECKS[8],
    message="return an actual boolean",
)
# Require nonnegative length.
@deal.pre(
    _CARETS_IN_DOCUMENT_CHECKS[7],
    message="require nonnegative length",
)
# Require a built-in integer length.
@deal.pre(
    _CARETS_IN_DOCUMENT_CHECKS[6],
    message="require a built-in integer length",
)
# Require nonnegative size.
@deal.pre(
    _CARETS_IN_DOCUMENT_CHECKS[5],
    message="require nonnegative size",
)
# Require a built-in integer size.
@deal.pre(
    _CARETS_IN_DOCUMENT_CHECKS[4],
    message="require a built-in integer size",
)
# Require forward ranges intervals.
@deal.pre(
    _CARETS_IN_DOCUMENT_CHECKS[3],
    message="require forward ranges intervals",
)
# Require integer ranges endpoints.
@deal.pre(
    _CARETS_IN_DOCUMENT_CHECKS[2],
    message="require integer ranges endpoints",
)
# Require pair-shaped ranges entries.
@deal.pre(
    _CARETS_IN_DOCUMENT_CHECKS[1],
    message="require pair-shaped ranges entries",
)
# Require a reusable ranges snapshot.
@deal.pre(
    _CARETS_IN_DOCUMENT_CHECKS[0],
    message="require a reusable ranges snapshot",
)
# Check every planned caret against the document extent after replacement.
def carets_in_document(
    ranges: Ranges, size: int, length: int, candidate: TypingPlan
) -> bool:
    """Check final caret coordinates against the new document size."""
    new_length = length + sum(size - (end - start) for start, end in ranges)
    return all(0 <= a <= new_length for a, _ in candidate.carets)


class _MiddleSegmentsSpec(TypedDict):
    """Deal argument namespace for middle_segments."""

    data: bytes
    ranges: Ranges
    candidate: bytes
    result: bool


_MIDDLE_SEGMENTS_CHECKS: tuple[Callable[[_MiddleSegmentsSpec], bool], ...] = (
    # Require data to be bytes.
    lambda _: isinstance(cast(object, _["data"]), bytes),
    # Require candidate to be bytes.
    lambda _: isinstance(cast(object, _["candidate"]), bytes),
    # Require a reusable ranges snapshot.
    lambda _: isinstance(cast(object, _["ranges"]), (list, tuple)),
    # Require pair-shaped ranges entries.
    lambda _: range_check(_["ranges"], "pairs"),
    # Require integer ranges endpoints.
    lambda _: range_check(_["ranges"], "integers"),
    # Require forward ranges intervals.
    lambda _: all(a <= b for a, b in _["ranges"]),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # Fewer than three segments have no middle segment.
    lambda _: len(_["ranges"]) > 2 or _["result"],
    # An empty middle segment alone cannot disagree.
    lambda _: (
        len(_["ranges"]) != 3
        or _["ranges"][1][0] != _["ranges"][1][1]
        or _["result"]
    ),
    # Source slice starts cannot precede document.
    lambda _: all(a >= 0 for a, _b in _["ranges"]),
    # Source slice ends cannot exceed document.
    lambda _: all(b <= len(_["data"]) for _a, b in _["ranges"]),
    # Accepted middle bytes preserve concatenated slice.
    lambda _: (
        not _["result"]
        or _["candidate"][
            _["ranges"][0][1] - _["ranges"][0][0]: sum(
                b - a for a, b in _["ranges"][:-1]
            )
        ]
        == b"".join(_["data"][a:b] for a, b in _["ranges"][1:-1])
        if len(_["ranges"]) > 2
        else True
    ),
    # Matching concatenated middle bytes are accepted.
    lambda _: (
        len(_["ranges"]) <= 2
        or _["result"]
        or _["candidate"][
            _["ranges"][0][1] - _["ranges"][0][0]: sum(
                b - a for a, b in _["ranges"][:-1]
            )
        ]
        != b"".join(_["data"][a:b] for a, b in _["ranges"][1:-1])
    ),
)


# Source slice starts cannot precede document.
@deal.pre(
    _MIDDLE_SEGMENTS_CHECKS[9],
    message="source slice starts cannot precede document",
)
# Source slice ends cannot exceed document.
@deal.pre(
    _MIDDLE_SEGMENTS_CHECKS[10],
    message="source slice ends cannot exceed document",
)
# Accepted middle bytes preserve concatenated slice.
@deal.ensure(
    _MIDDLE_SEGMENTS_CHECKS[11],
    message="accepted middle bytes preserve concatenated slice",
)
# Matching concatenated middle bytes are accepted.
@deal.ensure(
    _MIDDLE_SEGMENTS_CHECKS[12],
    message="matching concatenated middle bytes are accepted",
)
# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# An empty middle segment alone cannot disagree.
@deal.ensure(
    _MIDDLE_SEGMENTS_CHECKS[8],
    message="an empty middle segment alone cannot disagree",
)
# Fewer than three segments have no middle segment.
@deal.ensure(
    _MIDDLE_SEGMENTS_CHECKS[7],
    message="fewer than three segments have no middle segment",
)
# Return an actual Boolean.
@deal.ensure(
    _MIDDLE_SEGMENTS_CHECKS[6],
    message="return an actual boolean",
)
# Require forward ranges intervals.
@deal.pre(
    _MIDDLE_SEGMENTS_CHECKS[5],
    message="require forward ranges intervals",
)
# Require integer ranges endpoints.
@deal.pre(
    _MIDDLE_SEGMENTS_CHECKS[4],
    message="require integer ranges endpoints",
)
# Require pair-shaped ranges entries.
@deal.pre(
    _MIDDLE_SEGMENTS_CHECKS[3],
    message="require pair-shaped ranges entries",
)
# Require a reusable ranges snapshot.
@deal.pre(
    _MIDDLE_SEGMENTS_CHECKS[2],
    message="require a reusable ranges snapshot",
)
# Require candidate to be bytes.
@deal.pre(
    _MIDDLE_SEGMENTS_CHECKS[1],
    message="require candidate to be bytes",
)
# Require data to be bytes.
@deal.pre(
    _MIDDLE_SEGMENTS_CHECKS[0],
    message="require data to be bytes",
)
# Compare interior output segments with their source slices independently.
def middle_segments(data: bytes, ranges: Ranges, candidate: bytes) -> bool:
    """Check intermediate selected segments against the source bytes."""
    # First and last segments are checked by separate contracts. Use
    # iterator slicing to avoid materializing intermediate range lists.
    stop = max(1, len(ranges) - 1)
    offsets = accumulate((b - a for a, b in ranges), initial=0)
    return all(
        candidate[i:j] == data[a:b]
        for (a, b), (i, j) in zip(
            islice(ranges, 1, stop),
            islice(pairwise(offsets), 1, stop),
            strict=True,
        )
    )
