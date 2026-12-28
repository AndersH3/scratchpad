# Contracted byte normalization, interval and edit-planning policies.

"""Pure byte-oriented policies for the scratchpad.

Scintilla uses half-open UTF-8 byte offsets, not Python character indices.
These functions never touch the widget, clipboard or filesystem. Deal checks
the public policy boundaries; the private predicates below are specification
helpers, not a second implementation of the editor.
"""

from collections.abc import Callable, Iterable
from itertools import chain, islice, pairwise
from operator import is_
from typing import TypedDict, cast

# Retain the conventional deal.* decorator spelling for Deal's own
# static checker. The facade delegates directly to the installed library.
import scratchpad_contracts as deal
from scratchpad_geometry import Range, Ranges, TypingPlan
from scratchpad_geometry_contracts import (
    carets_in_document as _carets_in_document,
)
from scratchpad_geometry_contracts import contains_inputs as _contains_inputs
from scratchpad_geometry_contracts import disjoint as _disjoint
from scratchpad_geometry_contracts import middle_segments as _middle_segments
from scratchpad_geometry_contracts import (
    no_fabricated_coverage as _no_fabricated_coverage,
)
from scratchpad_specifications import HORIZONTAL as _HORIZONTAL
from scratchpad_specifications import active as _active
from scratchpad_specifications import body_matches as _body_matches
from scratchpad_specifications import content_lines as _content_lines
from scratchpad_specifications import range_check as _range_check

__all__ = [
    "Range",
    "Ranges",
    "TypingPlan",
    "complement",
    "merge_ranges",
    "normalize",
    "selection_bytes",
    "typing_carets",
    "union_ranges",
]


# Deal attaches stacked decorators bottom-up. Keep shape/type checks closest
# to the function within each block so they run before dependent checks.
class _NormalizePredicates(TypedDict):
    """Typed validators for normalize; each field has its own witness."""

    pre_01: Callable[[object], bool]
    ensure_02: Callable[[bytes, bytes], bool]
    ensure_03: Callable[[bytes, bytes], bool]
    ensure_04: Callable[[bytes, bytes], bool]
    ensure_05: Callable[[bytes, bytes], bool]
    ensure_06: Callable[[bytes, bytes], bool]
    ensure_07: Callable[[bytes, bytes], bool]
    ensure_08: Callable[[bytes, bytes], bool]
    ensure_09: Callable[[bytes, bytes], bool]
    ensure_10: Callable[[bytes, object], bool]


_NORMALIZE_PREDICATES: _NormalizePredicates = {
    # Require a bytes instance, as opposed to a string or arbitrary buffer.
    "pre_01": lambda data: isinstance(data, bytes),
    # If there is an output, count its LF-separated lines against the input
    # content envelope.
    "ensure_02": lambda data, result: (
        not result or len(result.split(b"\n")) == len(_content_lines(data))
    ),
    # If the input has a content line, require a nonempty result.
    "ensure_03": lambda data, result: not _content_lines(data) or bool(result),
    # If the input has no content line, require exactly empty bytes.
    "ensure_04": lambda data, result: (
        bool(_content_lines(data)) or result == b""
    ),
    # Check every output line for a trailing ASCII space or tab.
    "ensure_05": lambda data, result: all(
        not line.endswith((b" ", b"\t")) for line in result.split(b"\n")
    ),
    # Reject an output that begins with an ASCII space or tab.
    "ensure_06": lambda data, result: not result.startswith((b" ", b"\t")),
    # Reject a trailing LF; an empty byte string satisfies this check.
    "ensure_07": lambda data, result: not result.endswith(b"\n"),
    # Reject a leading LF; an empty byte string satisfies this check.
    "ensure_08": lambda data, result: not result.startswith(b"\n"),
    # Check that no carriage-return byte remains in the output.
    "ensure_09": lambda data, result: b"\r" not in result,
    # Require the normalized result to be a bytes instance.
    "ensure_10": lambda data, result: isinstance(result, bytes),
}


_first_body_check: Callable[[bytes, bytes], bool] = (
    # Keep Deal’s result keyword separate from the candidate input.
    lambda data, result: _body_matches(data, candidate=result, zone="first")
)


_last_body_check: Callable[[bytes, bytes], bool] = (
    # Keep Deal’s result keyword separate from the candidate input.
    lambda data, result: _body_matches(data, candidate=result, zone="last")
)


_middle_bodies_check: Callable[[bytes, bytes], bool] = (
    # Keep Deal’s result keyword separate from the candidate input.
    lambda data, result: _body_matches(data, candidate=result, zone="middle")
)


