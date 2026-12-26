"""Pure byte-oriented policies for the scratchpad.

Scintilla uses half-open UTF-8 byte offsets, not Python character indices.
These functions never touch the widget, clipboard or filesystem. Deal checks
the public policy boundaries; the private predicates below are specification
helpers, not a second implementation of the editor.
"""

import re
from bisect import bisect_right
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from itertools import accumulate, chain, pairwise
from operator import is_
from typing import TypedDict, cast

# Retain the conventional deal.* decorator spelling for Deal's own
# static checker. The facade delegates directly to the installed library.
import scratchpad_contracts as deal

Range = tuple[int, int]
Ranges = list[Range] | tuple[Range, ...]
_HORIZONTAL = b" \t"
_LINE_BREAK = re.compile(rb"\r\n|\r|\n")


def _content_lines(data: bytes) -> list[bytes]:
    """Specification helper: locate the first and last nonblank input lines."""
    lines = _LINE_BREAK.split(data)
    present = [i for i, line in enumerate(lines) if line.strip(_HORIZONTAL)]
    return lines[present[0]: present[-1] + 1] if present else []


def _first_body(data: bytes, result: bytes) -> bool:
    """Check first content line, allowing initial indentation removal."""
    lines = _content_lines(data)
    return not lines or result.split(b"\n")[0].strip(_HORIZONTAL) == lines[
        0
    ].strip(_HORIZONTAL)


def _last_body(data: bytes, result: bytes) -> bool:
    """Check the final content line without altering its indentation."""
    lines = _content_lines(data)
    return len(lines) < 2 or result.split(b"\n")[-1].rstrip(
        _HORIZONTAL
    ) == lines[-1].rstrip(_HORIZONTAL)


def _middle_bodies(data: bytes, result: bytes) -> bool:
    """Preserve intermediate content after horizontal trimming."""
    # Only horizontal trimming is allowed here, not indentation or blank
    # removal.
    return [
        line.rstrip(_HORIZONTAL) for line in result.split(b"\n")[1:-1]
    ] == [line.rstrip(_HORIZONTAL) for line in _content_lines(data)[1:-1]]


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
    # clipboard payload is bytes
    "pre_01": lambda data: isinstance(data, bytes),
    # interior line count
    "ensure_02": lambda data, result: (
        not result or len(result.split(b"\n")) == len(_content_lines(data))
    ),
    # nonblank input retains content
    "ensure_03": lambda data, result: not _content_lines(data) or bool(result),
    # blank input becomes empty
    "ensure_04": lambda data, result: (
        bool(_content_lines(data)) or result == b""
    ),
    # trim horizontal line endings
    "ensure_05": lambda data, result: all(
        not line.endswith((b" ", b"\t")) for line in result.split(b"\n")
    ),
    # trim initial indentation
    "ensure_06": lambda data, result: not result.startswith((b" ", b"\t")),
    # no final blank line
    "ensure_07": lambda data, result: not result.endswith(b"\n"),
    # no initial blank line
    "ensure_08": lambda data, result: not result.startswith(b"\n"),
    # LF line endings
    "ensure_09": lambda data, result: b"\r" not in result,
    # byte result
    "ensure_10": lambda data, result: isinstance(result, bytes),
}


@deal.pre(
    _NORMALIZE_PREDICATES["pre_01"], message="clipboard payload is bytes"
)
@deal.has()
@deal.raises()
@deal.ensure(
    _middle_bodies,
    message="interior bodies, indentation and blank lines preserved",
)
@deal.ensure(_last_body, message="last line body and indentation preserved")
@deal.ensure(_first_body, message="first line body preserved")
@deal.ensure(_NORMALIZE_PREDICATES["ensure_02"], message="interior line count")
@deal.ensure(
    _NORMALIZE_PREDICATES["ensure_03"],
    message="nonblank input retains content",
)
@deal.ensure(
    _NORMALIZE_PREDICATES["ensure_04"], message="blank input becomes empty"
)
@deal.ensure(
    _NORMALIZE_PREDICATES["ensure_05"], message="trim horizontal line endings"
)
@deal.ensure(
    _NORMALIZE_PREDICATES["ensure_06"], message="trim initial indentation"
)
@deal.ensure(_NORMALIZE_PREDICATES["ensure_07"], message="no final blank line")
@deal.ensure(
    _NORMALIZE_PREDICATES["ensure_08"], message="no initial blank line"
)
@deal.ensure(_NORMALIZE_PREDICATES["ensure_09"], message="LF line endings")
@deal.ensure(_NORMALIZE_PREDICATES["ensure_10"], message="byte result")
def normalize(data: bytes) -> bytes:
    """Canonicalize line endings and only the documented ASCII whitespace."""
    lines = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n").split(b"\n")
    return b"\n".join(line.rstrip(_HORIZONTAL) for line in lines).strip(
        b" \t\n"
    )


