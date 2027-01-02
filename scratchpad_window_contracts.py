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
from scratchpad_qt import NO_FOCUS, STAY_ON_TOP, QtCore, QtWidgets, S, sip
from scratchpad_window_invariants import COMMANDS, delete_tab_enabled

if TYPE_CHECKING:
    from scratchpad_editor import Editor
    from scratchpad_types import ClipboardAccess, WindowState


class _WindowInitArgs(TypedDict):
    """Arguments used by window init validators."""

    self: WindowState
    clipboard: ClipboardAccess | None


WINDOW_INIT_PREDICATES: tuple[
    Callable[[_WindowInitArgs], bool],
    Callable[[_WindowInitArgs], bool],
    Callable[[_WindowInitArgs], bool],
    Callable[[_WindowInitArgs], bool],
    Callable[[_WindowInitArgs], bool],
    Callable[[_WindowInitArgs], bool],
] = (
    # Provided clipboard exposes the unified transfer operation.
    lambda _: (
        _["clipboard"] is None or callable(_["clipboard"])
    ),
    # Constructor preserves the exact caller-supplied clipboard backend.
    lambda _: (
        _["clipboard"] is None or _["self"].clipboard is _["clipboard"]
    ),
    # Fresh scratchpad contains one native page.
    lambda _: _["self"].tabs.count() == 1,
    # Fresh scratchpad starts with an empty document.
    lambda _: _["self"].editor.length() == 0,
    # Fresh shortcut toggle defaults to on.
    lambda _: _["self"].shortcut_toggle.isChecked(),
    # Scratchpad window refuses native drops.
    lambda _: not cast(QtWidgets.QWidget, _["self"]).acceptDrops(),
)


class _WindowEditorArgs(TypedDict):
    """Arguments used by window editor validators."""

    self: WindowState
    result: S


WINDOW_EDITOR_PREDICATES: tuple[
    Callable[[_WindowEditorArgs], bool],
    Callable[[_WindowEditorArgs], bool],
] = (
    # Returned page is the current Qt widget.
    lambda _: _["result"] is _["self"].tabs.currentWidget(),
    # Returned page is a live Scintilla widget.
    lambda _: (
        isinstance(cast(object, _["result"]), S)
        and not sip.isdeleted(_["result"])
    ),
)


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


WINDOW_CONFIGURE_PREDICATES: tuple[
    Callable[[_WindowConfigureArgs], bool],
    Callable[[_WindowConfigureArgs], bool],
    Callable[[_WindowConfigureArgs], bool],
    Callable[[_WindowConfigureArgs], bool],
] = (
    # Native tabs cannot be closed by inline buttons.
    lambda _: not _["self"].tabs.tabsClosable(),
    # Native tab reorder is disabled.
    lambda _: not _["self"].tabs.isMovable(),
    # Tab container refuses native drops.
    lambda _: not _["self"].tabs.acceptDrops(),
    # Native tab container cannot steal editor keyboard focus.
    lambda _: _["self"].tabs.focusPolicy() == NO_FOCUS,
)


class _WindowToolbarArgs(TypedDict):
    """Arguments used by window toolbar validators."""

    self: WindowState
    layout: QtWidgets.QVBoxLayout


WINDOW_TOOLBAR_PREDICATES: tuple[
    Callable[[_WindowToolbarArgs], bool],
    Callable[[_WindowToolbarArgs], bool],
    Callable[[_WindowToolbarArgs], bool],
    Callable[[_WindowToolbarArgs], bool],
] = (
    # Toolbar is installed in a vertical Qt layout.
    lambda _: isinstance(
        cast(object, _["layout"]), QtWidgets.QVBoxLayout
    ),
    # Toolbar contains only the declared command names.
    lambda _: set(_["self"].buttons) == COMMANDS,
    # Arrow controls cover all four directions.
    lambda _: (
        set(_["self"].arrow_buttons)
        == {direction.lower() for _, direction, _ in ARROWS}
    ),
    # Shortcut control supports a toggle state.
    lambda _: _["self"].shortcut_toggle.isCheckable(),
)


class _WindowCreateArgs(TypedDict):
    """Arguments used by window create validators."""

    self: WindowState
    result: object


WINDOW_CREATE_PREDICATES: tuple[
    Callable[[_WindowCreateArgs], bool],
    Callable[[_WindowCreateArgs], bool],
    Callable[[_WindowCreateArgs], bool],
] = (
    # Tab creation reports success.
    lambda _: _["result"] is True,
    # Newly active tab starts empty.
    lambda _: _["self"].editor.length() == 0,
    # New tab inherits window shortcut mode.
    lambda _: (
        _["self"].editor.shortcuts_enabled
        == _["self"].shortcut_toggle.isChecked()
    ),
)


class _WindowDeleteArgs(TypedDict):
    """Arguments used by window delete validators."""

    self: WindowState
    result: object