# Accept byte payloads only: offsets and ASCII trimming must match Scintilla.
@deal.pre(
    _NORMALIZE_PREDICATES["pre_01"], message="clipboard payload is bytes"
)
# Declare CPU-only normalization; clipboard ownership stays with the caller.
@deal.has()
# Declare no application exceptions for inputs that satisfy the byte contract.
@deal.raises()
# Keep interior indentation and blank lines so normalization cannot reflow
# text.
@deal.ensure(
    _middle_bodies_check,
    message="interior bodies, indentation and blank lines preserved",
)
# Preserve the last content line's body and leading spaces after edge trimming.
@deal.ensure(
    _last_body_check, message="last line body and indentation preserved"
)
# Allow first-line indentation removal without losing meaningful characters.
@deal.ensure(_first_body_check, message="first line body preserved")
# Keep the number of lines between the first and last content lines.
@deal.ensure(_NORMALIZE_PREDICATES["ensure_02"], message="interior line count")
# Prevent nonblank clipboard data from silently becoming an empty paste.
@deal.ensure(
    _NORMALIZE_PREDICATES["ensure_03"],
    message="nonblank input retains content",
)
# Represent whitespace-only input as empty so paste can safely decline it.
@deal.ensure(
    _NORMALIZE_PREDICATES["ensure_04"], message="blank input becomes empty"
)
# Remove trailing ASCII spaces and tabs rather than changing Unicode
# whitespace.
@deal.ensure(
    _NORMALIZE_PREDICATES["ensure_05"], message="trim horizontal line endings"
)
# Remove initial ASCII indentation as specified, not indentation on every line.
@deal.ensure(
    _NORMALIZE_PREDICATES["ensure_06"], message="trim initial indentation"
)
# Exclude a final LF so no trailing blank line survives the canonical form.
@deal.ensure(_NORMALIZE_PREDICATES["ensure_07"], message="no final blank line")
# Exclude an initial LF so all leading blank lines are removed.
@deal.ensure(
    _NORMALIZE_PREDICATES["ensure_08"], message="no initial blank line"
)
# Canonicalize CR and CRLF to LF for predictable native byte offsets.
@deal.ensure(_NORMALIZE_PREDICATES["ensure_09"], message="LF line endings")
# Return bytes, not decoded text, to retain the native document representation.
@deal.ensure(_NORMALIZE_PREDICATES["ensure_10"], message="byte result")
# Canonicalize bytes before clipboard transfer without decoding or changing
# other text.
def normalize(data: bytes) -> bytes:
    """Canonicalize line endings and only the documented ASCII whitespace."""
    # bytes.splitlines recognizes LF, CR and CRLF without replacing the
    # entire buffer twice. It omits a final empty line, which the canonical
    # edge trim would have removed anyway. The contract uses a separate
    # regex to check the content envelope.
    return b"\n".join(
        line.rstrip(_HORIZONTAL) for line in data.splitlines()
    ).strip(b" \t\n")


class _UnionRangesPredicates(TypedDict):
    """Typed validators for union_ranges; each field has its own witness."""

    pre_01: Callable[[Ranges, object], bool]
    pre_02: Callable[[Ranges, bool], bool]
    pre_03: Callable[[Ranges, bool], bool]
    pre_04: Callable[[Ranges, bool], bool]
    pre_05: Callable[[object, bool], bool]
    ensure_06: Callable[[Ranges, bool, list[Range]], bool]
    ensure_07: Callable[[Ranges, bool, list[Range]], bool]
    ensure_08: Callable[[Ranges, bool, list[Range]], bool]
    ensure_09: Callable[[Ranges, bool, list[Range]], bool]
    ensure_10: Callable[[Ranges, bool, list[Range]], bool]
    ensure_11: Callable[[Ranges, bool, list[Range]], bool]
    ensure_12: Callable[[Ranges, bool, object], bool]


