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


class _EditorLengthPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorLengthArgs], bool]
    p_02: Callable[[_EditorLengthArgs], bool]


EDITOR_LENGTH_PREDICATES: _EditorLengthPredicates = {
    # Native byte length is an integer.
    "p_01": lambda _: is_(type(_["result"]), int),
    # Native document length is nonnegative.
    "p_02": lambda _: isinstance(_["result"], int) and _["result"] >= 0,
}


class _EditorContentsArgs(TypedDict):
    """Arguments used by editor contents validators."""

    self: S
    span: Range | None
    result: object


class _EditorContentsPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorContentsArgs], bool]
    p_02: Callable[[_EditorContentsArgs], bool]


EDITOR_CONTENTS_PREDICATES: _EditorContentsPredicates = {
    # Document snapshot is immutable bytes.
    "p_01": lambda _: isinstance(_["result"], bytes),
    # Whole and bounded snapshots preserve the requested byte length.
    "p_02": lambda _: (
        isinstance(_["result"], bytes)
        and len(_["result"]) == (
            _["self"].SendScintilla(S.SCI_GETLENGTH)
            if _["span"] is None else _["span"][1] - _["span"][0]
        )
    ),
}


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


class _EditorRawRangesPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorRawRangesArgs], bool]
    p_02: Callable[[_EditorRawRangesArgs], bool]
    p_03: Callable[[_EditorRawRangesArgs], bool]


EDITOR_RAW_RANGES_PREDICATES: _EditorRawRangesPredicates = {
    # Native selection snapshot includes at least one caret.
    "p_01": lambda _: bool(_["result"]),
    # Snapshot has one pair per native selection.
    "p_02": lambda _: (
        len(_["result"]) == _["self"].SendScintilla(S.SCI_GETSELECTIONS)
    ),
    # Native selection endpoints are ordered and inside the document.
    "p_03": lambda _: within(
        _["result"], _["self"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
}


class _EditorRangesArgs(TypedDict):
    """Arguments used by editor ranges validators."""

    self: S
    result: list[Range]


class _EditorRangesPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorRangesArgs], bool]
    p_02: Callable[[_EditorRangesArgs], bool]
    p_03: Callable[[_EditorRangesArgs], bool]


EDITOR_RANGES_PREDICATES: _EditorRangesPredicates = {
    # Canonical selection endpoints are inside the document.
    "p_01": lambda _: within(
        _["result"], _["self"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Canonical ranges omit empty carets.
    "p_02": lambda _: all(a < b for a, b in _["result"]),
    # Canonical ranges never overlap or touch.
    "p_03": lambda _: all(a[1] < b[0] for a, b in pairwise(_["result"])),
}


class _EditorSetRangesArgs(TypedDict):
    """Arguments used by editor set ranges validators."""

    self: S
    ranges: Sequence[Range]


class _EditorSetRangesPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorSetRangesArgs], bool]
    p_02: Callable[[_EditorSetRangesArgs], bool]
    p_03: Callable[[_EditorSetRangesArgs], bool]
    p_04: Callable[[_EditorSetRangesArgs], bool]


EDITOR_SET_RANGES_PREDICATES: _EditorSetRangesPredicates = {
    # Native selection input is a reusable sequence.
    "p_01": lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Selection endpoints are valid document byte positions.
    "p_02": lambda _: within(
        _["ranges"], _["self"].SendScintilla(S.SCI_GETLENGTH)
    ),
    # Native stream selection retains at least one caret.
    "p_03": lambda _: _["self"].SendScintilla(S.SCI_GETSELECTIONS) >= 1,
    # Native selection mode is stream.
    "p_04": lambda _: (
        _["self"].SendScintilla(S.SCI_GETSELECTIONMODE) == S.SC_SEL_STREAM
    ),
}


class _EditorReplaceArgs(TypedDict):
    """Arguments used by editor replace validators."""

    self: S
    ranges: Sequence[Range]
    data: bytes


class _EditorReplacePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorReplaceArgs], bool]
    p_02: Callable[[_EditorReplaceArgs], bool]
    p_03: Callable[[_EditorReplaceArgs], bool]
    p_04: Callable[[_EditorReplaceArgs], bool]
    p_05: Callable[[_EditorReplaceArgs], bool]


