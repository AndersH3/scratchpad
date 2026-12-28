# Typed native Qt adapter contract predicates; no application dispatch.
"""Short-signature Deal validators for native adapter boundaries.

Each protocol describes just the named arguments that Deal binds from the
original callable. Validators are not separately contracted: Deal suspends
nested validation. Qt state is inspected only on its owning thread and no
validator reads or writes clipboard contents.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from operator import is_
from typing import Protocol, TypedDict, cast

from scratchpad_core import Range
from scratchpad_qt import QtCore, QtGui, QtWidgets, S, sip


# Check QApplication rather than permitting native operations before startup.
def application_exists() -> bool:
    """Return whether a GUI application exists."""
    return isinstance(
        QtWidgets.QApplication.instance(), QtWidgets.QApplication
    )


# Qt widget construction and clipboard operations must use the GUI thread.
def application_thread() -> bool:
    """Compare the current thread against the application's affinity."""
    app = QtWidgets.QApplication.instance()
    return app is not None and app.thread() == QtCore.QThread.currentThread()


# Validate UTF-8 without querying or changing the system clipboard.
def utf8(data: bytes) -> bool:
    """Distinguish decodable native text from arbitrary bytes."""
    try:
        _ = data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


# Validate reusable endpoint pairs without converting or clamping coordinates.
def within(
    ranges: Sequence[Range], length: int, *, ordered: bool = False
) -> bool:
    """Require actual integer endpoints within the current byte document."""
    for pair in ranges:
        if not isinstance(cast(object, pair), tuple) or len(
            cast(tuple[object, ...], pair)
        ) != 2:
            return False
        a, b = pair
        if not (
            is_(type(a), int) and is_(type(b), int)
            and 0 <= a <= length and 0 <= b <= length
            and (not ordered or a <= b)
        ):
            return False
    return True


class ClipboardAccess(Protocol):
    """Text clipboard boundary shared with the in-memory test double."""

    # Separate unavailable non-text data from an empty textual clipboard.
    def read(self) -> bytes | None:
        """Return text bytes, or None for a non-text clipboard."""
        raise NotImplementedError

    # Make success observable before callers commit destructive document edits.
    def write(self, data: bytes) -> bool:
        """Return whether the requested clipboard write succeeded."""
        raise NotImplementedError


class ClipboardState(ClipboardAccess, Protocol):
    """Native clipboard handle exposed by the concrete adapter."""

    @property
    # Expose the native clipboard instance for read-only lifecycle checks.
    def qt(self) -> QtGui.QClipboard:
        """Native clipboard handle."""
        raise NotImplementedError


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
    "p_01": lambda _: application_exists(),
    # Construction runs on the Qt application thread.
    "p_02": lambda _: application_thread(),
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
        and utf8(_["result"])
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
    "p_02": lambda _: utf8(_["data"]),
}


class _EditorInitArgs(TypedDict):
    """Arguments used by editor init validators."""

    self: S
    dispatch: Callable[[str], bool]
    is_active: Callable[[], bool] | None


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
    # Active-page predicate is callable or absent.
    "p_02": lambda _: _["is_active"] is None or callable(_["is_active"]),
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


class _PaletteColorArgs(TypedDict):
    """Arguments used by palette color validators."""

    palette: QtGui.QPalette
    which: QtGui.QPalette.ColorRole
    result: object


class _PaletteColorPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_PaletteColorArgs], bool]
    p_02: Callable[[_PaletteColorArgs], bool]
    p_03: Callable[[_PaletteColorArgs], bool]
    p_04: Callable[[_PaletteColorArgs], bool]
    p_05: Callable[[_PaletteColorArgs], bool]
    p_06: Callable[[_PaletteColorArgs], bool]


PALETTE_COLOR_PREDICATES: _PaletteColorPredicates = {
    # Palette conversion requires a Qt palette.
    "p_01": lambda _: isinstance(cast(object, _["palette"]), QtGui.QPalette),
    # Color lookup requires a Qt palette role.
    "p_02": lambda _: isinstance(
        cast(object, _["which"]), QtGui.QPalette.ColorRole
    ),
    # COLORREF fits its unsigned 24-bit representation.
    "p_03": lambda _: (
        isinstance(_["result"], int) and 0 <= _["result"] <= 0xFFFFFF
    ),
    # Low COLORREF byte is the red channel.
    "p_04": lambda _: (
        isinstance(_["result"], int)
        and _["result"] & 0xFF == _["palette"].color(_["which"]).red()
    ),
    # Middle COLORREF byte is the green channel.
    "p_05": lambda _: (
        isinstance(_["result"], int)
        and _["result"] >> 8 & 0xFF == _["palette"].color(_["which"]).green()
    ),
    # High COLORREF byte is the blue channel.
    "p_06": lambda _: (
        isinstance(_["result"], int)
        and _["result"] >> 16 & 0xFF == _["palette"].color(_["which"]).blue()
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