_UNION_RANGES_PREDICATES: _UnionRangesPredicates = {
    # Require keep_empty to be a Boolean rather than an arbitrary truthy value.
    "pre_01": lambda ranges, keep_empty: isinstance(keep_empty, bool),
    # Require every endpoint in the input snapshot to be nonnegative.
    "pre_02": lambda ranges, keep_empty: all(
        pos >= 0 for pair in ranges for pos in pair
    ),
    # Delegate the exact-integer check over all input endpoints.
    "pre_03": lambda ranges, keep_empty: _range_check(ranges, "integers"),
    # Delegate the pair-shape check for every input interval.
    "pre_04": lambda ranges, keep_empty: _range_check(ranges, "pairs"),
    # Accept only a list or tuple so repeated validation is possible.
    "pre_05": lambda ranges, keep_empty: isinstance(ranges, (tuple, list)),
    # Require every output right endpoint in the set of retained input right
    # endpoints.
    "ensure_06": lambda ranges, keep_empty, result: (
        {end for _, end in result}
        <= {end for _, end in _active(ranges, keep_empty)}
    ),
    # Require every output left endpoint in the set of retained input left
    # endpoints.
    "ensure_07": lambda ranges, keep_empty, result: (
        {start for start, _ in result}
        <= {start for start, _ in _active(ranges, keep_empty)}
    ),
    # Check that output components are sorted with strictly positive gaps.
    "ensure_08": lambda ranges, keep_empty, result: _range_check(
        result, "separate"
    ),
    # When keep_empty is false, require all output starts strictly before their
    # ends.
    "ensure_09": lambda ranges, keep_empty, result: (
        keep_empty or all((start < end for start, end in result))
    ),
    # Require start no greater than end in every output component.
    "ensure_10": lambda ranges, keep_empty, result: all(
        (start <= end for start, end in result)
    ),
    # Check pair structure and exact endpoint integer types together.
    "ensure_11": lambda ranges, keep_empty, result: (
        _range_check(result, "pairs") and _range_check(result, "integers")
    ),
    # Require the canonical range result to be a list.
    "ensure_12": lambda ranges, keep_empty, result: isinstance(result, list),
}


_contains_inputs_check: Callable[[Ranges, bool, Ranges], bool] = (
    # Keep Deal’s result keyword separate from the candidate input.
    lambda ranges, keep_empty, result: _contains_inputs(
        ranges, keep_empty, candidate=result
    )
)


_no_fabricated_coverage_check: Callable[[Ranges, bool, Ranges], bool] = (
    # Keep Deal’s result keyword separate from the candidate input.
    lambda ranges, keep_empty, result: _no_fabricated_coverage(
        ranges, keep_empty, candidate=result
    )
)


# Make caret retention a real Boolean choice, not an accidental truthy value.
@deal.pre(
    _UNION_RANGES_PREDICATES["pre_01"], message="explicit empty-caret policy"
)
# Reject negative coordinates before later native range operations.
@deal.pre(_UNION_RANGES_PREDICATES["pre_02"], message="nonnegative offsets")
# Require integer byte offsets; booleans and overloaded integers are unsafe.
@deal.pre(
    _UNION_RANGES_PREDICATES["pre_03"], message="integer byte coordinates"
)
# Check each interval has two coordinates before unpacking its endpoints.
@deal.pre(_UNION_RANGES_PREDICATES["pre_04"], message="pairs of offsets")
# Require a repeatable snapshot because Deal and the merger both traverse it.
@deal.pre(
    _UNION_RANGES_PREDICATES["pre_05"], message="repeatable range snapshot"
)
# Declare that merging does not mutate a widget or perform external I/O.
@deal.has()
# For valid interval snapshots the pure merger declares no exceptions.
@deal.raises()
# Anchor each merged right edge to a retained source edge, not invented bytes.
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_06"],
    message="every component ends at a source end",
)
# Anchor each merged left edge to a retained source edge to prevent expansion.
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_07"],
    message="every component starts at a source start",
)
# Independently reject invented coverage in gaps between selected intervals.
@deal.ensure(
    _no_fabricated_coverage_check, message="no unselected gap introduced"
)
# Require every retained input interval to be covered by an output component.
@deal.ensure(
    _contains_inputs_check, message="every retained input interval covered"
)
# Keep components ordered with positive gaps for unambiguous native editing.
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_08"],
    message="sorted separated components",
)
# When empty carets are excluded, no zero-width component may remain.
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_09"],
    message="exclude empty selections when requested",
)
# Orient each output pair forward even when an input selection was reversed.
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_10"], message="forward orientation"
)
# Keep the pair shape and exact integer offsets required by Scintilla.
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_11"], message="integer interval tuples"
)
# Supply a materialized list that callers can use to configure selections.
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_12"], message="editable range list"
)
# Canonicalize disconnected native selections for later extraction and edits.
def union_ranges(ranges: Ranges, keep_empty: bool) -> list[Range]:
    """Merge touching or overlapping ranges, optionally keeping carets."""
    merged: list[Range] = []
    for start, end in sorted(_active(ranges, keep_empty)):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


class _MergeRangesChecks(TypedDict):
    """Typed checks for merge_ranges."""

    p_01: Callable[[object], bool]
    p_02: Callable[[Iterable[Range], object], bool]
    p_03: Callable[[Iterable[Range], Ranges], bool]
    p_04: Callable[[Iterable[Range], Ranges], bool]
    p_05: Callable[[Iterable[Range], Ranges], bool]
    p_06: Callable[[Iterable[Range], Ranges], bool]
    p_07: Callable[[Iterable[Range], Ranges], bool]


