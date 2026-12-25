"""Pure byte-oriented policies for the scratchpad.

Scintilla uses half-open UTF-8 byte offsets, not Python character indices.
These functions never touch the widget, clipboard or filesystem. Deal checks
the public policy boundaries; the private predicates below are specification
helpers, not a second implementation of the editor.
"""

import re
from bisect import bisect_right
from itertools import accumulate, pairwise

import deal

Range = tuple[int, int]
Ranges = list[Range] | tuple[Range, ...]
_HORIZONTAL = b" \t"
_LINE_BREAK = re.compile(rb"\r\n|\r|\n")


def _content_lines(data: bytes) -> list[bytes]:
    """Specification helper: locate the first and last nonblank input lines."""
    lines = _LINE_BREAK.split(data)
    present = [i for i, line in enumerate(lines) if line.strip(_HORIZONTAL)]
    return lines[present[0]:present[-1] + 1] if present else []


def _first_body(data: bytes, result: bytes) -> bool:
    lines = _content_lines(data)
    return not lines or result.split(b"\n")[0].strip(_HORIZONTAL) == lines[0].strip(_HORIZONTAL)


def _last_body(data: bytes, result: bytes) -> bool:
    lines = _content_lines(data)
    return len(lines) < 2 or result.split(b"\n")[-1].rstrip(_HORIZONTAL) == lines[-1].rstrip(_HORIZONTAL)


def _middle_bodies(data: bytes, result: bytes) -> bool:
    # Only horizontal trimming is allowed here, not indentation or blank removal.
    return [line.rstrip(_HORIZONTAL) for line in result.split(b"\n")[1:-1]] == [
        line.rstrip(_HORIZONTAL) for line in _content_lines(data)[1:-1]
    ]


# Deal attaches stacked decorators bottom-up. Keep shape/type checks closest
# to the function within each block so they run before dependent checks.
@deal.pre(lambda data: isinstance(data, bytes), message="clipboard payload is bytes")
@deal.has()
@deal.raises()
@deal.ensure(_middle_bodies, message="interior bodies, indentation and blank lines preserved")
@deal.ensure(_last_body, message="last line body and indentation preserved")
@deal.ensure(_first_body, message="first line body preserved")
@deal.ensure(
    lambda data, result: (
        not result or len(result.split(b"\n")) == len(_content_lines(data))
    ),
    message="interior line count",
)
@deal.ensure(
    lambda data, result: (
        not _content_lines(data) or bool(result)
    ),
    message="nonblank input retains content",
)
@deal.ensure(
    lambda data, result: (
        bool(_content_lines(data)) or result == b""
    ),
    message="blank input becomes empty",
)
@deal.ensure(
    lambda data, result: (
        all(not line.endswith((b" ", b"\t")) for line in result.split(b"\n"))
    ),
    message="trim horizontal line endings",
)
@deal.ensure(
    lambda data, result: (
        not result.startswith((b" ", b"\t"))
    ),
    message="trim initial indentation",
)
@deal.ensure(lambda data, result: not result.endswith(b"\n"), message="no final blank line")
@deal.ensure(lambda data, result: not result.startswith(b"\n"), message="no initial blank line")
@deal.ensure(lambda data, result: b"\r" not in result, message="LF line endings")
@deal.ensure(lambda data, result: isinstance(result, bytes), message="byte result")
def normalize(data: bytes) -> bytes:
    """Canonicalize line endings and only the documented ASCII whitespace."""
    lines = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n").split(b"\n")
    return b"\n".join(line.rstrip(_HORIZONTAL) for line in lines).strip(b" \t\n")


def _pairs(ranges: Ranges) -> bool:
    """Shape before coordinate arithmetic, accepting list or tuple snapshots."""
    return all(isinstance(pair, tuple) and len(pair) == 2 for pair in ranges)


def _integers(ranges: Ranges) -> bool:
    # bool is a subclass of int, but it is not a valid byte coordinate.
    return all(type(pos) is int for pair in ranges for pos in pair)


def _separate(ranges: Ranges) -> bool:
    """Canonical intervals have a positive gap; touching ranges must merge."""
    return all(left[1] < right[0] for left, right in pairwise(ranges))


def _active(ranges: Ranges, keep_empty: bool) -> list[Range]:
    return [(min(a, b), max(a, b)) for a, b in ranges if keep_empty or a != b]


def _contains_inputs(ranges: Ranges, keep_empty: bool, result: Ranges) -> bool:
    """Binary search avoids checking every output interval for each source."""
    starts = [start for start, _ in result]
    for start, end in _active(ranges, keep_empty):
        index = bisect_right(starts, start) - 1
        if index < 0 or result[index][1] < end:
            return False
    return True


