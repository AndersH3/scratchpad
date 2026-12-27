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
from typing import Protocol, TypedDict, TypeVar, cast

import scratchpad_contracts as deal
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


_F = TypeVar("_F", bound=Callable[..., object])


# Create independent application lifecycle contracts for each constructor.
def applying_on_gui_thread(func: _F) -> _F:
    """Attach fresh application-existence and owner-thread checks."""
    return deal.chain(
        # Require the QApplication before constructing native objects.
        deal.pre(APP_PRE["p_01"], message="Qt application exists"),
        # Construction must occur on the application's owning thread.
        deal.pre(
            APP_PRE["p_02"],
            message="construction runs on the Qt application thread",
        ),
    )(func)


# Create fresh lifecycle contracts; Deal binds each validator to a function.
def live_widget(func: _F) -> _F:
    """Require an existing application and a live owner-thread widget."""
    return deal.chain(
        # Native widget calls require a GUI application.
        deal.pre(APP_PRE["p_01"], message="Qt application exists"),
        # Reject a destroyed SIP wrapper before other native method calls.
        deal.pre(WIDGET_PRE["p_01"], message="native widget is still alive"),
        # Prevent accesses from the wrong Qt thread.
        deal.pre(
            WIDGET_PRE["p_02"],
            message="native widget belongs to the calling Qt thread",
        ),
    )(func)


# Attach independent clipboard lifecycle constraints without reading data.
def live_clipboard(func: _F) -> _F:
    """Require the existing native clipboard on its own Qt thread."""
    return deal.chain(
        # The clipboard belongs to a live QApplication.
        deal.pre(APP_PRE["p_01"], message="Qt application exists"),
        # Reject a deleted clipboard handle before native methods.
        deal.pre(
            CLIPBOARD_PRE["p_01"], message="clipboard handle is still alive"
        ),
        # Access clipboard state only on its Qt owner thread.
        deal.pre(
            CLIPBOARD_PRE["p_02"],
            message="clipboard access runs on its owner thread",
        ),
    )(func)


# Protect the originating editor independently of the window lifecycle.
def live_origin(func: _F) -> _F:
    """Ensure the captured editor is live and owner-thread accessible."""
    return deal.chain(
        # Avoid stale native pages during clipboard command orchestration.
        deal.pre(
            ORIGIN_PRE["p_01"], message="originating native editor is alive"
        ),
        # Only its native owner thread may inspect the editor.
        deal.pre(
            ORIGIN_PRE["p_02"],
            message="originating editor belongs to the current Qt thread",
        ),
    )(func)


class _ClipboardInitArgs(TypedDict):
    """Arguments used by clipboard init validators."""

    self: ClipboardState


class _ClipboardInitPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_ClipboardInitArgs], bool]
    p_02: Callable[[_ClipboardInitArgs], bool]
    p_03: Callable[[_ClipboardInitArgs], bool]


_CLIPBOARD_INIT_PREDICATES: _ClipboardInitPredicates = {
    # Constructor acquires a native QClipboard.
    "p_01": lambda _: isinstance(cast(object, _["self"].qt), QtGui.QClipboard),
    # Constructed clipboard handle is live.
    "p_02": lambda _: not sip.isdeleted(_["self"].qt),
    # Constructed clipboard belongs to the Qt application thread.
    "p_03": lambda _: _["self"].qt.thread() == QtCore.QThread.currentThread(),
}


clipboard_init = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    applying_on_gui_thread,
    # Constructor acquires a native QClipboard.
    deal.ensure(
        _CLIPBOARD_INIT_PREDICATES["p_01"],
        message="constructor acquires a native QClipboard",
    ),
    # Constructed clipboard handle is live.
    deal.ensure(
        _CLIPBOARD_INIT_PREDICATES["p_02"],
        message="constructed clipboard handle is live",
    ),
    # Constructed clipboard belongs to the Qt application thread.
    deal.ensure(
        _CLIPBOARD_INIT_PREDICATES["p_03"],
        message="constructed clipboard belongs to the Qt application thread",
    ),
)


class _ClipboardReadArgs(TypedDict):
    """Arguments used by clipboard read validators."""

    result: object


class _ClipboardReadPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_ClipboardReadArgs], bool]
    p_02: Callable[[_ClipboardReadArgs], bool]


_CLIPBOARD_READ_PREDICATES: _ClipboardReadPredicates = {
    # Clipboard read returns bytes or the nontext sentinel.
    "p_01": lambda _: _["result"] is None or isinstance(_["result"], bytes),
    # Textual clipboard data is valid UTF-8.
    "p_02": lambda _: (
        _["result"] is None
        or isinstance(_["result"], bytes)
        and utf8(_["result"])
    ),
}


clipboard_read = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_clipboard,
    # Clipboard read returns bytes or the nontext sentinel.
    deal.ensure(
        _CLIPBOARD_READ_PREDICATES["p_01"],
        message="clipboard read returns bytes or the nontext sentinel",
    ),
    # Textual clipboard data is valid UTF-8.
    deal.ensure(
        _CLIPBOARD_READ_PREDICATES["p_02"],
        message="textual clipboard data is valid UTF-8",
    ),
)


class _ClipboardWriteArgs(TypedDict):
    """Arguments used by clipboard write validators."""

    data: bytes


class _ClipboardWritePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_ClipboardWriteArgs], bool]
    p_02: Callable[[_ClipboardWriteArgs], bool]


_CLIPBOARD_WRITE_PREDICATES: _ClipboardWritePredicates = {
    # Clipboard write uses a byte payload.
    "p_01": lambda _: isinstance(cast(object, _["data"]), bytes),
    # Clipboard payload can be decoded without loss.
    "p_02": lambda _: utf8(_["data"]),
}