_MERGE_RANGES_CHECKS: _MergeRangesChecks = {
    # Range source is iterable.
    "p_01": lambda ranges: isinstance(ranges, Iterable),
    # Result is an editable list.
    "p_02": lambda ranges, result: isinstance(result, list),
    # Every output interval has two endpoints.
    "p_03": lambda ranges, result: _range_check(result, "pairs"),
    # Output endpoints are exact built-in integers.
    "p_04": lambda ranges, result: _range_check(result, "integers"),
    # Output begins at nonnegative byte offsets.
    "p_05": lambda ranges, result: all(a >= 0 for a, _ in result),
    # Output omits empty or reversed intervals.
    "p_06": lambda ranges, result: all(a < b for a, b in result),
    # Output intervals have positive gaps.
    "p_07": lambda ranges, result: _range_check(result, "separate"),
}


class _MergeSourceArgs(TypedDict):
    """The optional reusable source and merged range result."""

    ranges: Iterable[Range]
    result: Ranges


_MERGE_SOURCE: tuple[Callable[[_MergeSourceArgs], bool], ...] = (
    # Reusable source has pair-shaped intervals.
    lambda _: (
        not isinstance(_["ranges"], (list, tuple))
        or _range_check(_["ranges"], "pairs")
    ),
    # Reusable source uses exact integer offsets.
    lambda _: (
        not isinstance(_["ranges"], (list, tuple))
        or _range_check(_["ranges"], "integers")
    ),
    # Reusable source offsets are nonnegative.
    lambda _: (
        not isinstance(_["ranges"], (list, tuple))
        or all(a >= 0 and b >= 0 for a, b in _["ranges"])
    ),
    # Reusable source selections remain covered.
    lambda _: (
        not isinstance(_["ranges"], (list, tuple))
        or _contains_inputs(_["ranges"], False, _["result"])
    ),
    # Reusable source has no fabricated coverage.
    lambda _: (
        not isinstance(_["ranges"], (list, tuple))
        or _no_fabricated_coverage(_["ranges"], False, _["result"])
    ),
    # Merged start endpoints preserve source evidence.
    lambda _: (
        not isinstance(_["ranges"], (list, tuple))
        or {a for a, _end in _["result"]}
        <= {min(a, b) for a, b in _["ranges"] if a != b}
    ),
    # Merged end endpoints preserve source evidence.
    lambda _: (
        not isinstance(_["ranges"], (list, tuple))
        or {b for _start, b in _["result"]}
        <= {max(a, b) for a, b in _["ranges"] if a != b}
    ),
    # Reusable source is never returned as mutable alias.
    lambda _: _["result"] is not _["ranges"],
)


# Reusable source has pair-shaped intervals.
@deal.pre(
    _MERGE_SOURCE[0], message="reusable source has pair-shaped intervals"
)
# Reusable source uses exact integer offsets.
@deal.pre(
    _MERGE_SOURCE[1], message="reusable source uses exact integer offsets"
)
# Reusable source offsets are nonnegative.
@deal.pre(_MERGE_SOURCE[2], message="reusable source offsets are nonnegative")
# Reusable source selections remain covered.
@deal.ensure(
    _MERGE_SOURCE[3], message="reusable source selections remain covered"
)
# Reusable source has no fabricated coverage.
@deal.ensure(
    _MERGE_SOURCE[4], message="reusable source has no fabricated coverage"
)
# Merged start endpoints preserve source evidence.
@deal.ensure(
    _MERGE_SOURCE[5], message="merged start endpoints preserve source evidence"
)
# Merged end endpoints preserve source evidence.
@deal.ensure(
    _MERGE_SOURCE[6], message="merged end endpoints preserve source evidence"
)
# Reusable source is never returned as mutable alias.
@deal.ensure(
    _MERGE_SOURCE[7],
    message="reusable source is never returned as mutable alias",
)
# Range source is iterable.
@deal.pre(_MERGE_RANGES_CHECKS["p_01"], message="range source is iterable")
# Output intervals have positive gaps.
@deal.ensure(
    _MERGE_RANGES_CHECKS["p_07"], message="output intervals have positive gaps"
)
# Output omits empty or reversed intervals.
@deal.ensure(
    _MERGE_RANGES_CHECKS["p_06"],
    message="output omits empty or reversed intervals",
)
# Output begins at nonnegative byte offsets.
@deal.ensure(
    _MERGE_RANGES_CHECKS["p_05"],
    message="output begins at nonnegative byte offsets",
)
# Output endpoints are exact built-in integers.
@deal.ensure(
    _MERGE_RANGES_CHECKS["p_04"],
    message="output endpoints are exact built-in integers",
)
# Every output interval has two endpoints.
@deal.ensure(
    _MERGE_RANGES_CHECKS["p_03"],
    message="every output interval has two endpoints",
)
# Result is an editable list.
@deal.ensure(
    _MERGE_RANGES_CHECKS["p_02"], message="result is an editable list"
)
# Materialize a one-shot iterable before the contracted reusable-snapshot
# operation.
def merge_ranges(ranges: Iterable[Range]) -> list[Range]:
    """Compatibility adapter: snapshot a possibly one-shot range iterable."""
    return union_ranges(tuple(ranges), False)