def _pairs(ranges: Iterable[object]) -> bool:
    """Check pair shape before coordinate arithmetic."""
    # A native tuple can contain any object until the coordinate checks
    # run; only its arity is tested here.
    return all(
        isinstance(pair, tuple) and len(cast(tuple[object, ...], pair)) == 2
        for pair in ranges
    )


def _exact_int(value: object) -> bool:
    """Reject bool and integer subclasses at byte-coordinate boundaries."""
    # Exact type *identity*, not isinstance() or type equality: a subclass
    # may override arithmetic, and a metaclass may overload equality.
    return is_(type(value), int)


def _integers(ranges: Ranges) -> bool:
    """Require exact integer offsets, excluding booleans and subclasses."""
    # bool is a subclass of int, but it is not a valid byte coordinate.
    return all(map(_exact_int, chain.from_iterable(ranges)))


def _separate(ranges: Ranges) -> bool:
    """Canonical intervals have a positive gap; touching ranges must merge."""
    return all(left[1] < right[0] for left, right in pairwise(ranges))


def _active(ranges: Ranges, keep_empty: bool) -> list[Range]:
    """Orient retained intervals without changing endpoints."""
    return [(min(a, b), max(a, b)) for a, b in ranges if keep_empty or a != b]


def _contains_inputs(ranges: Ranges, keep_empty: bool, result: Ranges) -> bool:
    """Binary search avoids checking every output interval for each source."""
    starts = [start for start, _ in result]
    for start, end in _active(ranges, keep_empty):
        index = bisect_right(starts, start) - 1
        if index < 0 or result[index][1] < end:
            return False
    return True


def _no_fabricated_coverage(
    ranges: Ranges, keep_empty: bool, result: Ranges
) -> bool:
    """An event sweep measures true union length independently of the merger.

    With containment and strict separation already required, equal measure
    forbids filling an unselected gap. Empty intervals have zero measure and
    are handled by separate endpoint/evidence checks.
    """
    events = sorted(
        (pos, delta)
        for start, end in _active(ranges, keep_empty)
        if start != end
        for pos, delta in ((start, 1), (end, -1))
    )
    depth = total = previous = 0
    for pos, delta in events:
        if depth > 0:
            total += pos - previous
        depth += delta
        previous = pos
    return total == sum(end - start for start, end in result)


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
    # explicit empty-caret policy
    "pre_01": lambda ranges, keep_empty: isinstance(keep_empty, bool),
    # nonnegative offsets
    "pre_02": lambda ranges, keep_empty: all(
        pos >= 0 for pair in ranges for pos in pair
    ),
    # integer byte coordinates
    "pre_03": lambda ranges, keep_empty: _integers(ranges),
    # pairs of offsets
    "pre_04": lambda ranges, keep_empty: _pairs(ranges),
    # repeatable range snapshot
    "pre_05": lambda ranges, keep_empty: isinstance(ranges, (tuple, list)),
    # every component ends at a source end
    "ensure_06": lambda ranges, keep_empty, result: (
        {end for _, end in result}
        <= {end for _, end in _active(ranges, keep_empty)}
    ),
    # every component starts at a source start
    "ensure_07": lambda ranges, keep_empty, result: (
        {start for start, _ in result}
        <= {start for start, _ in _active(ranges, keep_empty)}
    ),
    # sorted separated components
    "ensure_08": lambda ranges, keep_empty, result: _separate(result),
    # exclude empty selections when requested
    "ensure_09": lambda ranges, keep_empty, result: (
        keep_empty or all((start < end for start, end in result))
    ),
    # forward orientation
    "ensure_10": lambda ranges, keep_empty, result: all(
        (start <= end for start, end in result)
    ),
    # integer interval tuples
    "ensure_11": lambda ranges, keep_empty, result: (
        _pairs(result) and _integers(result)
    ),
    # editable range list
    "ensure_12": lambda ranges, keep_empty, result: isinstance(result, list),
}