def _no_fabricated_coverage(ranges: Ranges, keep_empty: bool, result: Ranges) -> bool:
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


@deal.pre(lambda ranges, keep_empty: type(keep_empty) is bool, message="explicit empty-caret policy")
@deal.pre(
    lambda ranges, keep_empty: (
        all(pos >= 0 for pair in ranges for pos in pair)
    ),
    message="nonnegative offsets",
)
@deal.pre(lambda ranges, keep_empty: _integers(ranges), message="integer byte coordinates")
@deal.pre(lambda ranges, keep_empty: _pairs(ranges), message="pairs of offsets")
@deal.pre(
    lambda ranges, keep_empty: (
        isinstance(ranges, (tuple, list))
    ),
    message="repeatable range snapshot",
)
@deal.has()
@deal.raises()
@deal.ensure(
    lambda ranges, keep_empty, result: (
        set(end for _, end in result) <= set(end for _, end in _active(ranges, keep_empty))
    ),
    message="every component ends at a source end",
)
@deal.ensure(
    lambda ranges, keep_empty, result: (
        set(start for start, _ in result) <= set(start for start, _ in _active(ranges, keep_empty))
    ),
    message="every component starts at a source start",
)
@deal.ensure(_no_fabricated_coverage, message="no unselected gap introduced")
@deal.ensure(_contains_inputs, message="every retained input interval covered")
@deal.ensure(lambda ranges, keep_empty, result: _separate(result), message="sorted separated components")
@deal.ensure(
    lambda ranges, keep_empty, result: (
        keep_empty or all(start < end for start, end in result)
    ),
    message="exclude empty selections when requested",
)
@deal.ensure(
    lambda ranges, keep_empty, result: (
        all(start <= end for start, end in result)
    ),
    message="forward orientation",
)
@deal.ensure(
    lambda ranges, keep_empty, result: (
        _pairs(result) and _integers(result)
    ),
    message="integer interval tuples",
)
@deal.ensure(lambda ranges, keep_empty, result: isinstance(result, list), message="editable range list")
def union_ranges(ranges: Ranges, keep_empty: bool) -> list[Range]:
    """Merge overlapping/touching intervals, optionally retaining lone carets."""
    merged: list[Range] = []
    for start, end in sorted(_active(ranges, keep_empty)):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def merge_ranges(ranges) -> list[Range]:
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


@deal.pre(lambda ranges, length: _separate(ranges), message="already canonical selection union")
@deal.pre(
    lambda ranges, length: (
        all(0 <= a < b <= length for a, b in ranges)
    ),
    message="nonempty ranges inside document",
)
@deal.pre(lambda ranges, length: length >= 0, message="nonnegative document length")
@deal.pre(lambda ranges, length: type(length) is int, message="integer document byte length")
@deal.pre(lambda ranges, length: _integers(ranges), message="integer positions")
@deal.pre(lambda ranges, length: _pairs(ranges), message="interval pairs")
@deal.pre(
    lambda ranges, length: (
        isinstance(ranges, (tuple, list))
    ),
    message="repeatable selection snapshot",
)
@deal.has()
@deal.raises()
@deal.ensure(
    lambda ranges, length, result: (
        sum(b - a for a, b in ranges) + sum(b - a for a, b in result) == length
    ),
    message="complete document partition",
)
@deal.ensure(
    lambda ranges, length, result: (
        _disjoint(ranges, result)
    ),
    message="selected and inverted ranges do not overlap",
)
@deal.ensure(lambda ranges, length, result: _separate(result), message="canonical gap order")
@deal.ensure(
    lambda ranges, length, result: (
        all(0 <= a < b <= length for a, b in result)
    ),
    message="no empty or out-of-document gaps",
)
@deal.ensure(
    lambda ranges, length, result: (
        _pairs(result) and _integers(result)
    ),
    message="integer interval tuples",
)
@deal.ensure(lambda ranges, length, result: isinstance(result, list), message="mutable interval list")
def complement(ranges: Ranges, length: int) -> list[Range]:
    """Select exactly the gaps in the canonical union within [0, length)."""
    # Pair adjacent boundaries including the document's two virtual edges.
    starts = [0, *(end for _, end in ranges)]
    ends = [*(start for start, _ in ranges), length]
    return [(a, b) for a, b in zip(starts, ends, strict=True) if a < b]


