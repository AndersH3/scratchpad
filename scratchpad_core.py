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
# Fixed-order immutable predicate table; each slot retains its signature.
_NORMALIZE_PREDICATES: tuple[
    Callable[[object], bool],
    Callable[[bytes, bytes], bool],
    Callable[[bytes, bytes], bool],
    Callable[[bytes, bytes], bool],
    Callable[[bytes, bytes], bool],
    Callable[[bytes, bytes], bool],
    Callable[[bytes, bytes], bool],
    Callable[[bytes, bytes], bool],
    Callable[[bytes, bytes], bool],
    Callable[[bytes, object], bool],
] = (
    # Require a bytes instance, as opposed to a string or arbitrary buffer.
    lambda data: isinstance(data, bytes),
    # If there is an output, count its LF-separated lines against the input
    # content envelope.
    lambda data, result: (
        not result or len(result.split(b"\n")) == len(_content_lines(data))
    ),
    # If the input has a content line, require a nonempty result.
    lambda data, result: not _content_lines(data) or bool(result),
    # If the input has no content line, require exactly empty bytes.
    lambda data, result: (
        bool(_content_lines(data)) or result == b""
    ),
    # Check every output line for a trailing ASCII space or tab.
    lambda data, result: all(
        not line.endswith((b" ", b"\t")) for line in result.split(b"\n")
    ),
    # Reject an output that begins with an ASCII space or tab.
    lambda data, result: not result.startswith((b" ", b"\t")),
    # Reject a trailing LF; an empty byte string satisfies this check.
    lambda data, result: not result.endswith(b"\n"),
    # Reject a leading LF; an empty byte string satisfies this check.
    lambda data, result: not result.startswith(b"\n"),
    # Check that no carriage-return byte remains in the output.
    lambda data, result: b"\r" not in result,
    # Require the normalized result to be a bytes instance.
    lambda data, result: isinstance(result, bytes),
)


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
    _NORMALIZE_PREDICATES[0], message="clipboard payload is bytes"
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
@deal.ensure(_NORMALIZE_PREDICATES[1], message="interior line count")
# Prevent nonblank clipboard data from silently becoming an empty paste.
@deal.ensure(
    _NORMALIZE_PREDICATES[2],
    message="nonblank input retains content",
)
# Represent whitespace-only input as empty so paste can safely decline it.
@deal.ensure(
    _NORMALIZE_PREDICATES[3], message="blank input becomes empty"
)
# Remove trailing ASCII spaces and tabs rather than changing Unicode
# whitespace.
@deal.ensure(
    _NORMALIZE_PREDICATES[4], message="trim horizontal line endings"
)
# Remove initial ASCII indentation as specified, not indentation on every line.
@deal.ensure(
    _NORMALIZE_PREDICATES[5], message="trim initial indentation"
)
# Exclude a final LF so no trailing blank line survives the canonical form.
@deal.ensure(_NORMALIZE_PREDICATES[6], message="no final blank line")
# Exclude an initial LF so all leading blank lines are removed.
@deal.ensure(
    _NORMALIZE_PREDICATES[7], message="no initial blank line"
)
# Canonicalize CR and CRLF to LF for predictable native byte offsets.
@deal.ensure(_NORMALIZE_PREDICATES[8], message="LF line endings")
# Return bytes, not decoded text, to retain the native document representation.
@deal.ensure(_NORMALIZE_PREDICATES[9], message="byte result")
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


