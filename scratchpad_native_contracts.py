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
from ctypes import c_int
from operator import is_
from threading import current_thread, main_thread
from typing import TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_core import Range
from scratchpad_qt import QtCore, QtWidgets, S, sip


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


class _OriginArgs(TypedDict):
    """The source page for a clipboard or selection operation."""

    editor: S


class _OutcomeArgs(TypedDict):
    """Result namespace for a Boolean command."""

    result: object


WIDGET_PRE: tuple[
    Callable[[_WidgetArgs], bool],
    Callable[[_WidgetArgs], bool],
] = (
    # Native widget is still alive.
    lambda _: not sip.isdeleted(_["self"]),
    # Native widget belongs to the calling Qt thread.
    lambda _: _["self"].thread() == QtCore.QThread.currentThread(),
)


APP_PRE: tuple[
    Callable[[object], bool],
    Callable[[object], bool],
] = (
    # Qt application exists.
    lambda _: isinstance(
        QtWidgets.QApplication.instance(), QtWidgets.QApplication
    ),
    # Construction runs on the Qt application thread.
    lambda _: (
        (app := QtWidgets.QApplication.instance()) is not None
        and app.thread() == QtCore.QThread.currentThread()
    ),
)


ORIGIN_PRE: tuple[
    Callable[[_OriginArgs], bool],
    Callable[[_OriginArgs], bool],
] = (
    # Originating native editor is alive.
    lambda _: not sip.isdeleted(_["editor"]),
    # Originating editor belongs to the current Qt thread.
    lambda _: _["editor"].thread() == QtCore.QThread.currentThread(),
)


OUTCOME_POST: tuple[
    Callable[[_OutcomeArgs], bool],
] = (
    # Explicit Boolean command outcome.
    lambda _: isinstance(_["result"], bool),
)


class _EditorInitArgs(TypedDict):
    """Arguments used by editor init validators."""

    self: S
    dispatch: Callable[[str], bool]
    tab_container: QtWidgets.QTabWidget | None


EDITOR_INIT_PREDICATES: tuple[
    Callable[[_EditorInitArgs], bool],
    Callable[[_EditorInitArgs], bool],
    Callable[[_EditorInitArgs], bool],
    Callable[[_EditorInitArgs], bool],
    Callable[[_EditorInitArgs], bool],
    Callable[[_EditorInitArgs], bool],
] = (
    # Command dispatcher is callable.
    lambda _: callable(_["dispatch"]),
    # Editor is standalone or has a native tab owner.
    lambda _: (
        _["tab_container"] is None
        or isinstance(cast(object, _["tab_container"]), QtWidgets.QTabWidget)
    ),
    # Native document uses UTF-8 code page.
    lambda _: (
        _["self"].SendScintilla(S.SCI_GETCODEPAGE) == S.SC_CP_UTF8
    ),
    # Native undo collection is disabled.
    lambda _: not _["self"].SendScintilla(S.SCI_GETUNDOCOLLECTION),
    # Editor starts with no document text.
    lambda _: _["self"].SendScintilla(S.SCI_GETLENGTH) == 0,
    # Editor refuses native drops.
    lambda _: not _["self"].acceptDrops(),
)


class _EditorPaletteArgs(TypedDict):
    """Arguments used by editor palette validators."""

    self: S


EDITOR_PALETTE_PREDICATES: tuple[
    Callable[[_EditorPaletteArgs], bool],
    Callable[[_EditorPaletteArgs], bool],
    Callable[[_EditorPaletteArgs], bool],
] = (
    # Default style has a usable positive font size.
    lambda _: (
        _["self"].SendScintilla(S.SCI_STYLEGETSIZE, S.STYLE_DEFAULT) > 0
    ),
    # Default foreground uses a valid RGB COLORREF.
    lambda _: (
        0
        <= _["self"].SendScintilla(S.SCI_STYLEGETFORE, S.STYLE_DEFAULT)
        <= 0xFFFFFF
    ),
    # Default background uses a valid RGB COLORREF.
    lambda _: (
        0
        <= _["self"].SendScintilla(S.SCI_STYLEGETBACK, S.STYLE_DEFAULT)
        <= 0xFFFFFF
    ),
)


class _MainArgs(TypedDict):
    """Arguments used by main validators."""

    result: object


MAIN_PREDICATES: tuple[
    Callable[[_MainArgs], bool],
    Callable[[_MainArgs], bool],
    Callable[[_MainArgs], bool],
    Callable[[_MainArgs], bool],
    Callable[[_MainArgs], bool],
    Callable[[_MainArgs], bool],
    Callable[[_MainArgs], bool],
] = (
    # Entry point starts without an existing Qt application.
    lambda _: QtCore.QCoreApplication.instance() is None,
    # Process has an executable argument.
    lambda _: bool(sys.argv),
    # Executable argument is a string.
    lambda _: isinstance(cast(object, sys.argv[0]), str),
    # Qt exit status is an integer.
    lambda _: is_(type(_["result"]), int),
    # Native application construction must occur on Python's main thread.
    lambda _: current_thread() is main_thread(),
    # Process arguments must be a sequence of arguments, not a single path.
    lambda _: (
        isinstance(cast(object, sys.argv), Sequence)
        and not isinstance(cast(object, sys.argv), (str, bytes))
    ),
    # Qt's exec() returns a native C++ int, not an arbitrary-size Python int.
    lambda _: (
        isinstance(_["result"], int)
        and c_int(_["result"]).value == _["result"]
    ),
)
