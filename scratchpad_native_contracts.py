# Typed native Qt adapter contract predicates; no application dispatch.
"""Short-signature Deal validators for native adapter boundaries.

Each protocol describes just the named arguments that Deal binds from the
original callable. Named validators carry direct contracts; Deal suspends
nested validation. Qt state is inspected only on its owning thread; no
validator reads or writes clipboard contents.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from operator import is_
from typing import TYPE_CHECKING, TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_core import Range
from scratchpad_qt import QtCore, QtGui, QtWidgets, S, sip

if TYPE_CHECKING:
    from scratchpad_types import ClipboardState


class _WithinSpec(TypedDict):
    """Deal argument namespace for within."""

    ranges: Sequence[Range]
    length: int
    ordered: bool
    result: bool


_WITHIN_CHECKS: tuple[Callable[[_WithinSpec], bool], ...] = (
    # Require ranges to be Sequence.
    lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Require a built-in integer length.
    lambda _: is_(type(_["length"]), int),
    # Require nonnegative length.
    lambda _: _["length"] >= 0,
    # Require ordered to be bool.
    lambda _: isinstance(cast(object, _["ordered"]), bool),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # Empty selection has no invalid endpoint.
    lambda _: bool(_["ranges"]) or _["result"],
    # Reject non-tuple entries.
    lambda _: (
        all(isinstance(cast(object, p), tuple) for p in _["ranges"])
        or not _["result"]
    ),
    # Reject pairs with incorrect arity.
    lambda _: (
        all(
            len(cast(tuple[object, ...], p)) == 2
            for p in _["ranges"]
            if isinstance(cast(object, p), tuple)
        )
        or not _["result"]
    ),
    # Reject Boolean or subclass endpoint values.
    lambda _: (
        all(
            is_(type(v), int)
            for pair in _["ranges"]
            if isinstance(cast(object, pair), tuple)
            for v in pair
        )
        or not _["result"]
    ),
    # Reject negative integer endpoints.
    lambda _: (
        all(
            v >= 0
            for pair in _["ranges"]
            if isinstance(cast(object, pair), tuple)
            for v in pair
            if is_(type(v), int)
        )
        or not _["result"]
    ),
    # Reject endpoints beyond the document.
    lambda _: (
        all(
            v <= _["length"]
            for pair in _["ranges"]
            if isinstance(cast(object, pair), tuple)
            for v in pair
            if is_(type(v), int)
        )
        or not _["result"]
    ),
    # Reject backward pairs in ordered mode.
    lambda _: (
        not _["ordered"]
        or all(
            pair[0] <= pair[1]
            for pair in _["ranges"]
            if isinstance(cast(object, pair), tuple)
            and len(pair) == 2
            and all(is_(type(v), int) for v in pair)
        )
        or not _["result"]
    ),
    # Accept a snapshot of valid endpoints in the requested orientation.
    lambda _: (
        _["result"]
        or not all(
            isinstance(cast(object, pair), tuple)
            and len(cast(tuple[object, ...], pair)) == 2
            and all(is_(type(v), int) and 0 <= v <= _["length"] for v in pair)
            and (not _["ordered"] or pair[0] <= pair[1])
            for pair in _["ranges"]
        )
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# Accept a snapshot of valid endpoints in the requested orientation.
@deal.ensure(
    _WITHIN_CHECKS[12],
    message="accept valid endpoints in the requested orientation",
)
# Reject backward pairs in ordered mode.
@deal.ensure(
    _WITHIN_CHECKS[11],
    message="reject backward pairs in ordered mode",
)
# Reject endpoints beyond the document.
@deal.ensure(
    _WITHIN_CHECKS[10],
    message="reject endpoints beyond the document",
)
# Reject negative integer endpoints.
@deal.ensure(
    _WITHIN_CHECKS[9],
    message="reject negative integer endpoints",
)
# Reject Boolean or subclass endpoint values.
@deal.ensure(
    _WITHIN_CHECKS[8],
    message="reject boolean or subclass endpoint values",
)
# Reject pairs with incorrect arity.
@deal.ensure(
    _WITHIN_CHECKS[7],
    message="reject pairs with incorrect arity",
)
# Reject non-tuple entries.
@deal.ensure(
    _WITHIN_CHECKS[6],
    message="reject non-tuple entries",
)
# Empty selection has no invalid endpoint.
@deal.ensure(
    _WITHIN_CHECKS[5],
    message="empty selection has no invalid endpoint",
)
# Return an actual Boolean.
@deal.ensure(
    _WITHIN_CHECKS[4],
    message="return an actual boolean",
)
# Require ordered to be bool.
@deal.pre(
    _WITHIN_CHECKS[3],
    message="require ordered to be bool",
)
# Require nonnegative length.
@deal.pre(
    _WITHIN_CHECKS[2],
    message="require nonnegative length",
)
# Require a built-in integer length.
@deal.pre(
    _WITHIN_CHECKS[1],
    message="require a built-in integer length",
)
# Require ranges to be Sequence.
@deal.pre(
    _WITHIN_CHECKS[0],
    message="require ranges to be sequence",
)
# Validate reusable endpoint pairs without converting or clamping coordinates.
def within(
    ranges: Sequence[Range], length: int, *, ordered: bool = False
) -> bool:
    """Require actual integer endpoints within the current byte document."""
    for pair in ranges:
        if (
            not isinstance(cast(object, pair), tuple)
            or len(cast(tuple[object, ...], pair)) != 2
        ):
            return False
        a, b = pair
        if not (
            is_(type(a), int)
            and is_(type(b), int)
            and 0 <= a <= length
            and 0 <= b <= length
            and (not ordered or a <= b)
        ):
            return False
    return True


class _WidgetArgs(TypedDict):
    """Native widget included in a bound method's Deal arguments."""

    self: QtWidgets.QWidget