clipboard_write = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_clipboard,
    # Clipboard write uses a byte payload.
    deal.pre(
        _CLIPBOARD_WRITE_PREDICATES["p_01"],
        message="clipboard write uses a byte payload",
    ),
    # Clipboard payload can be decoded without loss.
    deal.pre(
        _CLIPBOARD_WRITE_PREDICATES["p_02"],
        message="clipboard payload can be decoded without loss",
    ),
    # Explicit Boolean command outcome.
    deal.ensure(
        OUTCOME_POST["p_01"], message="explicit Boolean command outcome"
    ),
)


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


_EDITOR_INIT_PREDICATES: _EditorInitPredicates = {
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


editor_init = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    applying_on_gui_thread,
    # Command dispatcher is callable.
    deal.pre(
        _EDITOR_INIT_PREDICATES["p_01"],
        message="command dispatcher is callable",
    ),
    # Active-page predicate is callable or absent.
    deal.pre(
        _EDITOR_INIT_PREDICATES["p_02"],
        message="active-page predicate is callable or absent",
    ),
    # Native document uses UTF-8 code page.
    deal.ensure(
        _EDITOR_INIT_PREDICATES["p_03"],
        message="native document uses UTF-8 code page",
    ),
    # Native undo collection is disabled.
    deal.ensure(
        _EDITOR_INIT_PREDICATES["p_04"],
        message="native undo collection is disabled",
    ),
    # Editor starts with no document text.
    deal.ensure(
        _EDITOR_INIT_PREDICATES["p_05"],
        message="editor starts with no document text",
    ),
    # Editor refuses native drops.
    deal.ensure(
        _EDITOR_INIT_PREDICATES["p_06"], message="editor refuses native drops"
    ),
)


class _EditorPaletteArgs(TypedDict):
    """Arguments used by editor palette validators."""

    self: S


class _EditorPalettePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_EditorPaletteArgs], bool]
    p_02: Callable[[_EditorPaletteArgs], bool]
    p_03: Callable[[_EditorPaletteArgs], bool]


_EDITOR_PALETTE_PREDICATES: _EditorPalettePredicates = {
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


editor_palette = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Default style has a usable positive font size.
    deal.ensure(
        _EDITOR_PALETTE_PREDICATES["p_01"],
        message="default style has a usable positive font size",
    ),
    # Default foreground uses a valid RGB COLORREF.
    deal.ensure(
        _EDITOR_PALETTE_PREDICATES["p_02"],
        message="default foreground uses a valid RGB COLORREF",
    ),
    # Default background uses a valid RGB COLORREF.
    deal.ensure(
        _EDITOR_PALETTE_PREDICATES["p_03"],
        message="default background uses a valid RGB COLORREF",
    ),
)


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


_PALETTE_COLOR_PREDICATES: _PaletteColorPredicates = {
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


palette_color = deal.chain(
    # Palette conversion requires a Qt palette.
    deal.pre(
        _PALETTE_COLOR_PREDICATES["p_01"],
        message="palette conversion requires a Qt palette",
    ),
    # Color lookup requires a Qt palette role.
    deal.pre(
        _PALETTE_COLOR_PREDICATES["p_02"],
        message="color lookup requires a Qt palette role",
    ),
    # COLORREF fits its unsigned 24-bit representation.
    deal.ensure(
        _PALETTE_COLOR_PREDICATES["p_03"],
        message="COLORREF fits its unsigned 24-bit representation",
    ),
    # Low COLORREF byte is the red channel.
    deal.ensure(
        _PALETTE_COLOR_PREDICATES["p_04"],
        message="low COLORREF byte is the red channel",
    ),
    # Middle COLORREF byte is the green channel.
    deal.ensure(
        _PALETTE_COLOR_PREDICATES["p_05"],
        message="middle COLORREF byte is the green channel",
    ),
    # High COLORREF byte is the blue channel.
    deal.ensure(
        _PALETTE_COLOR_PREDICATES["p_06"],
        message="high COLORREF byte is the blue channel",
    ),
)


class _MainArgs(TypedDict):
    """Arguments used by main validators."""

    result: object


class _MainPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_MainArgs], bool]
    p_02: Callable[[_MainArgs], bool]
    p_03: Callable[[_MainArgs], bool]
    p_04: Callable[[_MainArgs], bool]


_MAIN_PREDICATES: _MainPredicates = {
    # Entry point starts without an existing Qt application.
    "p_01": lambda _: QtCore.QCoreApplication.instance() is None,
    # Process has an executable argument.
    "p_02": lambda _: bool(sys.argv),
    # Executable argument is a string.
    "p_03": lambda _: isinstance(cast(object, sys.argv[0]), str),
    # Qt exit status is an integer.
    "p_04": lambda _: is_(type(_["result"]), int),
}


main = deal.chain(
    # Entry point starts without an existing Qt application.
    deal.pre(
        _MAIN_PREDICATES["p_01"],
        message="entry point starts without an existing Qt application",
    ),
    # Process has an executable argument.
    deal.pre(
        _MAIN_PREDICATES["p_02"], message="process has an executable argument"
    ),
    # Executable argument is a string.
    deal.pre(
        _MAIN_PREDICATES["p_03"], message="executable argument is a string"
    ),
    # Qt exit status is an integer.
    deal.ensure(
        _MAIN_PREDICATES["p_04"], message="Qt exit status is an integer"
    ),
    # Native GUI event loop mutates external application state.
    deal.has("io", "global"),
)