class _ComplementPredicates(TypedDict):
    """Typed validators for complement; each field has its own witness."""

    pre_01: Callable[[Ranges, int], bool]
    pre_02: Callable[[Ranges, int], bool]
    pre_03: Callable[[Ranges, int], bool]
    pre_04: Callable[[Ranges, int], bool]
    pre_05: Callable[[Ranges, int], bool]
    pre_06: Callable[[Ranges, int], bool]
    pre_07: Callable[[object, int], bool]
    ensure_08: Callable[[Ranges, int, list[Range]], bool]
    ensure_09: Callable[[Ranges, int, list[Range]], bool]
    ensure_10: Callable[[Ranges, int, list[Range]], bool]
    ensure_11: Callable[[Ranges, int, list[Range]], bool]
    ensure_12: Callable[[Ranges, int, list[Range]], bool]
    ensure_13: Callable[[Ranges, int, object], bool]


_COMPLEMENT_PREDICATES: _ComplementPredicates = {
    # Require the input selection union to have strictly separated sorted
    # intervals.
    "pre_01": lambda ranges, length: _range_check(ranges, "separate"),
    # Require each input pair to describe a positive-width interval within
    # document bounds.
    "pre_02": lambda ranges, length: all(
        (0 <= a < b <= length for a, b in ranges)
    ),
    # Require the document length to be at least zero.
    "pre_03": lambda ranges, length: length >= 0,
    # Delegate the exact built-in integer check for the document extent.
    "pre_04": lambda ranges, length: is_(type(length), int),
    # Delegate the exact integer check over all selected byte endpoints.
    "pre_05": lambda ranges, length: _range_check(ranges, "integers"),
    # Require two coordinates per selected interval before unpacking.
    "pre_06": lambda ranges, length: _range_check(ranges, "pairs"),
    # Accept a list or tuple as the reusable input range snapshot.
    "pre_07": lambda ranges, length: isinstance(ranges, (tuple, list)),
    # Add input and inverse interval widths and require the original document
    # length.
    "ensure_08": lambda ranges, length, result: (
        sum((b - a for a, b in ranges)) + sum((b - a for a, b in result))
        == length
    ),
    # Use the independent disjointness check on the original and inverse
    # intervals.
    "ensure_09": lambda ranges, length, result: _disjoint(ranges, result),
    # Check that inverse components are sorted and strictly separated.
    "ensure_10": lambda ranges, length, result: _range_check(
        result, "separate"
    ),
    # Require nonempty inverse intervals within the original document's bounds.
    "ensure_11": lambda ranges, length, result: all(
        (0 <= a < b <= length for a, b in result)
    ),
    # Check the inverse endpoints' pair shape and exact integer types.
    "ensure_12": lambda ranges, length, result: (
        _range_check(result, "pairs") and _range_check(result, "integers")
    ),
    # Require a materialized list of inverse intervals.
    "ensure_13": lambda ranges, length, result: isinstance(result, list),
}