WINDOW_DELETE_PREDICATES: tuple[
    Callable[[_WindowDeleteArgs], bool],
    Callable[[_WindowDeleteArgs], bool],
] = (
    # At least one tab remains.
    lambda _: _["self"].tabs.count() >= 1,
    # Refusal means the final tab was retained.
    lambda _: _["result"] is not False or _["self"].tabs.count() == 1,
)


class _WindowActivateArgs(TypedDict):
    """Arguments used by window activate validators."""

    self: WindowState
    index: int


WINDOW_ACTIVATE_PREDICATES: tuple[
    Callable[[_WindowActivateArgs], bool],
    Callable[[_WindowActivateArgs], bool],
] = (
    # Qt currentChanged index is an integer.
    lambda _: is_(type(_["index"]), int),
    # Activation index is minus one or an existing tab index.
    lambda _: -1 <= _["index"] < _["self"].tabs.count(),
)


class _WindowShortcutsArgs(TypedDict):
    """Arguments used by window shortcuts validators."""

    self: WindowState
    enabled: bool


WINDOW_SHORTCUTS_PREDICATES: tuple[
    Callable[[_WindowShortcutsArgs], bool],
    Callable[[_WindowShortcutsArgs], bool],
    Callable[[_WindowShortcutsArgs], bool],
] = (
    # Shortcut state is an explicit Boolean.
    lambda _: isinstance(cast(object, _["enabled"]), bool),
    # Toggle checkbox reflects the requested state.
    lambda _: _["self"].shortcut_toggle.isChecked() == _["enabled"],
    # Toggle label reflects the requested state.
    lambda _: (
        _["self"].shortcut_toggle.text()
        == ("Shortcuts: On" if _["enabled"] else "Shortcuts: Off")
    ),
)


class _WindowRefreshArgs(TypedDict):
    """Arguments used by window refresh validators."""

    self: WindowState


WINDOW_REFRESH_PREDICATES: tuple[
    Callable[[_WindowRefreshArgs], bool],
    Callable[[_WindowRefreshArgs], bool],
    Callable[[_WindowRefreshArgs], bool],
    Callable[[_WindowRefreshArgs], bool],
    Callable[[_WindowRefreshArgs], bool],
] = (
    # Delete-tab control reflects the number of pages.
    delete_tab_enabled,
    # Cut depends only on a nonempty selection.
    lambda _: (
        _["self"]
        .buttons["cut"]
        .isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        == (
            _["self"].tabs.currentWidget() is not None
            and any(a != b for a, b in _["self"].editor.raw_ranges())
        )
    ),
    # Copy depends only on a nonempty selection.
    lambda _: (
        _["self"]
        .buttons["copy"]
        .isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        == (
            _["self"].tabs.currentWidget() is not None
            and any(a != b for a, b in _["self"].editor.raw_ranges())
        )
    ),
    # Delete selected depends only on a nonempty selection.
    lambda _: (
        _["self"]
        .buttons["delete_selected"]
        .isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        == (
            _["self"].tabs.currentWidget() is not None
            and any(a != b for a, b in _["self"].editor.raw_ranges())
        )
    ),
    # Swap selected depends only on a nonempty selection.
    lambda _: (
        _["self"]
        .buttons["swap_selected"]
        .isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        == (
            _["self"].tabs.currentWidget() is not None
            and any(a != b for a, b in _["self"].editor.raw_ranges())
        )
    ),
)


class _WindowPerformArgs(TypedDict):
    """Arguments used by window perform validators."""

    action: str
    _checked: bool


WINDOW_PERFORM_PREDICATES: tuple[
    Callable[[_WindowPerformArgs], bool],
    Callable[[_WindowPerformArgs], bool],
    Callable[[_WindowPerformArgs], bool],
] = (
    # Dispatch receives a command name string.
    lambda _: isinstance(cast(object, _["action"]), str),
    # Only Qt's Boolean clicked payload may reach the shared adapter.
    lambda _: isinstance(cast(object, _["_checked"]), bool),
    # Arrow commands are only added to mouse dispatch, not to keyboard routing.
    lambda _: _["action"] in COMMANDS or _["action"] in ARROW_ACTIONS,
)


class _WindowRouteArgs(TypedDict):
    """Arguments used by window route validators."""

    action: str


WINDOW_ROUTE_PREDICATES: tuple[
    Callable[[_WindowRouteArgs], bool],
] = (
    # Dispatch receives a command name string.
    lambda _: isinstance(cast(object, _["action"]), str),
)


class _WindowSelectionArgs(TypedDict):
    """Arguments used by window selection validators."""

    action: str


WINDOW_SELECTION_PREDICATES: tuple[
    Callable[[_WindowSelectionArgs], bool],
] = (
    # Selection command name is textual.
    lambda _: isinstance(cast(object, _["action"]), str),
)