class _ClipboardArgs(TypedDict):
    """Clipboard adapter included in a bound method's Deal arguments."""

    self: ClipboardState


class _OriginArgs(TypedDict):
    """The source page for a clipboard or selection operation."""

    editor: S


class _OutcomeArgs(TypedDict):
    """Result namespace for a Boolean command."""

    result: object


class _WidgetPrePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WidgetArgs], bool]
    p_02: Callable[[_WidgetArgs], bool]


WIDGET_PRE: _WidgetPrePredicates = {
    # Native widget is still alive.
    "p_01": lambda _: not sip.isdeleted(_["self"]),
    # Native widget belongs to the calling Qt thread.
    "p_02": lambda _: _["self"].thread() == QtCore.QThread.currentThread(),
}


class _AppPrePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[object], bool]
    p_02: Callable[[object], bool]


APP_PRE: _AppPrePredicates = {
    # Qt application exists.
    "p_01": lambda _: isinstance(
        QtWidgets.QApplication.instance(), QtWidgets.QApplication
    ),
    # Construction runs on the Qt application thread.
    "p_02": lambda _: (
        (app := QtWidgets.QApplication.instance()) is not None
        and app.thread() == QtCore.QThread.currentThread()
    ),
}


class _ClipboardPrePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_ClipboardArgs], bool]
    p_02: Callable[[_ClipboardArgs], bool]


CLIPBOARD_PRE: _ClipboardPrePredicates = {
    # Clipboard handle is still alive.
    "p_01": lambda _: not sip.isdeleted(_["self"].qt),
    # Clipboard access runs on its owner thread.
    "p_02": lambda _: _["self"].qt.thread() == QtCore.QThread.currentThread(),
}


class _OriginPrePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_OriginArgs], bool]
    p_02: Callable[[_OriginArgs], bool]


ORIGIN_PRE: _OriginPrePredicates = {
    # Originating native editor is alive.
    "p_01": lambda _: not sip.isdeleted(_["editor"]),
    # Originating editor belongs to the current Qt thread.
    "p_02": lambda _: _["editor"].thread() == QtCore.QThread.currentThread(),
}


class _OutcomePostPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_OutcomeArgs], bool]


OUTCOME_POST: _OutcomePostPredicates = {
    # Explicit Boolean command outcome.
    "p_01": lambda _: isinstance(_["result"], bool),
}


class _ClipboardInitArgs(TypedDict):
    """Arguments used by clipboard init validators."""

    self: ClipboardState


class _ClipboardInitPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_ClipboardInitArgs], bool]
    p_02: Callable[[_ClipboardInitArgs], bool]
    p_03: Callable[[_ClipboardInitArgs], bool]


CLIPBOARD_INIT_PREDICATES: _ClipboardInitPredicates = {
    # Constructor acquires a native QClipboard.
    "p_01": lambda _: isinstance(cast(object, _["self"].qt), QtGui.QClipboard),
    # Constructed clipboard handle is live.
    "p_02": lambda _: not sip.isdeleted(_["self"].qt),
    # Constructed clipboard belongs to the Qt application thread.
    "p_03": lambda _: _["self"].qt.thread() == QtCore.QThread.currentThread(),
}


class _ClipboardReadArgs(TypedDict):
    """Arguments used by clipboard read validators."""

    result: object


