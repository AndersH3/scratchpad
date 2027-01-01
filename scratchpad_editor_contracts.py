# Native Scintilla document, editing and event-filter contract groups.
"""Read-only Deal predicates for the editor's concrete native operations."""

from collections.abc import Callable, Sequence
from itertools import pairwise
from operator import is_
from typing import TypedDict, cast

from scratchpad_core import Range
from scratchpad_keys import NAVIGATION
from scratchpad_native_contracts import within
from scratchpad_qt import Event, QtCore, QtGui, S


class _EditorLengthArgs(TypedDict):
    """Arguments used by editor length validators."""

    result: object


EDITOR_LENGTH_PREDICATES: tuple[
    Callable[[_EditorLengthArgs], bool],
    Callable[[_EditorLengthArgs], bool],
] = (
    # Native byte length is an integer.
    lambda _: is_(type(_["result"]), int),
    # Native document length is nonnegative.
    lambda _: isinstance(_["result"], int) and _["result"] >= 0,
)


class _EditorContentsArgs(TypedDict):
    """Arguments used by editor contents validators."""

    self: S
    span: Range | None
    result: object


EDITOR_CONTENTS_PREDICATES: tuple[
    Callable[[_EditorContentsArgs], bool],
    Callable[[_EditorContentsArgs], bool],
] = (
    # Document snapshot is immutable bytes.
    lambda _: isinstance(_["result"], bytes),
    # Whole and bounded snapshots preserve the requested byte length.
    lambda _: (
        isinstance(_["result"], bytes)
        and len(_["result"]) == (
            _["self"].SendScintilla(S.SCI_GETLENGTH)
            if _["span"] is None else _["span"][1] - _["span"][0]
        )
    ),
)


class _ContentsInput(TypedDict):
    """Native document and optional half-open byte range."""

    self: S
    span: Range | None


CONTENTS_PRE: tuple[Callable[[_ContentsInput], bool], ...] = (
    # Only an explicit byte pair or None selects the read extent.
    lambda _: _["span"] is None or isinstance(cast(object, _["span"]), tuple),
    # A supplied pair must contain exactly two endpoints.
    lambda _: (
        _["span"] is None or len(cast(tuple[object, ...], _["span"])) == 2
    ),
    # Start is an exact integer rather than a Boolean or fractional offset.
    lambda _: _["span"] is None or is_(type(_["span"][0]), int),
    # End is independently an exact integer.
    lambda _: _["span"] is None or is_(type(_["span"][1]), int),
    # Native reads cannot begin before the document.
    lambda _: _["span"] is None or _["span"][0] >= 0,
    # The read must not cross the native document's exclusive end.
    lambda _: (
        _["span"] is None
        or _["span"][1] <= _["self"].SendScintilla(S.SCI_GETLENGTH)
    ),
    # Half-open intervals are forward or empty, never reversed.
    lambda _: _["span"] is None or _["span"][0] <= _["span"][1],
)


class _EditorRawRangesArgs(TypedDict):
    """Arguments used by editor raw ranges validators."""

    self: S
    result: list[Range]