@deal.pre(
    _UNION_RANGES_PREDICATES["pre_01"], message="explicit empty-caret policy"
)
@deal.pre(_UNION_RANGES_PREDICATES["pre_02"], message="nonnegative offsets")
@deal.pre(
    _UNION_RANGES_PREDICATES["pre_03"], message="integer byte coordinates"
)
@deal.pre(_UNION_RANGES_PREDICATES["pre_04"], message="pairs of offsets")
@deal.pre(
    _UNION_RANGES_PREDICATES["pre_05"], message="repeatable range snapshot"
)
@deal.has()
@deal.raises()
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_06"],
    message="every component ends at a source end",
)
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_07"],
    message="every component starts at a source start",
)
@deal.ensure(_no_fabricated_coverage, message="no unselected gap introduced")
@deal.ensure(_contains_inputs, message="every retained input interval covered")
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_08"],
    message="sorted separated components",
)
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_09"],
    message="exclude empty selections when requested",
)
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_10"], message="forward orientation"
)
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_11"], message="integer interval tuples"
)
@deal.ensure(
    _UNION_RANGES_PREDICATES["ensure_12"], message="editable range list"
)
def union_ranges(ranges: Ranges, keep_empty: bool) -> list[Range]:
    """Merge touching or overlapping ranges, optionally keeping carets."""
    merged: list[Range] = []
    for start, end in sorted(_active(ranges, keep_empty)):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def merge_ranges(ranges: Iterable[Range]) -> list[Range]:
    """Compatibility adapter: snapshot a possibly one-shot range iterable."""
    return union_ranges(tuple(ranges), False)


def _disjoint(left: Ranges, right: Ranges) -> bool:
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
    # already canonical selection union
    "pre_01": lambda ranges, length: _separate(ranges),
    # nonempty ranges inside document
    "pre_02": lambda ranges, length: all(
        (0 <= a < b <= length for a, b in ranges)
    ),
    # nonnegative document length
    "pre_03": lambda ranges, length: length >= 0,
    # integer document byte length
    "pre_04": lambda ranges, length: _exact_int(length),
    # integer positions
    "pre_05": lambda ranges, length: _integers(ranges),
    # interval pairs
    "pre_06": lambda ranges, length: _pairs(ranges),
    # repeatable selection snapshot
    "pre_07": lambda ranges, length: isinstance(ranges, (tuple, list)),
    # complete document partition
    "ensure_08": lambda ranges, length, result: (
        sum((b - a for a, b in ranges)) + sum((b - a for a, b in result))
        == length
    ),
    # selected and inverted ranges do not overlap
    "ensure_09": lambda ranges, length, result: _disjoint(ranges, result),
    # canonical gap order
    "ensure_10": lambda ranges, length, result: _separate(result),
    # no empty or out-of-document gaps
    "ensure_11": lambda ranges, length, result: all(
        (0 <= a < b <= length for a, b in result)
    ),
    # integer interval tuples
    "ensure_12": lambda ranges, length, result: (
        _pairs(result) and _integers(result)
    ),
    # mutable interval list
    "ensure_13": lambda ranges, length, result: isinstance(result, list),
}


