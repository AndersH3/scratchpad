# Native Scintilla document, editing and event-filter contract groups.
"""Read-only Deal predicates for the editor's concrete native operations."""

from collections.abc import Callable, Sequence
from itertools import pairwise
from operator import is_
from typing import TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_core import Range
from scratchpad_keys import NAVIGATION
from scratchpad_native_contracts import OUTCOME_POST, live_widget, within
from scratchpad_qt import Event, QtCore, QtGui, S


class _EditorLengthArgs(TypedDict):
    """Arguments used by editor length validators."""

    result: object


class _EditorLengthPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorLengthArgs], bool]
    p_02: Callable[[_EditorLengthArgs], bool]


_EDITOR_LENGTH_PREDICATES: _EditorLengthPredicates = {
    # Native byte length is an integer.
    "p_01": lambda _: is_(type(_["result"]), int),
    # Native document length is nonnegative.
    "p_02": lambda _: isinstance(_["result"], int) and _["result"] >= 0,
}


editor_length = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Native byte length is an integer.
    deal.ensure(
        _EDITOR_LENGTH_PREDICATES["p_01"],
        message="native byte length is an integer",
    ),
    # Native document length is nonnegative.
    deal.ensure(
        _EDITOR_LENGTH_PREDICATES["p_02"],
        message="native document length is nonnegative",
    ),
)


class _EditorContentsArgs(TypedDict):
    """Arguments used by editor contents validators."""

    self: S
    result: object


class _EditorContentsPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorContentsArgs], bool]
    p_02: Callable[[_EditorContentsArgs], bool]


_EDITOR_CONTENTS_PREDICATES: _EditorContentsPredicates = {
    # Document snapshot is immutable bytes.
    "p_01": lambda _: isinstance(_["result"], bytes),
    # Snapshot preserves the complete native byte length.
    "p_02": lambda _: (
        isinstance(_["result"], bytes)
        and len(_["result"]) == _["self"].SendScintilla(S.SCI_GETLENGTH)
    ),
}


editor_contents = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Document snapshot is immutable bytes.
    deal.ensure(
        _EDITOR_CONTENTS_PREDICATES["p_01"],
        message="document snapshot is immutable bytes",
    ),
    # Snapshot preserves the complete native byte length.
    deal.ensure(
        _EDITOR_CONTENTS_PREDICATES["p_02"],
        message="snapshot preserves the complete native byte length",
    ),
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


_EDITOR_RAW_RANGES_PREDICATES: _EditorRawRangesPredicates = {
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


editor_raw_ranges = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Native selection snapshot includes at least one caret.
    deal.ensure(
        _EDITOR_RAW_RANGES_PREDICATES["p_01"],
        message="native selection snapshot includes at least one caret",
    ),
    # Snapshot has one pair per native selection.
    deal.ensure(
        _EDITOR_RAW_RANGES_PREDICATES["p_02"],
        message="snapshot has one pair per native selection",
    ),
    # Native selection endpoints are ordered and inside the document.
    deal.ensure(
        _EDITOR_RAW_RANGES_PREDICATES["p_03"],
        message=("native selection endpoints are ordered and inside "
                 "the document"),
    ),
)


class _EditorRangesArgs(TypedDict):
    """Arguments used by editor ranges validators."""

    self: S
    result: list[Range]


class _EditorRangesPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorRangesArgs], bool]
    p_02: Callable[[_EditorRangesArgs], bool]
    p_03: Callable[[_EditorRangesArgs], bool]


_EDITOR_RANGES_PREDICATES: _EditorRangesPredicates = {
    # Canonical selection endpoints are inside the document.
    "p_01": lambda _: within(
        _["result"], _["self"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Canonical ranges omit empty carets.
    "p_02": lambda _: all(a < b for a, b in _["result"]),
    # Canonical ranges never overlap or touch.
    "p_03": lambda _: all(a[1] < b[0] for a, b in pairwise(_["result"])),
}


editor_ranges = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Canonical selection endpoints are inside the document.
    deal.ensure(
        _EDITOR_RANGES_PREDICATES["p_01"],
        message="canonical selection endpoints are inside the document",
    ),
    # Canonical ranges omit empty carets.
    deal.ensure(
        _EDITOR_RANGES_PREDICATES["p_02"],
        message="canonical ranges omit empty carets",
    ),
    # Canonical ranges never overlap or touch.
    deal.ensure(
        _EDITOR_RANGES_PREDICATES["p_03"],
        message="canonical ranges never overlap or touch",
    ),
)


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


_EDITOR_SET_RANGES_PREDICATES: _EditorSetRangesPredicates = {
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


editor_set_ranges = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Native selection input is a reusable sequence.
    deal.pre(
        _EDITOR_SET_RANGES_PREDICATES["p_01"],
        message="native selection input is a reusable sequence",
    ),
    # Selection endpoints are valid document byte positions.
    deal.pre(
        _EDITOR_SET_RANGES_PREDICATES["p_02"],
        message="selection endpoints are valid document byte positions",
    ),
    # Native stream selection retains at least one caret.
    deal.ensure(
        _EDITOR_SET_RANGES_PREDICATES["p_03"],
        message="native stream selection retains at least one caret",
    ),
    # Native selection mode is stream.
    deal.ensure(
        _EDITOR_SET_RANGES_PREDICATES["p_04"],
        message="native selection mode is stream",
    ),
)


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


_EDITOR_REPLACE_PREDICATES: _EditorReplacePredicates = {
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


editor_replace = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Replacement input is a reusable sequence.
    deal.pre(
        _EDITOR_REPLACE_PREDICATES["p_01"],
        message="replacement input is a reusable sequence",
    ),
    # Replacement ranges have ordered valid byte endpoints.
    deal.pre(
        _EDITOR_REPLACE_PREDICATES["p_02"],
        message="replacement ranges have ordered valid byte endpoints",
    ),
    # Right-to-left edits require disjoint ascending ranges.
    deal.pre(
        _EDITOR_REPLACE_PREDICATES["p_03"],
        message="right-to-left edits require disjoint ascending ranges",
    ),
    # Replacement data is explicit bytes.
    deal.pre(
        _EDITOR_REPLACE_PREDICATES["p_04"],
        message="replacement data is explicit bytes",
    ),
    # Replacement leaves at least one native caret.
    deal.ensure(
        _EDITOR_REPLACE_PREDICATES["p_05"],
        message="replacement leaves at least one native caret",
    ),
)


class _EditorDeleteArgs(TypedDict):
    """Arguments used by editor delete validators."""

    backwards: bool


class _EditorDeletePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorDeleteArgs], bool]