# Require the existing selection union to be canonical before pairing gaps.
@deal.pre(
    _COMPLEMENT_PREDICATES["pre_01"],
    message="already canonical selection union",
)
# Require each selected range to be nonempty and bounded by the document.
@deal.pre(
    _COMPLEMENT_PREDICATES["pre_02"], message="nonempty ranges inside document"
)
# Disallow negative document extents; an empty document has length zero.
@deal.pre(
    _COMPLEMENT_PREDICATES["pre_03"], message="nonnegative document length"
)
# Reject bool and integer subclasses as native document byte lengths.
@deal.pre(
    _COMPLEMENT_PREDICATES["pre_04"], message="integer document byte length"
)
# Ensure boundary arithmetic uses native-compatible exact integer offsets.
@deal.pre(_COMPLEMENT_PREDICATES["pre_05"], message="integer positions")
# Require two endpoints per selection before computing any gaps.
@deal.pre(_COMPLEMENT_PREDICATES["pre_06"], message="interval pairs")
# Require a reusable snapshot so checking and inversion read the same ranges.
@deal.pre(
    _COMPLEMENT_PREDICATES["pre_07"], message="repeatable selection snapshot"
)
# Declare pure gap calculation, leaving selection mutation to the editor.
@deal.has()
# Declare no application exceptions when the canonical input is valid.
@deal.raises()
# Require original coverage plus inverse coverage to fill the whole document.
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_08"], message="complete document partition"
)
# Reject any overlap with the original selection, independently of total size.
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_09"],
    message="selected and inverted ranges do not overlap",
)
# Keep the inverse ranges ordered and separated for downstream selections.
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_10"], message="canonical gap order"
)
# Never return empty gaps or coordinates outside the document's byte extent.
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_11"],
    message="no empty or out-of-document gaps",
)
# Keep inverse ranges as exact integer endpoint pairs for Scintilla.
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_12"], message="integer interval tuples"
)
# Return a materialized list to the caller that applies native selections.
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_13"], message="mutable interval list"
)
# Pair neighboring selection boundaries to find all unselected document gaps.
def complement(ranges: Ranges, length: int) -> list[Range]:
    """Select exactly the gaps in the canonical union within [0, length)."""
    # Flatten the canonical selections between the two virtual edges.
    # Adjacent boundary pairs alternate gap, selection, gap, selection.
    # Taking every other pair finds gaps without two temporary lists.
    boundaries = chain((0,), chain.from_iterable(ranges), (length,))
    return [
        (a, b) for a, b in islice(pairwise(boundaries), 0, None, 2) if a < b
    ]


class _SelectionBytesPredicates(TypedDict):
    """Typed validators for selection_bytes; each field has its own witness."""

    pre_01: Callable[[bytes, Ranges], bool]
    pre_02: Callable[[bytes, Ranges], bool]
    pre_03: Callable[[bytes, Ranges], bool]
    pre_04: Callable[[bytes, Ranges], bool]
    pre_05: Callable[[bytes, Ranges], bool]
    pre_06: Callable[[bytes, Ranges], bool]
    pre_07: Callable[[bytes, object], bool]
    pre_08: Callable[[object, Ranges], bool]
    ensure_09: Callable[[bytes, Ranges, bytes], bool]
    ensure_10: Callable[[bytes, Ranges, bytes], bool]
    ensure_11: Callable[[bytes, Ranges, bytes], bool]
    ensure_12: Callable[[bytes, Ranges, object], bool]


_SELECTION_BYTES_PREDICATES: _SelectionBytesPredicates = {
    # Check that selected intervals are ordered and strictly separated.
    "pre_01": lambda data, ranges: _range_check(ranges, "separate"),
    # Require every selected end to be at most the source byte length.
    "pre_02": lambda data, ranges: all((b <= len(data) for _, b in ranges)),
    # Require every interval start strictly before its end.
    "pre_03": lambda data, ranges: all((a < b for a, b in ranges)),
    # Require every interval start to be nonnegative.
    "pre_04": lambda data, ranges: all((a >= 0 for a, _ in ranges)),
    # Check all endpoints for exact built-in integer types.
    "pre_05": lambda data, ranges: _range_check(ranges, "integers"),
    # Require an interval pair before evaluating its endpoints.
    "pre_06": lambda data, ranges: _range_check(ranges, "pairs"),
    # Require a reusable list or tuple of selections.
    "pre_07": lambda data, ranges: isinstance(ranges, (list, tuple)),
    # Require the source document to be a bytes instance.
    "pre_08": lambda data, ranges: isinstance(data, bytes),
    # For multiple ranges, compare the final output segment of equal width with
    # its source slice.
    "ensure_09": lambda data, ranges, result: (
        len(ranges) < 2
        or result[-(ranges[-1][1] - ranges[-1][0]):]
        == data[slice(*ranges[-1])]
    ),
    # When ranges exist, compare the output prefix of first-range width with
    # that source slice.
    "ensure_10": lambda data, ranges, result: (
        not ranges
        or result[: ranges[0][1] - ranges[0][0]] == data[slice(*ranges[0])]
    ),
    # Compare result size with the sum of all selected interval widths.
    "ensure_11": lambda data, ranges, result: (
        len(result) == sum((b - a for a, b in ranges))
    ),
    # Require the extracted data to be a bytes instance.
    "ensure_12": lambda data, ranges, result: isinstance(result, bytes),
}


_middle_segments_check: Callable[[bytes, Ranges, bytes], bool] = (
    # Keep Deal’s result keyword separate from the candidate input.
    lambda data, ranges, result: _middle_segments(
        data, ranges, candidate=result
    )
)


