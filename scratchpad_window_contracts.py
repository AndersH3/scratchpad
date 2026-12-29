# Typed contracts for scratchpad window and clipboard command orchestration.
"""Read-only validation of native tab, toolbar and command boundaries."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from operator import is_
from typing import TYPE_CHECKING, TypedDict, cast

from scratchpad_core import Range
from scratchpad_key_helpers import ARROW_ACTIONS, INSERTABLE_TEXT
from scratchpad_keys import ARROWS
from scratchpad_native_contracts import within
from scratchpad_qt import NO_FOCUS, QtCore, QtWidgets, S, sip
from scratchpad_window_invariants import COMMANDS

if TYPE_CHECKING:
    from scratchpad_editor import Editor
    from scratchpad_types import ClipboardAccess, WindowState


class _WindowInitArgs(TypedDict):
    """Arguments used by window init validators."""

    self: WindowState
    clipboard: ClipboardAccess | None


class _WindowInitPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowInitArgs], bool]
    p_02: Callable[[_WindowInitArgs], bool]
    p_03: Callable[[_WindowInitArgs], bool]
    p_04: Callable[[_WindowInitArgs], bool]
    p_05: Callable[[_WindowInitArgs], bool]
    p_06: Callable[[_WindowInitArgs], bool]


WINDOW_INIT_PREDICATES: _WindowInitPredicates = {
    # Provided clipboard exposes the unified transfer operation.
    "p_01": lambda _: (
        _["clipboard"] is None or callable(_["clipboard"])
    ),
    # Constructor preserves the exact caller-supplied clipboard backend.
    "p_02": lambda _: (
        _["clipboard"] is None or _["self"].clipboard is _["clipboard"]
    ),
    # Fresh scratchpad contains one native page.
    "p_03": lambda _: _["self"].tabs.count() == 1,
    # Fresh scratchpad starts with an empty document.
    "p_04": lambda _: _["self"].editor.length() == 0,
    # Fresh shortcut toggle defaults to on.
    "p_05": lambda _: _["self"].shortcut_toggle.isChecked(),
    # Scratchpad window refuses native drops.
    "p_06": lambda _: not cast(QtWidgets.QWidget, _["self"]).acceptDrops(),
}


class _WindowEditorArgs(TypedDict):
    """Arguments used by window editor validators."""

    self: WindowState
    result: S


class _WindowEditorPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowEditorArgs], bool]
    p_02: Callable[[_WindowEditorArgs], bool]


WINDOW_EDITOR_PREDICATES: _WindowEditorPredicates = {
    # Returned page is the current Qt widget.
    "p_01": lambda _: _["result"] is _["self"].tabs.currentWidget(),
    # Returned page is a live Scintilla widget.
    "p_02": lambda _: (
        isinstance(cast(object, _["result"]), S)
        and not sip.isdeleted(_["result"])
    ),
}


ACTIVE_PAGE: tuple[Callable[[_WindowEditorArgs], bool], ...] = (
    # A page returned as current must occupy the native selected index.
    lambda _: (
        _["self"].tabs.indexOf(_["result"]) == _["self"].tabs.currentIndex()
        and _["self"].tabs.currentIndex() >= 0
    ),
    # The active page belongs to the tab container's native widget subtree.
    lambda _: _["self"].tabs.isAncestorOf(_["result"]),
    # The active editor is accessible from its native owning thread.
    lambda _: _["result"].thread() == QtCore.QThread.currentThread(),
    # Clipboard and edit locations use native UTF-8 byte positions.
    lambda _: _["result"].SendScintilla(S.SCI_GETCODEPAGE) == S.SC_CP_UTF8,
    # A current scratchpad editor is writable.
    lambda _: not _["result"].SendScintilla(S.SCI_GETREADONLY),
    # Undo collection does not retain scratchpad data.
    lambda _: not _["result"].SendScintilla(S.SCI_GETUNDOCOLLECTION),
    # The returned native editor cannot accept file drag/drop.
    lambda _: not _["result"].acceptDrops(),
)


class _RenameArgs(TypedDict):
    """Rename command and its success status."""

    self: WindowState
    result: bool


RENAME: tuple[Callable[[_RenameArgs], bool], ...] = (
    # A successful rename still refers to a live active native page.
    lambda _: not _["result"] or (
        isinstance(page := _["self"].tabs.currentWidget(), S)
        and not sip.isdeleted(page)
    ),
    # An accepted title is not blank.
    lambda _: not _["result"] or bool(
        _["self"].tabs.tabText(_["self"].tabs.currentIndex()).strip()
    ),
    # Leading/trailing whitespace is not retained in an accepted title.
    lambda _: not _["result"] or (
        (title := _["self"].tabs.tabText(_["self"].tabs.currentIndex()))
        == title.strip()
    ),
    # Accepted names exclude controls and surrogate code points.
    lambda _: not _["result"] or bool(
        INSERTABLE_TEXT.fullmatch(
            _["self"].tabs.tabText(_["self"].tabs.currentIndex())
        )
    ),
    # A literal ampersand is escaped rather than becoming a Qt mnemonic.
    lambda _: not _["result"] or "&" not in (
        _["self"].tabs.tabText(_["self"].tabs.currentIndex())
        .replace("&&", "")
    ),
)


class _ClearArgs(TypedDict):
    """Inner dispatch arguments for clear-tab postconditions."""

    self: WindowState
    action: str
    result: bool


CLEAR_TAB: tuple[Callable[[_ClearArgs], bool], ...] = (
    # Clearing retains an empty native document on the originating page.
    lambda _: _["action"] != "clear_tab" or not _["result"]
    or _["self"].editor.length() == 0,
    # Clearing collapses all selections to one zero-byte caret.
    lambda _: _["action"] != "clear_tab" or not _["result"]
    or _["self"].editor.raw_ranges() == [(0, 0)],
)


class _WindowConfigureArgs(TypedDict):
    """Arguments used by window configure validators."""

    self: WindowState


class _WindowConfigurePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowConfigureArgs], bool]
    p_02: Callable[[_WindowConfigureArgs], bool]
    p_03: Callable[[_WindowConfigureArgs], bool]
    p_04: Callable[[_WindowConfigureArgs], bool]


WINDOW_CONFIGURE_PREDICATES: _WindowConfigurePredicates = {
    # Native tabs cannot be closed by inline buttons.
    "p_01": lambda _: not _["self"].tabs.tabsClosable(),
    # Native tab reorder is disabled.
    "p_02": lambda _: not _["self"].tabs.isMovable(),
    # Tab container refuses native drops.
    "p_03": lambda _: not _["self"].tabs.acceptDrops(),
    # Native tab container cannot steal editor keyboard focus.
    "p_04": lambda _: _["self"].tabs.focusPolicy() == NO_FOCUS,
}


class _WindowToolbarArgs(TypedDict):
    """Arguments used by window toolbar validators."""

    self: WindowState
    layout: QtWidgets.QVBoxLayout


class _WindowToolbarPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowToolbarArgs], bool]
    p_02: Callable[[_WindowToolbarArgs], bool]
    p_03: Callable[[_WindowToolbarArgs], bool]
    p_04: Callable[[_WindowToolbarArgs], bool]


WINDOW_TOOLBAR_PREDICATES: _WindowToolbarPredicates = {
    # Toolbar is installed in a vertical Qt layout.
    "p_01": lambda _: isinstance(
        cast(object, _["layout"]), QtWidgets.QVBoxLayout
    ),
    # Toolbar contains only the declared command names.
    "p_02": lambda _: set(_["self"].buttons) == COMMANDS,
    # Arrow controls cover all four directions.
    "p_03": lambda _: (
        set(_["self"].arrow_buttons)
        == {direction.lower() for _, direction, _ in ARROWS}
    ),
    # Shortcut control supports a toggle state.
    "p_04": lambda _: _["self"].shortcut_toggle.isCheckable(),
}


class _WindowCreateArgs(TypedDict):
    """Arguments used by window create validators."""

    self: WindowState
    result: object


class _WindowCreatePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowCreateArgs], bool]
    p_02: Callable[[_WindowCreateArgs], bool]
    p_03: Callable[[_WindowCreateArgs], bool]


WINDOW_CREATE_PREDICATES: _WindowCreatePredicates = {
    # Tab creation reports success.
    "p_01": lambda _: _["result"] is True,
    # Newly active tab starts empty.
    "p_02": lambda _: _["self"].editor.length() == 0,
    # New tab inherits window shortcut mode.
    "p_03": lambda _: (
        _["self"].editor.shortcuts_enabled
        == _["self"].shortcut_toggle.isChecked()
    ),
}


class _WindowDeleteArgs(TypedDict):
    """Arguments used by window delete validators."""

    self: WindowState
    result: object


class _WindowDeletePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowDeleteArgs], bool]
    p_02: Callable[[_WindowDeleteArgs], bool]


WINDOW_DELETE_PREDICATES: _WindowDeletePredicates = {
    # At least one tab remains.
    "p_01": lambda _: _["self"].tabs.count() >= 1,
    # Refusal means the final tab was retained.
    "p_02": lambda _: _["result"] is not False or _["self"].tabs.count() == 1,
}


class _WindowActivateArgs(TypedDict):
    """Arguments used by window activate validators."""

    self: WindowState
    index: int


class _WindowActivatePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowActivateArgs], bool]
    p_02: Callable[[_WindowActivateArgs], bool]


WINDOW_ACTIVATE_PREDICATES: _WindowActivatePredicates = {
    # Qt currentChanged index is an integer.
    "p_01": lambda _: is_(type(_["index"]), int),
    # Activation index is minus one or an existing tab index.
    "p_02": lambda _: -1 <= _["index"] < _["self"].tabs.count(),
}


class _WindowShortcutsArgs(TypedDict):
    """Arguments used by window shortcuts validators."""

    self: WindowState
    enabled: bool


class _WindowShortcutsPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowShortcutsArgs], bool]
    p_02: Callable[[_WindowShortcutsArgs], bool]
    p_03: Callable[[_WindowShortcutsArgs], bool]


WINDOW_SHORTCUTS_PREDICATES: _WindowShortcutsPredicates = {
    # Shortcut state is an explicit Boolean.
    "p_01": lambda _: isinstance(cast(object, _["enabled"]), bool),
    # Toggle checkbox reflects the requested state.
    "p_02": lambda _: _["self"].shortcut_toggle.isChecked() == _["enabled"],
    # Toggle label reflects the requested state.
    "p_03": lambda _: (
        _["self"].shortcut_toggle.text()
        == ("Shortcuts: On" if _["enabled"] else "Shortcuts: Off")
    ),
}


class _WindowRefreshArgs(TypedDict):
    """Arguments used by window refresh validators."""

    self: WindowState


class _WindowRefreshPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowRefreshArgs], bool]
    p_02: Callable[[_WindowRefreshArgs], bool]
    p_03: Callable[[_WindowRefreshArgs], bool]
    p_04: Callable[[_WindowRefreshArgs], bool]
    p_05: Callable[[_WindowRefreshArgs], bool]


WINDOW_REFRESH_PREDICATES: _WindowRefreshPredicates = {
    # Delete-tab control reflects the number of pages.
    "p_01": lambda _: (
        _["self"]
        .buttons["delete_tab"]
        .isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        == (_["self"].tabs.count() > 1)
    ),
    # Cut depends only on a nonempty selection.
    "p_02": lambda _: (
        _["self"]
        .buttons["cut"]
        .isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        == (
            _["self"].tabs.currentWidget() is not None
            and any(a != b for a, b in _["self"].editor.raw_ranges())
        )
    ),
    # Copy depends only on a nonempty selection.
    "p_03": lambda _: (
        _["self"]
        .buttons["copy"]
        .isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        == (
            _["self"].tabs.currentWidget() is not None
            and any(a != b for a, b in _["self"].editor.raw_ranges())
        )
    ),
    # Delete selected depends only on a nonempty selection.
    "p_04": lambda _: (
        _["self"]
        .buttons["delete_selected"]
        .isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        == (
            _["self"].tabs.currentWidget() is not None
            and any(a != b for a, b in _["self"].editor.raw_ranges())
        )
    ),
    # Swap selected depends only on a nonempty selection.
    "p_05": lambda _: (
        _["self"]
        .buttons["swap_selected"]
        .isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        == (
            _["self"].tabs.currentWidget() is not None
            and any(a != b for a, b in _["self"].editor.raw_ranges())
        )
    ),
}


class _WindowPerformArgs(TypedDict):
    """Arguments used by window perform validators."""

    action: str
    _checked: bool


class _WindowPerformPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowPerformArgs], bool]
    p_02: Callable[[_WindowPerformArgs], bool]
    p_03: Callable[[_WindowPerformArgs], bool]


WINDOW_PERFORM_PREDICATES: _WindowPerformPredicates = {
    # Dispatch receives a command name string.
    "p_01": lambda _: isinstance(cast(object, _["action"]), str),
    # Only Qt's Boolean clicked payload may reach the shared adapter.
    "p_02": lambda _: isinstance(cast(object, _["_checked"]), bool),
    # Arrow commands are only added to mouse dispatch, not to keyboard routing.
    "p_03": lambda _: _["action"] in COMMANDS or _["action"] in ARROW_ACTIONS,
}


class _WindowRouteArgs(TypedDict):
    """Arguments used by window route validators."""

    action: str


class _WindowRoutePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowRouteArgs], bool]


WINDOW_ROUTE_PREDICATES: _WindowRoutePredicates = {
    # Dispatch receives a command name string.
    "p_01": lambda _: isinstance(cast(object, _["action"]), str),
}


class _WindowSelectionArgs(TypedDict):
    """Arguments used by window selection validators."""

    action: str


class _WindowSelectionPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowSelectionArgs], bool]


WINDOW_SELECTION_PREDICATES: _WindowSelectionPredicates = {
    # Selection command name is textual.
    "p_01": lambda _: isinstance(cast(object, _["action"]), str),
}


class _WindowCopyArgs(TypedDict):
    """Arguments used by window copy validators."""

    editor: S
    ranges: list[Range]
    cut: bool


class _WindowCopyPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowCopyArgs], bool]
    p_02: Callable[[_WindowCopyArgs], bool]
    p_03: Callable[[_WindowCopyArgs], bool]


WINDOW_COPY_PREDICATES: _WindowCopyPredicates = {
    # Copy and cut receive a nonempty selected union.
    "p_01": lambda _: bool(_["ranges"]),
    # Selection stays within the originating document.
    "p_02": lambda _: within(
        _["ranges"], _["editor"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Cut is an explicit Boolean flag.
    "p_03": lambda _: isinstance(cast(object, _["cut"]), bool),
}


class _WindowPasteArgs(TypedDict):
    """Arguments used by window paste validators."""

    editor: S
    ranges: Sequence[Range]


class _WindowPastePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowPasteArgs], bool]
    p_02: Callable[[_WindowPasteArgs], bool]


WINDOW_PASTE_PREDICATES: _WindowPastePredicates = {
    # Clipboard operation receives reusable ranges.
    "p_01": lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Replacement endpoints stay within the originating document.
    "p_02": lambda _: within(
        _["ranges"], _["editor"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
}


class _WindowSwapArgs(TypedDict):
    """Arguments used by window swap validators."""

    editor: Editor
    ranges: Sequence[Range]
    outgoing: bytes
    selected: bool


class _WindowSwapPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowSwapArgs], bool]
    p_02: Callable[[_WindowSwapArgs], bool]
    p_03: Callable[[_WindowSwapArgs], bool]
    p_04: Callable[[_WindowSwapArgs], bool]
    p_05: Callable[[_WindowSwapArgs], bool]
    p_06: Callable[[_WindowSwapArgs], bool]


WINDOW_SWAP_PREDICATES: _WindowSwapPredicates = {
    # Clipboard operation receives reusable ranges.
    "p_01": lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Replacement endpoints stay within the originating document.
    "p_02": lambda _: within(
        _["ranges"], _["editor"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Outgoing swap payload is bytes.
    "p_03": lambda _: isinstance(cast(object, _["outgoing"]), bytes),
    # Scope must be an explicit flag rather than inferred from full coverage.
    "p_04": lambda _: isinstance(cast(object, _["selected"]), bool),
    # Selected-only swaps cannot use empty caret intervals.
    "p_05": lambda _: (
        not _["selected"] or all(a < b for a, b in _["ranges"])
    ),
    # The selection snapshot must be the current native selected union.
    "p_06": lambda _: (
        not _["selected"] or tuple(_["ranges"]) == tuple(_["editor"].ranges())
    ),
}