# Fixed-order immutable predicate table; each slot retains its signature.
_UNION_RANGES_PREDICATES: tuple[
    Callable[[Ranges, object], bool],
    Callable[[Ranges, bool], bool],
    Callable[[Ranges, bool], bool],
    Callable[[Ranges, bool], bool],
    Callable[[object, bool], bool],
    Callable[[Ranges, bool, list[Range]], bool],
    Callable[[Ranges, bool, list[Range]], bool],
    Callable[[Ranges, bool, list[Range]], bool],
    Callable[[Ranges, bool, list[Range]], bool],
    Callable[[Ranges, bool, list[Range]], bool],
    Callable[[Ranges, bool, list[Range]], bool],
    Callable[[Ranges, bool, object], bool],
] = (
    # Require keep_empty to be a Boolean rather than an arbitrary truthy value.
    lambda ranges, keep_empty: isinstance(keep_empty, bool),
    # Require every endpoint in the input snapshot to be nonnegative.
    lambda ranges, keep_empty: all(
        pos >= 0 for pair in ranges for pos in pair
    ),
    # Delegate the exact-integer check over all input endpoints.
    lambda ranges, keep_empty: _range_check(ranges, "integers"),
    # Delegate the pair-shape check for every input interval.
    lambda ranges, keep_empty: _range_check(ranges, "pairs"),
    # Accept only a list or tuple so repeated validation is possible.
    lambda ranges, keep_empty: isinstance(ranges, (tuple, list)),
    # Require every output right endpoint in the set of retained input right
    # endpoints.
    lambda ranges, keep_empty, result: (
        {end for _, end in result}
        <= {end for _, end in _active(ranges, keep_empty)}
    ),
    # Require every output left endpoint in the set of retained input left
    # endpoints.
    lambda ranges, keep_empty, result: (
        {start for start, _ in result}
        <= {start for start, _ in _active(ranges, keep_empty)}
    ),
    # Check that output components are sorted with strictly positive gaps.
    lambda ranges, keep_empty, result: _range_check(
        result, "separate"
    ),
    # When keep_empty is false, require all output starts strictly before their
    # ends.
    lambda ranges, keep_empty, result: (
        keep_empty or all((start < end for start, end in result))
    ),
    # Require start no greater than end in every output component.
    lambda ranges, keep_empty, result: all(
        (start <= end for start, end in result)
    ),
    # Check pair structure and exact endpoint integer types together.
    lambda ranges, keep_empty, result: (
        _range_check(result, "pairs") and _range_check(result, "integers")
    ),
    # Require the canonical range result to be a list.
    lambda ranges, keep_empty, result: isinstance(result, list),
)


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
    _UNION_RANGES_PREDICATES[0], message="explicit empty-caret policy"
)
# Reject negative coordinates before later native range operations.
@deal.pre(_UNION_RANGES_PREDICATES[1], message="nonnegative offsets")
# Require integer byte offsets; booleans and overloaded integers are unsafe.
@deal.pre(
    _UNION_RANGES_PREDICATES[2], message="integer byte coordinates"
)
# Check each interval has two coordinates before unpacking its endpoints.
@deal.pre(_UNION_RANGES_PREDICATES[3], message="pairs of offsets")
# Require a repeatable snapshot because Deal and the merger both traverse it.
@deal.pre(
    _UNION_RANGES_PREDICATES[4], message="repeatable range snapshot"
)
# Declare that merging does not mutate a widget or perform external I/O.
@deal.has()
# For valid interval snapshots the pure merger declares no exceptions.
@deal.raises()
# Anchor each merged right edge to a retained source edge, not invented bytes.
@deal.ensure(
    _UNION_RANGES_PREDICATES[5],
    message="every component ends at a source end",
)
# Anchor each merged left edge to a retained source edge to prevent expansion.
@deal.ensure(
    _UNION_RANGES_PREDICATES[6],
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
    _UNION_RANGES_PREDICATES[7],
    message="sorted separated components",
)
# When empty carets are excluded, no zero-width component may remain.
@deal.ensure(
    _UNION_RANGES_PREDICATES[8],
    message="exclude empty selections when requested",
)
# Orient each output pair forward even when an input selection was reversed.
@deal.ensure(
    _UNION_RANGES_PREDICATES[9], message="forward orientation"
)
# Keep the pair shape and exact integer offsets required by Scintilla.
@deal.ensure(
    _UNION_RANGES_PREDICATES[10], message="integer interval tuples"
)
# Supply a materialized list that callers can use to configure selections.
@deal.ensure(
    _UNION_RANGES_PREDICATES[11], message="editable range list"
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


# Fixed-order immutable predicate table; each slot retains its signature.
_MERGE_RANGES_CHECKS: tuple[
    Callable[[object], bool],
    Callable[[Iterable[Range], object], bool],
    Callable[[Iterable[Range], Ranges], bool],
    Callable[[Iterable[Range], Ranges], bool],
    Callable[[Iterable[Range], Ranges], bool],
    Callable[[Iterable[Range], Ranges], bool],
    Callable[[Iterable[Range], Ranges], bool],
] = (
    # Range source is iterable.
    lambda ranges: isinstance(ranges, Iterable),
    # Result is an editable list.
    lambda ranges, result: isinstance(result, list),
    # Every output interval has two endpoints.
    lambda ranges, result: _range_check(result, "pairs"),
    # Output endpoints are exact built-in integers.
    lambda ranges, result: _range_check(result, "integers"),
    # Output begins at nonnegative byte offsets.
    lambda ranges, result: all(a >= 0 for a, _ in result),
    # Output omits empty or reversed intervals.
    lambda ranges, result: all(a < b for a, b in result),
    # Output intervals have positive gaps.
    lambda ranges, result: _range_check(result, "separate"),
)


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
@deal.pre(_MERGE_RANGES_CHECKS[0], message="range source is iterable")
# Output intervals have positive gaps.
@deal.ensure(
    _MERGE_RANGES_CHECKS[6], message="output intervals have positive gaps"
)
# Output omits empty or reversed intervals.
@deal.ensure(
    _MERGE_RANGES_CHECKS[5],
    message="output omits empty or reversed intervals",
)
# Output begins at nonnegative byte offsets.
@deal.ensure(
    _MERGE_RANGES_CHECKS[4],
    message="output begins at nonnegative byte offsets",
)
# Output endpoints are exact built-in integers.
@deal.ensure(
    _MERGE_RANGES_CHECKS[3],
    message="output endpoints are exact built-in integers",
)
# Every output interval has two endpoints.
@deal.ensure(
    _MERGE_RANGES_CHECKS[2],
    message="every output interval has two endpoints",
)
# Result is an editable list.
@deal.ensure(
    _MERGE_RANGES_CHECKS[1], message="result is an editable list"
)
# Materialize a one-shot iterable before the contracted reusable-snapshot
# operation.
def merge_ranges(ranges: Iterable[Range]) -> list[Range]:
    """Compatibility adapter: snapshot a possibly one-shot range iterable."""
    return union_ranges(tuple(ranges), False)


# Fixed-order immutable predicate table; each slot retains its signature.
_COMPLEMENT_PREDICATES: tuple[
    Callable[[Ranges, int], bool],
    Callable[[Ranges, int], bool],
    Callable[[Ranges, int], bool],
    Callable[[Ranges, int], bool],
    Callable[[Ranges, int], bool],
    Callable[[Ranges, int], bool],
    Callable[[object, int], bool],
    Callable[[Ranges, int, list[Range]], bool],
    Callable[[Ranges, int, list[Range]], bool],
    Callable[[Ranges, int, list[Range]], bool],
    Callable[[Ranges, int, list[Range]], bool],
    Callable[[Ranges, int, list[Range]], bool],
    Callable[[Ranges, int, object], bool],
] = (
    # Require the input selection union to have strictly separated sorted
    # intervals.
    lambda ranges, length: _range_check(ranges, "separate"),
    # Require each input pair to describe a positive-width interval within
    # document bounds.
    lambda ranges, length: all(
        (0 <= a < b <= length for a, b in ranges)
    ),
    # Require the document length to be at least zero.
    lambda ranges, length: length >= 0,
    # Delegate the exact built-in integer check for the document extent.
    lambda ranges, length: is_(type(length), int),
    # Delegate the exact integer check over all selected byte endpoints.
    lambda ranges, length: _range_check(ranges, "integers"),
    # Require two coordinates per selected interval before unpacking.
    lambda ranges, length: _range_check(ranges, "pairs"),
    # Accept a list or tuple as the reusable input range snapshot.
    lambda ranges, length: isinstance(ranges, (tuple, list)),
    # Add input and inverse interval widths and require the original document
    # length.
    lambda ranges, length, result: (
        sum((b - a for a, b in ranges)) + sum((b - a for a, b in result))
        == length
    ),
    # Use the independent disjointness check on the original and inverse
    # intervals.
    lambda ranges, length, result: _disjoint(ranges, result),
    # Check that inverse components are sorted and strictly separated.
    lambda ranges, length, result: _range_check(
        result, "separate"
    ),
    # Require nonempty inverse intervals within the original document's bounds.
    lambda ranges, length, result: all(
        (0 <= a < b <= length for a, b in result)
    ),
    # Check the inverse endpoints' pair shape and exact integer types.
    lambda ranges, length, result: (
        _range_check(result, "pairs") and _range_check(result, "integers")
    ),
    # Require a materialized list of inverse intervals.
    lambda ranges, length, result: isinstance(result, list),
)


# Require the existing selection union to be canonical before pairing gaps.
@deal.pre(
    _COMPLEMENT_PREDICATES[0],
    message="already canonical selection union",
)
# Require each selected range to be nonempty and bounded by the document.
@deal.pre(
    _COMPLEMENT_PREDICATES[1], message="nonempty ranges inside document"
)
# Disallow negative document extents; an empty document has length zero.
@deal.pre(
    _COMPLEMENT_PREDICATES[2], message="nonnegative document length"
)
# Reject bool and integer subclasses as native document byte lengths.
@deal.pre(
    _COMPLEMENT_PREDICATES[3], message="integer document byte length"
)
# Ensure boundary arithmetic uses native-compatible exact integer offsets.
@deal.pre(_COMPLEMENT_PREDICATES[4], message="integer positions")
# Require two endpoints per selection before computing any gaps.
@deal.pre(_COMPLEMENT_PREDICATES[5], message="interval pairs")
# Require a reusable snapshot so checking and inversion read the same ranges.
@deal.pre(
    _COMPLEMENT_PREDICATES[6], message="repeatable selection snapshot"
)
# Declare pure gap calculation, leaving selection mutation to the editor.
@deal.has()
# Declare no application exceptions when the canonical input is valid.
@deal.raises()
# Require original coverage plus inverse coverage to fill the whole document.
@deal.ensure(
    _COMPLEMENT_PREDICATES[7], message="complete document partition"
)
# Reject any overlap with the original selection, independently of total size.
@deal.ensure(
    _COMPLEMENT_PREDICATES[8],
    message="selected and inverted ranges do not overlap",
)
# Keep the inverse ranges ordered and separated for downstream selections.
@deal.ensure(
    _COMPLEMENT_PREDICATES[9], message="canonical gap order"
)
# Never return empty gaps or coordinates outside the document's byte extent.
@deal.ensure(
    _COMPLEMENT_PREDICATES[10],
    message="no empty or out-of-document gaps",
)
# Keep inverse ranges as exact integer endpoint pairs for Scintilla.
@deal.ensure(
    _COMPLEMENT_PREDICATES[11], message="integer interval tuples"
)
# Return a materialized list to the caller that applies native selections.
@deal.ensure(
    _COMPLEMENT_PREDICATES[12], message="mutable interval list"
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


# Fixed-order immutable predicate table; each slot retains its signature.
_SELECTION_BYTES_PREDICATES: tuple[
    Callable[[bytes, Ranges], bool],
    Callable[[bytes, Ranges], bool],
    Callable[[bytes, Ranges], bool],
    Callable[[bytes, Ranges], bool],
    Callable[[bytes, Ranges], bool],
    Callable[[bytes, Ranges], bool],
    Callable[[bytes, object], bool],
    Callable[[object, Ranges], bool],
    Callable[[bytes, Ranges, bytes], bool],
    Callable[[bytes, Ranges, bytes], bool],
    Callable[[bytes, Ranges, bytes], bool],
    Callable[[bytes, Ranges, object], bool],
] = (
    # Check that selected intervals are ordered and strictly separated.
    lambda data, ranges: _range_check(ranges, "separate"),
    # Require every selected end to be at most the source byte length.
    lambda data, ranges: all((b <= len(data) for _, b in ranges)),
    # Require every interval start strictly before its end.
    lambda data, ranges: all((a < b for a, b in ranges)),
    # Require every interval start to be nonnegative.
    lambda data, ranges: all((a >= 0 for a, _ in ranges)),
    # Check all endpoints for exact built-in integer types.
    lambda data, ranges: _range_check(ranges, "integers"),
    # Require an interval pair before evaluating its endpoints.
    lambda data, ranges: _range_check(ranges, "pairs"),
    # Require a reusable list or tuple of selections.
    lambda data, ranges: isinstance(ranges, (list, tuple)),
    # Require the source document to be a bytes instance.
    lambda data, ranges: isinstance(data, bytes),
    # For multiple ranges, compare the final output segment of equal width with
    # its source slice.
    lambda data, ranges, result: (
        len(ranges) < 2
        or result[-(ranges[-1][1] - ranges[-1][0]):]
        == data[slice(*ranges[-1])]
    ),
    # When ranges exist, compare the output prefix of first-range width with
    # that source slice.
    lambda data, ranges, result: (
        not ranges
        or result[: ranges[0][1] - ranges[0][0]] == data[slice(*ranges[0])]
    ),
    # Compare result size with the sum of all selected interval widths.
    lambda data, ranges, result: (
        len(result) == sum((b - a for a, b in ranges))
    ),
    # Require the extracted data to be a bytes instance.
    lambda data, ranges, result: isinstance(result, bytes),
)


_middle_segments_check: Callable[[bytes, Ranges, bytes], bool] = (
    # Keep Deal’s result keyword separate from the candidate input.
    lambda data, ranges, result: _middle_segments(
        data, ranges, candidate=result
    )
)


# Require canonical order so disconnected selections concatenate predictably.
@deal.pre(
    _SELECTION_BYTES_PREDICATES[0], message="sorted and separated union"
)
# Reject an end offset beyond the document instead of silently truncating.
@deal.pre(_SELECTION_BYTES_PREDICATES[1], message="end within document")
# Exclude zero-width selections, which contain no bytes to copy.
@deal.pre(_SELECTION_BYTES_PREDICATES[2], message="nonempty selections")
# Reject negative offsets so Python slicing cannot count from the end.
@deal.pre(
    _SELECTION_BYTES_PREDICATES[3], message="no negative indexing"
)
# Require exact integer byte coordinates rather than coercing input values.
@deal.pre(_SELECTION_BYTES_PREDICATES[4], message="integer offsets")
# Check the shape of every interval before using it as a slice.
@deal.pre(_SELECTION_BYTES_PREDICATES[5], message="interval pairs")
# Require a repeatable snapshot for validation and ordered extraction.
@deal.pre(_SELECTION_BYTES_PREDICATES[6], message="repeatable ranges")
# Use the original byte document to avoid Unicode character-index conversions.
@deal.pre(_SELECTION_BYTES_PREDICATES[7], message="byte document")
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
    _SELECTION_BYTES_PREDICATES[8], message="last selected segment"
)
# Compare the leading output bytes with the first selected source segment.
@deal.ensure(
    _SELECTION_BYTES_PREDICATES[9], message="first selected segment"
)
# Require the exact aggregate byte count, excluding separators or omissions.
@deal.ensure(
    _SELECTION_BYTES_PREDICATES[10],
    message="no separator or omitted bytes",
)
# Return bytes so the caller alone controls clipboard encoding and transfer.
@deal.ensure(_SELECTION_BYTES_PREDICATES[11], message="byte output")
# Extract the canonical selection union in document order without inserting
# separators.
def selection_bytes(data: bytes, ranges: Ranges) -> bytes:
    """Concatenate selected ranges in document order without a separator."""
    return b"".join(data[start:end] for start, end in ranges)


# Fixed-order immutable predicate table; each slot retains its signature.
_TYPING_CARETS_PREDICATES: tuple[
    Callable[[Ranges, int, int], bool],
    Callable[[Ranges, int, int], bool],
    Callable[[Ranges, int, int], bool],
    Callable[[Ranges, int, int], bool],
    Callable[[Ranges, int, int], bool],
    Callable[[Ranges, int, int], bool],
    Callable[[object, int, int], bool],
    Callable[[Ranges, int, int, TypingPlan], bool],
    Callable[[Ranges, int, int, TypingPlan], bool],
    Callable[[Ranges, int, int, TypingPlan], bool],
    Callable[[Ranges, int, int, TypingPlan], bool],
    Callable[[Ranges, int, int, TypingPlan], bool],
    Callable[[Ranges, int, int, TypingPlan], bool],
    Callable[[Ranges, int, int, object], bool],
    Callable[[Ranges, int, int, TypingPlan], bool],
    Callable[[Ranges, int, int, TypingPlan], bool],
] = (
    # Check that coalesced input intervals are sorted and strictly separated.
    lambda ranges, size, length: _range_check(ranges, "separate"),
    # Require all endpoints ordered and bounded, allowing zero-width carets.
    lambda ranges, size, length: all(
        (0 <= a <= b <= length for a, b in ranges)
    ),
    # Require the original length to be an exact integer at least zero.
    lambda ranges, size, length: (
        is_(type(length), int) and length >= 0
    ),
    # Require the insertion size to be an exact integer at least zero.
    lambda ranges, size, length: is_(type(size), int) and size >= 0,
    # Require exact integer input coordinate types.
    lambda ranges, size, length: _range_check(ranges, "integers"),
    # Require every input edit to contain two positions.
    lambda ranges, size, length: _range_check(ranges, "pairs"),
    # Require a list or tuple of input edits for repeatable checking.
    lambda ranges, size, length: isinstance(ranges, (tuple, list)),
    # Compare consecutive planned caret positions to the input gap plus
    # insertion size.
    lambda ranges, size, length, result: all(
        (
            c[0] - p[0] == right[0] - left[1] + size
            for (left, right), (p, c) in zip(
                pairwise(ranges), pairwise(result.carets), strict=True
            )
        )
    ),
    # When ranges exist, compare the first planned caret to the first start
    # plus insertion size.
    lambda ranges, size, length, result: (
        not ranges or result.carets[0][0] == ranges[0][0] + size
    ),
    # Require both endpoints of each resulting caret to coincide.
    lambda ranges, size, length, result: all(
        (a == b for a, b in result.carets)
    ),
    # Require the number of resulting carets to equal the number of edits.
    lambda ranges, size, length, result: (
        len(result.carets) == len(ranges)
    ),
    # Check pair shape and exact integer types for every resulting caret.
    lambda ranges, size, length, result: (
        _range_check(result.carets, "pairs")
        and _range_check(result.carets, "integers")
    ),
    # Require the plan's caret collection to be a list.
    lambda ranges, size, length, result: isinstance(
        cast(object, result.carets), list
    ),
    # Check the returned TypingPlan type before reading its attributes.
    lambda ranges, size, length, result: isinstance(
        result, TypingPlan
    ),
    # Require the final length to be a built-in int, not an equal float or
    # bool.
    lambda ranges, size, length, result: is_(
        type(result.final_length), int
    ),
    # Subtract source widths removed and add the insertion size once per edit.
    lambda ranges, size, length, result: (
        result.final_length
        == length
        - sum(end - start for start, end in ranges)
        + len(ranges) * size
    ),
)


_carets_in_document_check: Callable[[Ranges, int, int, "TypingPlan"], bool] = (
    # Keep Deal’s result keyword separate from the candidate input.
    lambda ranges, size, length, result: _carets_in_document(
        ranges, size, length, candidate=result
    )
)


# Require coalesced edits so overlapping replacements cannot count twice.
@deal.pre(
    _TYPING_CARETS_PREDICATES[0],
    message="coalesced ranges, including standalone carets",
)
# Allow standalone carets but require every ordered position in bounds.
@deal.pre(
    _TYPING_CARETS_PREDICATES[1], message="valid oriented positions"
)
# Require a nonnegative exact byte count for the original document.
@deal.pre(
    _TYPING_CARETS_PREDICATES[2],
    message="nonnegative integer document size",
)
# Require a nonnegative exact byte count for text inserted at each edit.
@deal.pre(
    _TYPING_CARETS_PREDICATES[3],
    message="nonnegative integer insertion size",
)
# Reject noninteger offsets before computing how replacements shift carets.
@deal.pre(_TYPING_CARETS_PREDICATES[4], message="integer offsets")
# Validate two endpoints per edit before calculating replacement lengths.
@deal.pre(_TYPING_CARETS_PREDICATES[5], message="interval pairs")
# Require a reusable snapshot so all validators inspect the same edit plan.
@deal.pre(_TYPING_CARETS_PREDICATES[6], message="repeatable ranges")
# Declare planning as pure; actual Scintilla operations occur afterwards.
@deal.has()
# Declare no application exceptions for valid ranges and byte lengths.
@deal.raises()
# Check the spacing of consecutive carets against untouched intervening bytes.
@deal.ensure(
    _TYPING_CARETS_PREDICATES[7],
    message="each later caret preserves intervening unedited bytes",
)
# Anchor the first resulting caret immediately after its inserted bytes.
@deal.ensure(
    _TYPING_CARETS_PREDICATES[8],
    message="first caret follows inserted text",
)
# Reject carets outside the predicted post-edit document bounds.
@deal.ensure(
    _carets_in_document_check, message="carets inside resulting document"
)
# Collapse every edited selection to a caret after its replacement.
@deal.ensure(
    _TYPING_CARETS_PREDICATES[9],
    message="collapse selections after typing",
)
# Keep one resulting caret for each coalesced edit, including standalone
# carets.
@deal.ensure(
    _TYPING_CARETS_PREDICATES[10], message="one caret per edit"
)
# Require exact coordinate pairs that the native editor can consume.
@deal.ensure(
    _TYPING_CARETS_PREDICATES[11], message="integer coordinate pairs"
)
# Expose the caret sequence as the documented materialized list.
@deal.ensure(
    _TYPING_CARETS_PREDICATES[12], message="list for Scintilla"
)
# Account independently for all removed and inserted bytes in the final length.
@deal.ensure(
    _TYPING_CARETS_PREDICATES[15],
    message="final document length accounts for all replaced bytes",
)
# Reject a float or Boolean even if it compares equal to the expected length.
@deal.ensure(
    _TYPING_CARETS_PREDICATES[14],
    message="integer final document length",
)
# Require a TypingPlan before the other validators inspect its attributes.
@deal.ensure(
    _TYPING_CARETS_PREDICATES[13], message="typing plan record"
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