# Require canonical order so disconnected selections concatenate predictably.
@deal.pre(
    _SELECTION_BYTES_PREDICATES["pre_01"], message="sorted and separated union"
)
# Reject an end offset beyond the document instead of silently truncating.
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_02"], message="end within document")
# Exclude zero-width selections, which contain no bytes to copy.
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_03"], message="nonempty selections")
# Reject negative offsets so Python slicing cannot count from the end.
@deal.pre(
    _SELECTION_BYTES_PREDICATES["pre_04"], message="no negative indexing"
)
# Require exact integer byte coordinates rather than coercing input values.
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_05"], message="integer offsets")
# Check the shape of every interval before using it as a slice.
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_06"], message="interval pairs")
# Require a repeatable snapshot for validation and ordered extraction.
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_07"], message="repeatable ranges")
# Use the original byte document to avoid Unicode character-index conversions.
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_08"], message="byte document")
# Declare that extraction does not write the clipboard or native document.
@deal.has()
# Declare no application exceptions for a valid snapshot and byte document.
@deal.raises()
# Check intervening segment contents and order, not just the total size.
@deal.ensure(
    _middle_segments_check,
    message="every intermediate selected segment in order",
)
# Independently compare the final segment when more than one was selected.
@deal.ensure(
    _SELECTION_BYTES_PREDICATES["ensure_09"], message="last selected segment"
)
# Compare the leading output bytes with the first selected source segment.
@deal.ensure(
    _SELECTION_BYTES_PREDICATES["ensure_10"], message="first selected segment"
)
# Require the exact aggregate byte count, excluding separators or omissions.
@deal.ensure(
    _SELECTION_BYTES_PREDICATES["ensure_11"],
    message="no separator or omitted bytes",
)
# Return bytes so the caller alone controls clipboard encoding and transfer.
@deal.ensure(_SELECTION_BYTES_PREDICATES["ensure_12"], message="byte output")
# Extract the canonical selection union in document order without inserting
# separators.
def selection_bytes(data: bytes, ranges: Ranges) -> bytes:
    """Concatenate selected ranges in document order without a separator."""
    return b"".join(data[start:end] for start, end in ranges)


class _TypingCaretsPredicates(TypedDict):
    """Typed validators for typing_carets; each field has its own witness."""

    pre_01: Callable[[Ranges, int, int], bool]
    pre_02: Callable[[Ranges, int, int], bool]
    pre_03: Callable[[Ranges, int, int], bool]
    pre_04: Callable[[Ranges, int, int], bool]
    pre_05: Callable[[Ranges, int, int], bool]
    pre_06: Callable[[Ranges, int, int], bool]
    pre_07: Callable[[object, int, int], bool]
    ensure_08: Callable[[Ranges, int, int, TypingPlan], bool]
    ensure_09: Callable[[Ranges, int, int, TypingPlan], bool]
    ensure_10: Callable[[Ranges, int, int, TypingPlan], bool]
    ensure_11: Callable[[Ranges, int, int, TypingPlan], bool]
    ensure_12: Callable[[Ranges, int, int, TypingPlan], bool]
    ensure_13: Callable[[Ranges, int, int, TypingPlan], bool]
    ensure_14: Callable[[Ranges, int, int, object], bool]
    ensure_15: Callable[[Ranges, int, int, TypingPlan], bool]
    ensure_16: Callable[[Ranges, int, int, TypingPlan], bool]


_TYPING_CARETS_PREDICATES: _TypingCaretsPredicates = {
    # Check that coalesced input intervals are sorted and strictly separated.
    "pre_01": lambda ranges, size, length: _range_check(ranges, "separate"),
    # Require all endpoints ordered and bounded, allowing zero-width carets.
    "pre_02": lambda ranges, size, length: all(
        (0 <= a <= b <= length for a, b in ranges)
    ),
    # Require the original length to be an exact integer at least zero.
    "pre_03": lambda ranges, size, length: (
        is_(type(length), int) and length >= 0
    ),
    # Require the insertion size to be an exact integer at least zero.
    "pre_04": lambda ranges, size, length: is_(type(size), int) and size >= 0,
    # Require exact integer input coordinate types.
    "pre_05": lambda ranges, size, length: _range_check(ranges, "integers"),
    # Require every input edit to contain two positions.
    "pre_06": lambda ranges, size, length: _range_check(ranges, "pairs"),
    # Require a list or tuple of input edits for repeatable checking.
    "pre_07": lambda ranges, size, length: isinstance(ranges, (tuple, list)),
    # Compare consecutive planned caret positions to the input gap plus
    # insertion size.
    "ensure_08": lambda ranges, size, length, result: all(
        (
            c[0] - p[0] == right[0] - left[1] + size
            for (left, right), (p, c) in zip(
                pairwise(ranges), pairwise(result.carets), strict=True
            )
        )
    ),
    # When ranges exist, compare the first planned caret to the first start
    # plus insertion size.
    "ensure_09": lambda ranges, size, length, result: (
        not ranges or result.carets[0][0] == ranges[0][0] + size
    ),
    # Require both endpoints of each resulting caret to coincide.
    "ensure_10": lambda ranges, size, length, result: all(
        (a == b for a, b in result.carets)
    ),
    # Require the number of resulting carets to equal the number of edits.
    "ensure_11": lambda ranges, size, length, result: (
        len(result.carets) == len(ranges)
    ),
    # Check pair shape and exact integer types for every resulting caret.
    "ensure_12": lambda ranges, size, length, result: (
        _range_check(result.carets, "pairs")
        and _range_check(result.carets, "integers")
    ),
    # Require the plan's caret collection to be a list.
    "ensure_13": lambda ranges, size, length, result: isinstance(
        cast(object, result.carets), list
    ),
    # Check the returned TypingPlan type before reading its attributes.
    "ensure_14": lambda ranges, size, length, result: isinstance(
        result, TypingPlan
    ),
    # Require the final length to be a built-in int, not an equal float or
    # bool.
    "ensure_15": lambda ranges, size, length, result: is_(
        type(result.final_length), int
    ),
    # Subtract source widths removed and add the insertion size once per edit.
    "ensure_16": lambda ranges, size, length, result: (
        result.final_length
        == length
        - sum(end - start for start, end in ranges)
        + len(ranges) * size
    ),
}