@deal.pre(
    _COMPLEMENT_PREDICATES["pre_01"],
    message="already canonical selection union",
)
@deal.pre(
    _COMPLEMENT_PREDICATES["pre_02"], message="nonempty ranges inside document"
)
@deal.pre(
    _COMPLEMENT_PREDICATES["pre_03"], message="nonnegative document length"
)
@deal.pre(
    _COMPLEMENT_PREDICATES["pre_04"], message="integer document byte length"
)
@deal.pre(_COMPLEMENT_PREDICATES["pre_05"], message="integer positions")
@deal.pre(_COMPLEMENT_PREDICATES["pre_06"], message="interval pairs")
@deal.pre(
    _COMPLEMENT_PREDICATES["pre_07"], message="repeatable selection snapshot"
)
@deal.has()
@deal.raises()
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_08"], message="complete document partition"
)
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_09"],
    message="selected and inverted ranges do not overlap",
)
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_10"], message="canonical gap order"
)
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_11"],
    message="no empty or out-of-document gaps",
)
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_12"], message="integer interval tuples"
)
@deal.ensure(
    _COMPLEMENT_PREDICATES["ensure_13"], message="mutable interval list"
)
def complement(ranges: Ranges, length: int) -> list[Range]:
    """Select exactly the gaps in the canonical union within [0, length)."""
    # Pair adjacent boundaries including the document's two virtual edges.
    starts = [0, *(end for _, end in ranges)]
    ends = [*(start for start, _ in ranges), length]
    return [(a, b) for a, b in zip(starts, ends, strict=True) if a < b]


def _carets_in_document(
    ranges: Ranges, size: int, length: int, result: "TypingPlan"
) -> bool:
    """Check final caret coordinates against the new document size."""
    new_length = length + sum(size - (end - start) for start, end in ranges)
    return all(0 <= a <= new_length for a, _ in result.carets)


def _middle_segments(data: bytes, ranges: Ranges, result: bytes) -> bool:
    """Check intermediate selected segments against the source bytes."""
    offsets = accumulate((b - a for a, b in ranges), initial=0)
    return all(
        result[i:j] == data[a:b]
        for (a, b), (i, j) in zip(
            ranges[1:-1], list(pairwise(offsets))[1:-1], strict=True
        )
    )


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
    # sorted and separated union
    "pre_01": lambda data, ranges: _separate(ranges),
    # end within document
    "pre_02": lambda data, ranges: all((b <= len(data) for _, b in ranges)),
    # nonempty selections
    "pre_03": lambda data, ranges: all((a < b for a, b in ranges)),
    # no negative indexing
    "pre_04": lambda data, ranges: all((a >= 0 for a, _ in ranges)),
    # integer offsets
    "pre_05": lambda data, ranges: _integers(ranges),
    # interval pairs
    "pre_06": lambda data, ranges: _pairs(ranges),
    # repeatable ranges
    "pre_07": lambda data, ranges: isinstance(ranges, (list, tuple)),
    # byte document
    "pre_08": lambda data, ranges: isinstance(data, bytes),
    # last selected segment
    "ensure_09": lambda data, ranges, result: (
        len(ranges) < 2
        or result[-(ranges[-1][1] - ranges[-1][0]):]
        == data[slice(*ranges[-1])]
    ),
    # first selected segment
    "ensure_10": lambda data, ranges, result: (
        not ranges
        or result[: ranges[0][1] - ranges[0][0]] == data[slice(*ranges[0])]
    ),
    # no separator or omitted bytes
    "ensure_11": lambda data, ranges, result: (
        len(result) == sum((b - a for a, b in ranges))
    ),
    # byte output
    "ensure_12": lambda data, ranges, result: isinstance(result, bytes),
}


@deal.pre(
    _SELECTION_BYTES_PREDICATES["pre_01"], message="sorted and separated union"
)
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_02"], message="end within document")
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_03"], message="nonempty selections")
@deal.pre(
    _SELECTION_BYTES_PREDICATES["pre_04"], message="no negative indexing"
)
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_05"], message="integer offsets")
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_06"], message="interval pairs")
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_07"], message="repeatable ranges")
@deal.pre(_SELECTION_BYTES_PREDICATES["pre_08"], message="byte document")
@deal.has()
@deal.raises()
@deal.ensure(
    _middle_segments, message="every intermediate selected segment in order"
)
@deal.ensure(
    _SELECTION_BYTES_PREDICATES["ensure_09"], message="last selected segment"
)
@deal.ensure(
    _SELECTION_BYTES_PREDICATES["ensure_10"], message="first selected segment"
)
@deal.ensure(
    _SELECTION_BYTES_PREDICATES["ensure_11"],
    message="no separator or omitted bytes",
)
@deal.ensure(_SELECTION_BYTES_PREDICATES["ensure_12"], message="byte output")
def selection_bytes(data: bytes, ranges: Ranges) -> bytes:
    """Concatenate selected ranges in document order without a separator."""
    return b"".join(data[start:end] for start, end in ranges)