EDITOR_REPLACE_PREDICATES: _EditorReplacePredicates = {
    # Replacement input is a reusable sequence.
    "p_01": lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Replacement ranges have ordered valid byte endpoints.
    "p_02": lambda _: within(
        _["ranges"], _["self"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Right-to-left edits require disjoint ascending ranges.
    "p_03": lambda _: all(a[1] <= b[0] for a, b in pairwise(_["ranges"])),
    # Replacement data is explicit bytes.
    "p_04": lambda _: isinstance(cast(object, _["data"]), bytes),
    # Replacement leaves at least one native caret.
    "p_05": lambda _: _["self"].SendScintilla(S.SCI_GETSELECTIONS) >= 1,
}


class _EditorDeleteArgs(TypedDict):
    """Arguments used by editor delete validators."""

    backwards: bool


class _EditorDeletePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorDeleteArgs], bool]


EDITOR_DELETE_PREDICATES: _EditorDeletePredicates = {
    # Deletion direction is a Boolean flag.
    "p_01": lambda _: isinstance(cast(object, _["backwards"]), bool),
}


class _EditorTypeArgs(TypedDict):
    """Arguments used by editor type validators."""

    text: str


class _EditorTypePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorTypeArgs], bool]
    p_02: Callable[[_EditorTypeArgs], bool]


EDITOR_TYPE_PREDICATES: _EditorTypePredicates = {
    # Typing receives Unicode text.
    "p_01": lambda _: isinstance(cast(object, _["text"]), str),
    # Typing text contains no unpaired surrogate code point.
    "p_02": lambda _: all(
        not 0xD800 <= ord(char) <= 0xDFFF for char in _["text"]
    ),
}


class _EditorMoveArgs(TypedDict):
    """Arguments used by editor move validators."""

    key: int
    extend: bool


class _EditorMovePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorMoveArgs], bool]
    p_02: Callable[[_EditorMoveArgs], bool]


EDITOR_MOVE_PREDICATES: _EditorMovePredicates = {
    # Cursor command is a supported native navigation key.
    "p_01": lambda _: _["key"] in NAVIGATION,
    # Selection extension is an explicit Boolean.
    "p_02": lambda _: isinstance(cast(object, _["extend"]), bool),
}


class _EditorFilterArgs(TypedDict):
    """Arguments used by editor filter validators."""

    a0: QtCore.QObject | None
    a1: QtCore.QEvent | None
    result: object


class _EditorFilterPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorFilterArgs], bool]
    p_02: Callable[[_EditorFilterArgs], bool]
    p_03: Callable[[_EditorFilterArgs], bool]
    p_04: Callable[[_EditorFilterArgs], bool]
    p_05: Callable[[_EditorFilterArgs], bool]
    p_06: Callable[[_EditorFilterArgs], bool]


EDITOR_FILTER_PREDICATES: _EditorFilterPredicates = {
    # Watched object is a Qt object or absent.
    "p_01": lambda _: (
        _["a0"] is None or isinstance(cast(object, _["a0"]), QtCore.QObject)
    ),
    # Delivered event is a Qt event or absent.
    "p_02": lambda _: (
        _["a1"] is None or isinstance(cast(object, _["a1"]), QtCore.QEvent)
    ),
    # Qt event filter returns a Boolean decision.
    "p_03": lambda _: isinstance(_["result"], bool),
    # Absent events are not consumed.
    "p_04": lambda _: _["a1"] is not None or _["result"] is False,
    # Context menus cannot fall through to native editing.
    "p_05": lambda _: (
        _["a1"] is None
        or _["a1"].type() != Event.ContextMenu
        or _["result"] is True
    ),
    # Key press callbacks cannot fall through to native binding.
    "p_06": lambda _: (
        not isinstance(_["a1"], QtGui.QKeyEvent)
        or _["a1"].type() != Event.KeyPress
        or _["result"] is True
    ),
}


class _EditorKeyArgs(TypedDict):
    """Arguments used by editor key validators."""

    event: QtGui.QKeyEvent


class _EditorKeyPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorKeyArgs], bool]
    p_02: Callable[[_EditorKeyArgs], bool]


EDITOR_KEY_PREDICATES: _EditorKeyPredicates = {
    # Keyboard routing receives a native key event.
    "p_01": lambda _: isinstance(cast(object, _["event"]), QtGui.QKeyEvent),
    # Routed key event is accepted even when ignored.
    "p_02": lambda _: _["event"].isAccepted(),
}