class _WindowCopyArgs(TypedDict):
    """Arguments used by window copy validators."""

    editor: S
    ranges: list[Range]
    cut: bool


WINDOW_COPY_PREDICATES: tuple[
    Callable[[_WindowCopyArgs], bool],
    Callable[[_WindowCopyArgs], bool],
    Callable[[_WindowCopyArgs], bool],
] = (
    # Copy and cut receive a nonempty selected union.
    lambda _: bool(_["ranges"]),
    # Selection stays within the originating document.
    lambda _: within(
        _["ranges"], _["editor"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Cut is an explicit Boolean flag.
    lambda _: isinstance(cast(object, _["cut"]), bool),
)


class _WindowPasteArgs(TypedDict):
    """Arguments used by window paste validators."""

    editor: S
    ranges: Sequence[Range]


WINDOW_PASTE_PREDICATES: tuple[
    Callable[[_WindowPasteArgs], bool],
    Callable[[_WindowPasteArgs], bool],
] = (
    # Clipboard operation receives reusable ranges.
    lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Replacement endpoints stay within the originating document.
    lambda _: within(
        _["ranges"], _["editor"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
)


class _WindowSwapArgs(TypedDict):
    """Arguments used by window swap validators."""

    editor: Editor
    ranges: Sequence[Range]
    outgoing: bytes
    selected: bool


WINDOW_SWAP_PREDICATES: tuple[
    Callable[[_WindowSwapArgs], bool],
    Callable[[_WindowSwapArgs], bool],
    Callable[[_WindowSwapArgs], bool],
    Callable[[_WindowSwapArgs], bool],
    Callable[[_WindowSwapArgs], bool],
    Callable[[_WindowSwapArgs], bool],
] = (
    # Clipboard operation receives reusable ranges.
    lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Replacement endpoints stay within the originating document.
    lambda _: within(
        _["ranges"], _["editor"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Outgoing swap payload is bytes.
    lambda _: isinstance(cast(object, _["outgoing"]), bytes),
    # Scope must be an explicit flag rather than inferred from full coverage.
    lambda _: isinstance(cast(object, _["selected"]), bool),
    # Selected-only swaps cannot use empty caret intervals.
    lambda _: (
        not _["selected"] or all(a < b for a, b in _["ranges"])
    ),
    # The selection snapshot must be the current native selected union.
    lambda _: (
        not _["selected"] or tuple(_["ranges"]) == tuple(_["editor"].ranges())
    ),
)


# Topmost control predicates inspect the actual native flags and button.
class _TopmostArgs(TypedDict):
    """The window whose native stacking hint is toggled."""

    self: WindowState


TOPMOST_CHECKS: tuple[Callable[[_TopmostArgs], bool], ...] = (
    # Only a top-level window owns the window-manager stacking hint.
    lambda _: cast(QtWidgets.QWidget, _["self"]).isWindow(),
    # The control belongs to the window; a foreign button is not accepted.
    lambda _: cast(QtWidgets.QWidget, _["self"]).isAncestorOf(
        _["self"].buttons["always_on_top"]
    ),
    # Native check state is supported rather than inferred from the label.
    lambda _: _["self"].buttons["always_on_top"].isCheckable(),
    # Toggle is usable in either shortcut mode.
    lambda _: _["self"].buttons["always_on_top"].isEnabledTo(
        cast(QtWidgets.QWidget, _["self"])
    ),
    # The button cannot take focus away from a native editor.
    lambda _: _["self"].buttons["always_on_top"].focusPolicy() == NO_FOCUS,
    # Native stacking changes must not be triggered by typing.
    lambda _: _["self"].buttons["always_on_top"].shortcut().isEmpty(),
    # Read back the actual requested native flag, not the old check state.
    lambda _: _["self"].buttons["always_on_top"].isChecked() == bool(
        cast(QtWidgets.QWidget, _["self"]).windowFlags() & STAY_ON_TOP
    ),
    # Visible text agrees with the native flag even when activation fails.
    lambda _: _["self"].buttons["always_on_top"].text() == (
        "Always on Top: On"
        if bool(
            cast(QtWidgets.QWidget, _["self"]).windowFlags() & STAY_ON_TOP
        )
        else "Always on Top: Off"
    ),
    # This is a toggle, never a repeated command while the mouse is held.
    lambda _: not _["self"].buttons["always_on_top"].autoRepeat(),
    # Keep a stable assistive-technology name even when the label changes.
    lambda _: _["self"].buttons["always_on_top"].accessibleName()
    == "Toggle always on top",
    # A fresh scratchpad explicitly starts with the native flag off.
    lambda _: not bool(
        cast(QtWidgets.QWidget, _["self"]).windowFlags() & STAY_ON_TOP
    ),
)