@dataclass(frozen=True, slots=True)
class TypingPlan:
    """Planned caret positions and expected byte length after all edits.

    The caret list retains the Scintilla adapter's document-order format.
    The independent length prediction is verified against the actual
    document before the editor restores the planned positions.
    """

    carets: list[Range]
    final_length: int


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
    # coalesced ranges, including standalone carets
    "pre_01": lambda ranges, size, length: _separate(ranges),
    # valid oriented positions
    "pre_02": lambda ranges, size, length: all(
        (0 <= a <= b <= length for a, b in ranges)
    ),
    # nonnegative integer document size
    "pre_03": lambda ranges, size, length: _exact_int(length) and length >= 0,
    # nonnegative integer insertion size
    "pre_04": lambda ranges, size, length: _exact_int(size) and size >= 0,
    # integer offsets
    "pre_05": lambda ranges, size, length: _integers(ranges),
    # interval pairs
    "pre_06": lambda ranges, size, length: _pairs(ranges),
    # repeatable ranges
    "pre_07": lambda ranges, size, length: isinstance(ranges, (tuple, list)),
    # each later caret preserves intervening unedited bytes
    "ensure_08": lambda ranges, size, length, result: all(
        (
            c[0] - p[0] == right[0] - left[1] + size
            for (left, right), (p, c) in zip(
                pairwise(ranges), pairwise(result.carets), strict=True
            )
        )
    ),
    # first caret follows inserted text
    "ensure_09": lambda ranges, size, length, result: (
        not ranges or result.carets[0][0] == ranges[0][0] + size
    ),
    # collapse selections after typing
    "ensure_10": lambda ranges, size, length, result: all(
        (a == b for a, b in result.carets)
    ),
    # one caret per edit
    "ensure_11": lambda ranges, size, length, result: (
        len(result.carets) == len(ranges)
    ),
    # integer coordinate pairs
    "ensure_12": lambda ranges, size, length, result: (
        _pairs(result.carets) and _integers(result.carets)
    ),
    # list for Scintilla
    "ensure_13": lambda ranges, size, length, result: isinstance(
        cast(object, result.carets), list
    ),
    # Reject an unrelated return type before examining plan fields.
    "ensure_14": lambda ranges, size, length, result: isinstance(
        result, TypingPlan
    ),
    # A float or bool that compares equal to the expected byte count
    # is still not a valid native byte length.
    "ensure_15": lambda ranges, size, length, result: _exact_int(
        result.final_length
    ),
    # Independently account for retained source bytes and inserted bytes.
    "ensure_16": lambda ranges, size, length, result: (
        result.final_length
        == length - sum(end - start for start, end in ranges)
        + len(ranges) * size
    ),
}


@deal.pre(
    _TYPING_CARETS_PREDICATES["pre_01"],
    message="coalesced ranges, including standalone carets",
)
@deal.pre(
    _TYPING_CARETS_PREDICATES["pre_02"], message="valid oriented positions"
)
@deal.pre(
    _TYPING_CARETS_PREDICATES["pre_03"],
    message="nonnegative integer document size",
)
@deal.pre(
    _TYPING_CARETS_PREDICATES["pre_04"],
    message="nonnegative integer insertion size",
)
@deal.pre(_TYPING_CARETS_PREDICATES["pre_05"], message="integer offsets")
@deal.pre(_TYPING_CARETS_PREDICATES["pre_06"], message="interval pairs")
@deal.pre(_TYPING_CARETS_PREDICATES["pre_07"], message="repeatable ranges")
@deal.has()
@deal.raises()
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_08"],
    message="each later caret preserves intervening unedited bytes",
)
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_09"],
    message="first caret follows inserted text",
)
@deal.ensure(_carets_in_document, message="carets inside resulting document")
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_10"],
    message="collapse selections after typing",
)
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_11"], message="one caret per edit"
)
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_12"], message="integer coordinate pairs"
)
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_13"], message="list for Scintilla"
)
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_16"],
    message="final document length accounts for all replaced bytes",
)
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_15"],
    message="integer final document length",
)
@deal.ensure(
    _TYPING_CARETS_PREDICATES["ensure_14"], message="typing plan record"
)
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