EDITOR_RAW_RANGES_PREDICATES: tuple[
    Callable[[_EditorRawRangesArgs], bool],
    Callable[[_EditorRawRangesArgs], bool],
    Callable[[_EditorRawRangesArgs], bool],
] = (
    # Native selection snapshot includes at least one caret.
    lambda _: bool(_["result"]),
    # Snapshot has one pair per native selection.
    lambda _: (
        len(_["result"]) == _["self"].SendScintilla(S.SCI_GETSELECTIONS)
    ),
    # Native selection endpoints are ordered and inside the document.
    lambda _: within(
        _["result"], _["self"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
)


class _EditorRangesArgs(TypedDict):
    """Arguments used by editor ranges validators."""

    self: S
    result: list[Range]


EDITOR_RANGES_PREDICATES: tuple[
    Callable[[_EditorRangesArgs], bool],
    Callable[[_EditorRangesArgs], bool],
    Callable[[_EditorRangesArgs], bool],
] = (
    # Canonical selection endpoints are inside the document.
    lambda _: within(
        _["result"], _["self"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Canonical ranges omit empty carets.
    lambda _: all(a < b for a, b in _["result"]),
    # Canonical ranges never overlap or touch.
    lambda _: all(a[1] < b[0] for a, b in pairwise(_["result"])),
)


class _EditorSetRangesArgs(TypedDict):
    """Arguments used by editor set ranges validators."""

    self: S
    ranges: Sequence[Range]


EDITOR_SET_RANGES_PREDICATES: tuple[
    Callable[[_EditorSetRangesArgs], bool],
    Callable[[_EditorSetRangesArgs], bool],
    Callable[[_EditorSetRangesArgs], bool],
    Callable[[_EditorSetRangesArgs], bool],
] = (
    # Native selection input is a reusable sequence.
    lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Selection endpoints are valid document byte positions.
    lambda _: within(
        _["ranges"], _["self"].SendScintilla(S.SCI_GETLENGTH)
    ),
    # Native stream selection retains at least one caret.
    lambda _: _["self"].SendScintilla(S.SCI_GETSELECTIONS) >= 1,
    # Native selection mode is stream.
    lambda _: (
        _["self"].SendScintilla(S.SCI_GETSELECTIONMODE) == S.SC_SEL_STREAM
    ),
)


class _EditorReplaceArgs(TypedDict):
    """Arguments used by editor replace validators."""

    self: S
    ranges: Sequence[Range]
    data: bytes


EDITOR_REPLACE_PREDICATES: tuple[
    Callable[[_EditorReplaceArgs], bool],
    Callable[[_EditorReplaceArgs], bool],
    Callable[[_EditorReplaceArgs], bool],
    Callable[[_EditorReplaceArgs], bool],
    Callable[[_EditorReplaceArgs], bool],
] = (
    # Replacement input is a reusable sequence.
    lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Replacement ranges have ordered valid byte endpoints.
    lambda _: within(
        _["ranges"], _["self"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Right-to-left edits require disjoint ascending ranges.
    lambda _: all(a[1] <= b[0] for a, b in pairwise(_["ranges"])),
    # Replacement data is explicit bytes.
    lambda _: isinstance(cast(object, _["data"]), bytes),
    # Replacement leaves at least one native caret.
    lambda _: _["self"].SendScintilla(S.SCI_GETSELECTIONS) >= 1,
)


class _EditorDeleteArgs(TypedDict):
    """Arguments used by editor delete validators."""

    backwards: bool


EDITOR_DELETE_PREDICATES: tuple[
    Callable[[_EditorDeleteArgs], bool],
] = (
    # Deletion direction is a Boolean flag.
    lambda _: isinstance(cast(object, _["backwards"]), bool),
)


class _EditorTypeArgs(TypedDict):
    """Arguments used by editor type validators."""

    text: str


EDITOR_TYPE_PREDICATES: tuple[
    Callable[[_EditorTypeArgs], bool],
    Callable[[_EditorTypeArgs], bool],
] = (
    # Typing receives Unicode text.
    lambda _: isinstance(cast(object, _["text"]), str),
    # Typing text contains no unpaired surrogate code point.
    lambda _: all(
        not 0xD800 <= ord(char) <= 0xDFFF for char in _["text"]
    ),
)


class _EditorMoveArgs(TypedDict):
    """Arguments used by editor move validators."""

    key: int
    extend: bool


EDITOR_MOVE_PREDICATES: tuple[
    Callable[[_EditorMoveArgs], bool],
    Callable[[_EditorMoveArgs], bool],
] = (
    # Cursor command is a supported native navigation key.
    lambda _: _["key"] in NAVIGATION,
    # Selection extension is an explicit Boolean.
    lambda _: isinstance(cast(object, _["extend"]), bool),
)


class _EditorFilterArgs(TypedDict):
    """Arguments used by editor filter validators."""

    a0: QtCore.QObject | None
    a1: QtCore.QEvent | None
    result: object


EDITOR_FILTER_PREDICATES: tuple[
    Callable[[_EditorFilterArgs], bool],
    Callable[[_EditorFilterArgs], bool],
    Callable[[_EditorFilterArgs], bool],
    Callable[[_EditorFilterArgs], bool],
    Callable[[_EditorFilterArgs], bool],
    Callable[[_EditorFilterArgs], bool],
] = (
    # Watched object is a Qt object or absent.
    lambda _: (
        _["a0"] is None or isinstance(cast(object, _["a0"]), QtCore.QObject)
    ),
    # Delivered event is a Qt event or absent.
    lambda _: (
        _["a1"] is None or isinstance(cast(object, _["a1"]), QtCore.QEvent)
    ),
    # Qt event filter returns a Boolean decision.
    lambda _: isinstance(_["result"], bool),
    # Absent events are not consumed.
    lambda _: _["a1"] is not None or _["result"] is False,
    # Context menus cannot fall through to native editing.
    lambda _: (
        _["a1"] is None
        or _["a1"].type() != Event.ContextMenu
        or _["result"] is True
    ),
    # Key press callbacks cannot fall through to native binding.
    lambda _: (
        not isinstance(_["a1"], QtGui.QKeyEvent)
        or _["a1"].type() != Event.KeyPress
        or _["result"] is True
    ),
)


class _EditorKeyArgs(TypedDict):
    """Arguments used by editor key validators."""

    event: QtGui.QKeyEvent


EDITOR_KEY_PREDICATES: tuple[
    Callable[[_EditorKeyArgs], bool],
    Callable[[_EditorKeyArgs], bool],
] = (
    # Keyboard routing receives a native key event.
    lambda _: isinstance(cast(object, _["event"]), QtGui.QKeyEvent),
    # Routed key event is accepted even when ignored.
    lambda _: _["event"].isAccepted(),
)