_EDITOR_DELETE_PREDICATES: _EditorDeletePredicates = {
    # Deletion direction is a Boolean flag.
    "p_01": lambda _: isinstance(cast(object, _["backwards"]), bool),
}


editor_delete = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Deletion direction is a Boolean flag.
    deal.pre(
        _EDITOR_DELETE_PREDICATES["p_01"],
        message="deletion direction is a Boolean flag",
    ),
    # Explicit Boolean command outcome.
    deal.ensure(
        OUTCOME_POST["p_01"], message="explicit Boolean command outcome"
    ),
)


class _EditorTypeArgs(TypedDict):
    """Arguments used by editor type validators."""

    text: str


class _EditorTypePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorTypeArgs], bool]
    p_02: Callable[[_EditorTypeArgs], bool]


_EDITOR_TYPE_PREDICATES: _EditorTypePredicates = {
    # Typing receives Unicode text.
    "p_01": lambda _: isinstance(cast(object, _["text"]), str),
    # Typing text contains no unpaired surrogate code point.
    "p_02": lambda _: all(
        not 0xD800 <= ord(char) <= 0xDFFF for char in _["text"]
    ),
}


editor_type = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Typing receives Unicode text.
    deal.pre(
        _EDITOR_TYPE_PREDICATES["p_01"], message="typing receives Unicode text"
    ),
    # Typing text contains no unpaired surrogate code point.
    deal.pre(
        _EDITOR_TYPE_PREDICATES["p_02"],
        message="typing text contains no unpaired surrogate code point",
    ),
)


class _EditorMoveArgs(TypedDict):
    """Arguments used by editor move validators."""

    key: int
    extend: bool


class _EditorMovePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorMoveArgs], bool]
    p_02: Callable[[_EditorMoveArgs], bool]


_EDITOR_MOVE_PREDICATES: _EditorMovePredicates = {
    # Cursor command is a supported native navigation key.
    "p_01": lambda _: _["key"] in NAVIGATION,
    # Selection extension is an explicit Boolean.
    "p_02": lambda _: isinstance(cast(object, _["extend"]), bool),
}


editor_move = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Cursor command is a supported native navigation key.
    deal.pre(
        _EDITOR_MOVE_PREDICATES["p_01"],
        message="cursor command is a supported native navigation key",
    ),
    # Selection extension is an explicit Boolean.
    deal.pre(
        _EDITOR_MOVE_PREDICATES["p_02"],
        message="selection extension is an explicit Boolean",
    ),
)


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


_EDITOR_FILTER_PREDICATES: _EditorFilterPredicates = {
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


editor_filter = deal.chain(
    # Watched object is a Qt object or absent.
    deal.pre(
        _EDITOR_FILTER_PREDICATES["p_01"],
        message="watched object is a Qt object or absent",
    ),
    # Delivered event is a Qt event or absent.
    deal.pre(
        _EDITOR_FILTER_PREDICATES["p_02"],
        message="delivered event is a Qt event or absent",
    ),
    # Qt event filter returns a Boolean decision.
    deal.ensure(
        _EDITOR_FILTER_PREDICATES["p_03"],
        message="Qt event filter returns a Boolean decision",
    ),
    # Absent events are not consumed.
    deal.ensure(
        _EDITOR_FILTER_PREDICATES["p_04"],
        message="absent events are not consumed",
    ),
    # Context menus cannot fall through to native editing.
    deal.ensure(
        _EDITOR_FILTER_PREDICATES["p_05"],
        message="context menus cannot fall through to native editing",
    ),
    # Key press callbacks cannot fall through to native binding.
    deal.ensure(
        _EDITOR_FILTER_PREDICATES["p_06"],
        message="key press callbacks cannot fall through to native binding",
    ),
)


class _EditorKeyArgs(TypedDict):
    """Arguments used by editor key validators."""

    event: QtGui.QKeyEvent


class _EditorKeyPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorKeyArgs], bool]
    p_02: Callable[[_EditorKeyArgs], bool]


_EDITOR_KEY_PREDICATES: _EditorKeyPredicates = {
    # Keyboard routing receives a native key event.
    "p_01": lambda _: isinstance(cast(object, _["event"]), QtGui.QKeyEvent),
    # Routed key event is accepted even when ignored.
    "p_02": lambda _: _["event"].isAccepted(),
}


editor_key = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Keyboard routing receives a native key event.
    deal.pre(
        _EDITOR_KEY_PREDICATES["p_01"],
        message="keyboard routing receives a native key event",
    ),
    # Routed key event is accepted even when ignored.
    deal.ensure(
        _EDITOR_KEY_PREDICATES["p_02"],
        message="routed key event is accepted even when ignored",
    ),
)