def _carets_in_document(ranges, size, length, result):
    new_length = length + sum(size - (end - start) for start, end in ranges)
    return all(0 <= a <= new_length for a, _ in result)


def _middle_segments(data: bytes, ranges: Ranges, result: bytes) -> bool:
    offsets = accumulate((b - a for a, b in ranges), initial=0)
    return all(result[i:j] == data[a:b]
               for (a, b), (i, j) in zip(ranges[1:-1], list(pairwise(offsets))[1:-1], strict=True))


@deal.pre(lambda data, ranges: _separate(ranges), message="sorted and separated union")
@deal.pre(lambda data, ranges: all(b <= len(data) for _, b in ranges), message="end within document")
@deal.pre(lambda data, ranges: all(a < b for a, b in ranges), message="nonempty selections")
@deal.pre(lambda data, ranges: all(a >= 0 for a, _ in ranges), message="no negative indexing")
@deal.pre(lambda data, ranges: _integers(ranges), message="integer offsets")
@deal.pre(lambda data, ranges: _pairs(ranges), message="interval pairs")
@deal.pre(lambda data, ranges: isinstance(ranges, (list, tuple)), message="repeatable ranges")
@deal.pre(lambda data, ranges: isinstance(data, bytes), message="byte document")
@deal.has()
@deal.raises()
@deal.ensure(_middle_segments, message="every intermediate selected segment in order")
@deal.ensure(
    lambda data, ranges, result: (
        len(ranges) < 2 or result[-(ranges[-1][1] - ranges[-1][0]):] == data[slice(*ranges[-1])]
    ),
    message="last selected segment",
)
@deal.ensure(
    lambda data, ranges, result: (
        not ranges or result[:ranges[0][1] - ranges[0][0]] == data[slice(*ranges[0])]
    ),
    message="first selected segment",
)
@deal.ensure(
    lambda data, ranges, result: (
        len(result) == sum(b - a for a, b in ranges)
    ),
    message="no separator or omitted bytes",
)
@deal.ensure(lambda data, ranges, result: isinstance(result, bytes), message="byte output")
def selection_bytes(data: bytes, ranges: Ranges) -> bytes:
    """Concatenate selected ranges in document order without a separator."""
    return b"".join(data[start:end] for start, end in ranges)


@deal.pre(
    lambda ranges, size, length: (
        _separate(ranges)
    ),
    message="coalesced ranges, including standalone carets",
)
@deal.pre(
    lambda ranges, size, length: (
        all(0 <= a <= b <= length for a, b in ranges)
    ),
    message="valid oriented positions",
)
@deal.pre(
    lambda ranges, size, length: (
        type(length) is int and length >= 0
    ),
    message="nonnegative integer document size",
)
@deal.pre(
    lambda ranges, size, length: (
        type(size) is int and size >= 0
    ),
    message="nonnegative integer insertion size",
)
@deal.pre(lambda ranges, size, length: _integers(ranges), message="integer offsets")
@deal.pre(lambda ranges, size, length: _pairs(ranges), message="interval pairs")
@deal.pre(lambda ranges, size, length: isinstance(ranges, (tuple, list)), message="repeatable ranges")
@deal.has()
@deal.raises()
@deal.ensure(
    lambda ranges, size, length, result: (
        all(c[0] - p[0] == right[0] - left[1] + size for (left, right), (p, c) in zip(pairwise(ranges), pairwise(result), strict=True))
    ),
    message="each later caret preserves intervening unedited bytes",
)
@deal.ensure(
    lambda ranges, size, length, result: (
        not ranges or result[0][0] == ranges[0][0] + size
    ),
    message="first caret follows inserted text",
)
@deal.ensure(_carets_in_document, message="carets inside resulting document")
@deal.ensure(
    lambda ranges, size, length, result: (
        all(a == b for a, b in result)
    ),
    message="collapse selections after typing",
)
@deal.ensure(
    lambda ranges, size, length, result: (
        len(result) == len(ranges)
    ),
    message="one caret per edit",
)
@deal.ensure(
    lambda ranges, size, length, result: (
        _pairs(result) and _integers(result)
    ),
    message="integer coordinate pairs",
)
@deal.ensure(lambda ranges, size, length, result: isinstance(result, list), message="list for Scintilla")
def typing_carets(ranges: Ranges, size: int, length: int) -> list[Range]:
    """Plan final carets before right-to-left replacement at multiple ranges."""
    shifts = accumulate((size - (end - start) for start, end in ranges), initial=0)
    positions = (start + shift + size for (start, _), shift in zip(ranges, shifts))
    return [(pos, pos) for pos in positions]