_carets_in_document_check: Callable[[Ranges, int, int, "TypingPlan"], bool] = (
    # Keep Deal’s result keyword separate from the candidate input.
    lambda ranges, size, length, result: _carets_in_document(
        ranges, size, length, candidate=result
    )
)


# Require coalesced edits so overlapping replacements cannot count twice.
@deal.pre(
    _TYPING_CARETS_PREDICATES["pre_01"],
    message="coalesced ranges, including standalone carets",
)
# Allow standalone carets but require every ordered position in bounds.
@deal.pre(
    _TYPING_CARETS_PREDICATES["pre_02"], message="valid oriented positions"
)
# Require a nonnegative exact byte count for the original document.
@deal.pre(
    _TYPING_CARETS_PREDICATES["pre_03"],
    message="nonnegative integer document size",
)
# Require a nonnegative exact byte count for text inserted at each edit.
@deal.pre(
    _TYPING_CARETS_PREDICATES["pre_04"],
    message="nonnegative integer insertion size",
)
# Reject noninteger offsets before computing how replacements shift carets.
@deal.pre(_TYPING_CARETS_PREDICATES["pre_05"], message="integer offsets")
# Validate two endpoints per edit before calculating replacement lengths.
@deal.pre(_TYPING_CARETS_PREDICATES["pre_06"], message="interval pairs")
# Require a reusable snapshot so all validators inspect the same edit plan.
@deal.pre(_TYPING_CARETS_PREDICATES["pre_07"], message="repeatable ranges")
# Declare planning as pure; actual Scintilla operations occur afterwards.
@deal.has()
# Declare no application exceptions for valid ranges and byte lengths.
@deal.raises()
# Check the spacing of consecutive carets against untouched intervening bytes.
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_08"],
    message="each later caret preserves intervening unedited bytes",
)
# Anchor the first resulting caret immediately after its inserted bytes.
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_09"],
    message="first caret follows inserted text",
)
# Reject carets outside the predicted post-edit document bounds.
@deal.ensure(
    _carets_in_document_check, message="carets inside resulting document"
)
# Collapse every edited selection to a caret after its replacement.
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_10"],
    message="collapse selections after typing",
)
# Keep one resulting caret for each coalesced edit, including standalone
# carets.
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_11"], message="one caret per edit"
)
# Require exact coordinate pairs that the native editor can consume.
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_12"], message="integer coordinate pairs"
)
# Expose the caret sequence as the documented materialized list.
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_13"], message="list for Scintilla"
)
# Account independently for all removed and inserted bytes in the final length.
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_16"],
    message="final document length accounts for all replaced bytes",
)
# Reject a float or Boolean even if it compares equal to the expected length.
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_15"],
    message="integer final document length",
)
# Require a TypingPlan before the other validators inspect its attributes.
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_14"], message="typing plan record"
)
# Compute the new document length and caret offsets before native replacements
# occur.
def typing_carets(ranges: Ranges, size: int, length: int) -> TypingPlan:
    """Plan final carets and byte length before right-to-left replacements."""
    # Track the byte-length change before each range. The same total
    # shift predicts the final length after the last native replacement.
    shift = 0
    carets: list[Range] = []
    for start, end in ranges:
        position = start + shift + size
        carets.append((position, position))
        shift += size - (end - start)
    return TypingPlan(carets, length + shift)