class _ClipboardReadPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_ClipboardReadArgs], bool]
    p_02: Callable[[_ClipboardReadArgs], bool]


CLIPBOARD_READ_PREDICATES: _ClipboardReadPredicates = {
    # Clipboard read returns bytes or the nontext sentinel.
    "p_01": lambda _: _["result"] is None or isinstance(_["result"], bytes),
    # Textual clipboard data is valid UTF-8.
    "p_02": lambda _: (
        _["result"] is None
        or isinstance(_["result"], bytes)
        and _["result"].decode("utf-8", "replace").encode("utf-8")
        == _["result"]
    ),
}


class _ClipboardWriteArgs(TypedDict):
    """Arguments used by clipboard write validators."""

    data: bytes


class _ClipboardWritePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_ClipboardWriteArgs], bool]
    p_02: Callable[[_ClipboardWriteArgs], bool]


CLIPBOARD_WRITE_PREDICATES: _ClipboardWritePredicates = {
    # Clipboard write uses a byte payload.
    "p_01": lambda _: isinstance(cast(object, _["data"]), bytes),
    # Clipboard payload can be decoded without loss.
    "p_02": lambda _: (
        _["data"].decode("utf-8", "replace").encode("utf-8") == _["data"]
    ),
}


class _EditorInitArgs(TypedDict):
    """Arguments used by editor init validators."""

    self: S
    dispatch: Callable[[str], bool]
    tab_container: QtWidgets.QTabWidget | None


class _EditorInitPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorInitArgs], bool]
    p_02: Callable[[_EditorInitArgs], bool]
    p_03: Callable[[_EditorInitArgs], bool]
    p_04: Callable[[_EditorInitArgs], bool]
    p_05: Callable[[_EditorInitArgs], bool]
    p_06: Callable[[_EditorInitArgs], bool]


EDITOR_INIT_PREDICATES: _EditorInitPredicates = {
    # Command dispatcher is callable.
    "p_01": lambda _: callable(_["dispatch"]),
    # Editor is standalone or has a native tab owner.
    "p_02": lambda _: (
        _["tab_container"] is None
        or isinstance(cast(object, _["tab_container"]), QtWidgets.QTabWidget)
    ),
    # Native document uses UTF-8 code page.
    "p_03": lambda _: (
        _["self"].SendScintilla(S.SCI_GETCODEPAGE) == S.SC_CP_UTF8
    ),
    # Native undo collection is disabled.
    "p_04": lambda _: not _["self"].SendScintilla(S.SCI_GETUNDOCOLLECTION),
    # Editor starts with no document text.
    "p_05": lambda _: _["self"].SendScintilla(S.SCI_GETLENGTH) == 0,
    # Editor refuses native drops.
    "p_06": lambda _: not _["self"].acceptDrops(),
}


class _EditorPaletteArgs(TypedDict):
    """Arguments used by editor palette validators."""

    self: S


class _EditorPalettePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorPaletteArgs], bool]
    p_02: Callable[[_EditorPaletteArgs], bool]
    p_03: Callable[[_EditorPaletteArgs], bool]


EDITOR_PALETTE_PREDICATES: _EditorPalettePredicates = {
    # Default style has a usable positive font size.
    "p_01": lambda _: (
        _["self"].SendScintilla(S.SCI_STYLEGETSIZE, S.STYLE_DEFAULT) > 0
    ),
    # Default foreground uses a valid RGB COLORREF.
    "p_02": lambda _: (
        0
        <= _["self"].SendScintilla(S.SCI_STYLEGETFORE, S.STYLE_DEFAULT)
        <= 0xFFFFFF
    ),
    # Default background uses a valid RGB COLORREF.
    "p_03": lambda _: (
        0
        <= _["self"].SendScintilla(S.SCI_STYLEGETBACK, S.STYLE_DEFAULT)
        <= 0xFFFFFF
    ),
}


class _MainArgs(TypedDict):
    """Arguments used by main validators."""

    result: object


class _MainPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_MainArgs], bool]
    p_02: Callable[[_MainArgs], bool]
    p_03: Callable[[_MainArgs], bool]
    p_04: Callable[[_MainArgs], bool]


MAIN_PREDICATES: _MainPredicates = {
    # Entry point starts without an existing Qt application.
    "p_01": lambda _: QtCore.QCoreApplication.instance() is None,
    # Process has an executable argument.
    "p_02": lambda _: bool(sys.argv),
    # Executable argument is a string.
    "p_03": lambda _: isinstance(cast(object, sys.argv[0]), str),
    # Qt exit status is an integer.
    "p_04": lambda _: is_(type(_["result"]), int),
}
