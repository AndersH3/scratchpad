# Typed contracts for scratchpad window and clipboard command orchestration.
"""Read-only validation of native tab, toolbar and command boundaries."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from operator import is_
from typing import Protocol, TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_core import Range
from scratchpad_keys import ACTIONS, ARROWS
from scratchpad_native_contracts import (
    OUTCOME_POST,
    ClipboardAccess,
    applying_on_gui_thread,
    live_origin,
    live_widget,
    within,
)
from scratchpad_qt import NO_FOCUS, QtWidgets, S, sip

_COMMANDS = {name for name, *_ in ACTIONS} | {"create_tab", "delete_tab"}
_SELECTION = {"cut", "copy", "delete_selected", "swap_selected"}


class _EditorState(Protocol):
    """Read the editor-specific properties needed by window validators."""

    shortcuts_enabled: bool

    # Access the native byte length rather than counting Unicode characters.
    def length(self) -> int:
        """Native byte length."""
        raise NotImplementedError

    # Read native selection pairs independently of the empty-selection flag.
    def raw_ranges(self) -> list[Range]:
        """Byte ranges and empty carets from the native editor."""
        raise NotImplementedError


class _WindowState(Protocol):
    """Public Qt and scratchpad state consumed by window predicates."""

    @property
    # Expose Qt tabs for read-only state validation.
    def tabs(self) -> QtWidgets.QTabWidget:
        """Native tabs."""
        raise NotImplementedError

    buttons: dict[str, QtWidgets.QPushButton]
    arrow_buttons: dict[str, QtWidgets.QPushButton]

    @property
    # Expose Qt shortcut toggle for read-only state validation.
    def shortcut_toggle(self) -> QtWidgets.QPushButton:
        """Native shortcut toggle."""
        raise NotImplementedError

    editor: _EditorState


# Check window-wide mode without accessing a deleted or hidden active page.
def _tab_modes(window: _WindowState, enabled: bool) -> bool:
    """Verify each native tab carries the requested mode."""
    for index in range(window.tabs.count()):
        page = window.tabs.widget(index)
        if (
            isinstance(page, S)
            and cast(_EditorState, page).shortcuts_enabled != enabled
        ):
            return False
    return True


# Compare enabled controls to the actual page, never a cached selection.
def _selection_buttons_match(window: _WindowState) -> bool:
    """Verify the selection-dependent controls after refresh."""
    page = window.tabs.currentWidget()
    selected = page is not None and any(
        start != end for start, end in window.editor.raw_ranges()
    )
    return all(
        window.buttons[name].isEnabledTo(cast(QtWidgets.QWidget, window))
        == selected
        for name in _SELECTION
    )


class _WindowInitArgs(TypedDict):
    """Arguments used by window init validators."""

    self: _WindowState
    clipboard: ClipboardAccess | None


class _WindowInitPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowInitArgs], bool]
    p_02: Callable[[_WindowInitArgs], bool]
    p_03: Callable[[_WindowInitArgs], bool]
    p_04: Callable[[_WindowInitArgs], bool]
    p_05: Callable[[_WindowInitArgs], bool]
    p_06: Callable[[_WindowInitArgs], bool]


_WINDOW_INIT_PREDICATES: _WindowInitPredicates = {
    # Provided clipboard exposes a callable read operation.
    "p_01": lambda _: _["clipboard"] is None or callable(_["clipboard"].read),
    # Provided clipboard exposes a callable write operation.
    "p_02": lambda _: _["clipboard"] is None or callable(_["clipboard"].write),
    # Fresh scratchpad contains one native page.
    "p_03": lambda _: _["self"].tabs.count() == 1,
    # Fresh scratchpad starts with an empty document.
    "p_04": lambda _: _["self"].editor.length() == 0,
    # Fresh shortcut toggle defaults to on.
    "p_05": lambda _: _["self"].shortcut_toggle.isChecked(),
    # Scratchpad window refuses native drops.
    "p_06": lambda _: not cast(QtWidgets.QWidget, _["self"]).acceptDrops(),
}


window_init = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    applying_on_gui_thread,
    # Provided clipboard exposes a callable read operation.
    deal.pre(
        _WINDOW_INIT_PREDICATES["p_01"],
        message="provided clipboard exposes a callable read operation",
    ),
    # Provided clipboard exposes a callable write operation.
    deal.pre(
        _WINDOW_INIT_PREDICATES["p_02"],
        message="provided clipboard exposes a callable write operation",
    ),
    # Fresh scratchpad contains one native page.
    deal.ensure(
        _WINDOW_INIT_PREDICATES["p_03"],
        message="fresh scratchpad contains one native page",
    ),
    # Fresh scratchpad starts with an empty document.
    deal.ensure(
        _WINDOW_INIT_PREDICATES["p_04"],
        message="fresh scratchpad starts with an empty document",
    ),
    # Fresh shortcut toggle defaults to on.
    deal.ensure(
        _WINDOW_INIT_PREDICATES["p_05"],
        message="fresh shortcut toggle defaults to on",
    ),
    # Scratchpad window refuses native drops.
    deal.ensure(
        _WINDOW_INIT_PREDICATES["p_06"],
        message="scratchpad window refuses native drops",
    ),
)


class _WindowEditorArgs(TypedDict):
    """Arguments used by window editor validators."""

    self: _WindowState
    result: S


class _WindowEditorPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowEditorArgs], bool]
    p_02: Callable[[_WindowEditorArgs], bool]


_WINDOW_EDITOR_PREDICATES: _WindowEditorPredicates = {
    # Returned page is the current Qt widget.
    "p_01": lambda _: _["result"] is _["self"].tabs.currentWidget(),
    # Returned page is a live Scintilla widget.
    "p_02": lambda _: (
        isinstance(cast(object, _["result"]), S)
        and not sip.isdeleted(_["result"])
    ),
}


window_editor = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Returned page is the current Qt widget.
    deal.ensure(
        _WINDOW_EDITOR_PREDICATES["p_01"],
        message="returned page is the current Qt widget",
    ),
    # Returned page is a live Scintilla widget.
    deal.ensure(
        _WINDOW_EDITOR_PREDICATES["p_02"],
        message="returned page is a live Scintilla widget",
    ),
)


class _WindowConfigureArgs(TypedDict):
    """Arguments used by window configure validators."""

    self: _WindowState


class _WindowConfigurePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowConfigureArgs], bool]
    p_02: Callable[[_WindowConfigureArgs], bool]
    p_03: Callable[[_WindowConfigureArgs], bool]
    p_04: Callable[[_WindowConfigureArgs], bool]


_WINDOW_CONFIGURE_PREDICATES: _WindowConfigurePredicates = {
    # Native tabs cannot be closed by inline buttons.
    "p_01": lambda _: not _["self"].tabs.tabsClosable(),
    # Native tab reorder is disabled.
    "p_02": lambda _: not _["self"].tabs.isMovable(),
    # Tab container refuses native drops.
    "p_03": lambda _: not _["self"].tabs.acceptDrops(),
    # Native tab container cannot steal editor keyboard focus.
    "p_04": lambda _: _["self"].tabs.focusPolicy() == NO_FOCUS,
}


window_configure = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Native tabs cannot be closed by inline buttons.
    deal.ensure(
        _WINDOW_CONFIGURE_PREDICATES["p_01"],
        message="native tabs cannot be closed by inline buttons",
    ),
    # Native tab reorder is disabled.
    deal.ensure(
        _WINDOW_CONFIGURE_PREDICATES["p_02"],
        message="native tab reorder is disabled",
    ),
    # Tab container refuses native drops.
    deal.ensure(
        _WINDOW_CONFIGURE_PREDICATES["p_03"],
        message="tab container refuses native drops",
    ),
    # Native tab container cannot steal editor keyboard focus.
    deal.ensure(
        _WINDOW_CONFIGURE_PREDICATES["p_04"],
        message="native tab container cannot steal editor keyboard focus",
    ),
)


class _WindowToolbarArgs(TypedDict):
    """Arguments used by window toolbar validators."""

    self: _WindowState
    layout: QtWidgets.QVBoxLayout


class _WindowToolbarPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowToolbarArgs], bool]
    p_02: Callable[[_WindowToolbarArgs], bool]
    p_03: Callable[[_WindowToolbarArgs], bool]
    p_04: Callable[[_WindowToolbarArgs], bool]


_WINDOW_TOOLBAR_PREDICATES: _WindowToolbarPredicates = {
    # Toolbar is installed in a vertical Qt layout.
    "p_01": lambda _: isinstance(
        cast(object, _["layout"]), QtWidgets.QVBoxLayout
    ),
    # Toolbar contains only the declared command names.
    "p_02": lambda _: set(_["self"].buttons) == _COMMANDS,
    # Arrow controls cover all four directions.
    "p_03": lambda _: (
        set(_["self"].arrow_buttons)
        == {direction.lower() for _, direction, _ in ARROWS}
    ),
    # Shortcut control supports a toggle state.
    "p_04": lambda _: _["self"].shortcut_toggle.isCheckable(),
}


window_toolbar = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Toolbar is installed in a vertical Qt layout.
    deal.pre(
        _WINDOW_TOOLBAR_PREDICATES["p_01"],
        message="toolbar is installed in a vertical Qt layout",
    ),
    # Toolbar contains only the declared command names.
    deal.ensure(
        _WINDOW_TOOLBAR_PREDICATES["p_02"],
        message="toolbar contains only the declared command names",
    ),
    # Arrow controls cover all four directions.
    deal.ensure(
        _WINDOW_TOOLBAR_PREDICATES["p_03"],
        message="arrow controls cover all four directions",
    ),
    # Shortcut control supports a toggle state.
    deal.ensure(
        _WINDOW_TOOLBAR_PREDICATES["p_04"],
        message="shortcut control supports a toggle state",
    ),
)


class _WindowCreateArgs(TypedDict):
    """Arguments used by window create validators."""

    self: _WindowState
    result: object


class _WindowCreatePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowCreateArgs], bool]
    p_02: Callable[[_WindowCreateArgs], bool]
    p_03: Callable[[_WindowCreateArgs], bool]


_WINDOW_CREATE_PREDICATES: _WindowCreatePredicates = {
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


window_create = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Tab creation reports success.
    deal.ensure(
        _WINDOW_CREATE_PREDICATES["p_01"],
        message="tab creation reports success",
    ),
    # Newly active tab starts empty.
    deal.ensure(
        _WINDOW_CREATE_PREDICATES["p_02"],
        message="newly active tab starts empty",
    ),
    # New tab inherits window shortcut mode.
    deal.ensure(
        _WINDOW_CREATE_PREDICATES["p_03"],
        message="new tab inherits window shortcut mode",
    ),
)


class _WindowDeleteArgs(TypedDict):
    """Arguments used by window delete validators."""

    self: _WindowState
    result: object


class _WindowDeletePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowDeleteArgs], bool]
    p_02: Callable[[_WindowDeleteArgs], bool]


_WINDOW_DELETE_PREDICATES: _WindowDeletePredicates = {
    # At least one tab remains.
    "p_01": lambda _: _["self"].tabs.count() >= 1,
    # Refusal means the final tab was retained.
    "p_02": lambda _: _["result"] is not False or _["self"].tabs.count() == 1,
}


window_delete = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Explicit Boolean command outcome.
    deal.ensure(
        OUTCOME_POST["p_01"], message="explicit Boolean command outcome"
    ),
    # At least one tab remains.
    deal.ensure(
        _WINDOW_DELETE_PREDICATES["p_01"], message="at least one tab remains"
    ),
    # Refusal means the final tab was retained.
    deal.ensure(
        _WINDOW_DELETE_PREDICATES["p_02"],
        message="refusal means the final tab was retained",
    ),
)


class _WindowActivateArgs(TypedDict):
    """Arguments used by window activate validators."""

    self: _WindowState
    index: int


class _WindowActivatePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowActivateArgs], bool]
    p_02: Callable[[_WindowActivateArgs], bool]


_WINDOW_ACTIVATE_PREDICATES: _WindowActivatePredicates = {
    # Qt currentChanged index is an integer.
    "p_01": lambda _: is_(type(_["index"]), int),
    # Activation index is minus one or an existing tab index.
    "p_02": lambda _: -1 <= _["index"] < _["self"].tabs.count(),
}


window_activate = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Qt currentChanged index is an integer.
    deal.pre(
        _WINDOW_ACTIVATE_PREDICATES["p_01"],
        message="Qt currentChanged index is an integer",
    ),
    # Activation index is minus one or an existing tab index.
    deal.pre(
        _WINDOW_ACTIVATE_PREDICATES["p_02"],
        message="activation index is minus one or an existing tab index",
    ),
)


class _WindowActionButtonArgs(TypedDict):
    """Arguments used by window action button validators."""

    action: str
    _checked: bool


class _WindowActionButtonPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowActionButtonArgs], bool]
    p_02: Callable[[_WindowActionButtonArgs], bool]


_WINDOW_ACTION_BUTTON_PREDICATES: _WindowActionButtonPredicates = {
    # Button dispatch is restricted to declared commands.
    "p_01": lambda _: _["action"] in _COMMANDS,
    # Qt clicked payload is a Boolean check state.
    "p_02": lambda _: isinstance(cast(object, _["_checked"]), bool),
}


window_action_button = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Button dispatch is restricted to declared commands.
    deal.pre(
        _WINDOW_ACTION_BUTTON_PREDICATES["p_01"],
        message="button dispatch is restricted to declared commands",
    ),
    # Qt clicked payload is a Boolean check state.
    deal.pre(
        _WINDOW_ACTION_BUTTON_PREDICATES["p_02"],
        message="Qt clicked payload is a Boolean check state",
    ),
)


class _WindowArrowButtonArgs(TypedDict):
    """Arguments used by window arrow button validators."""

    key: int
    _checked: bool


class _WindowArrowButtonPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowArrowButtonArgs], bool]
    p_02: Callable[[_WindowArrowButtonArgs], bool]


_WINDOW_ARROW_BUTTON_PREDICATES: _WindowArrowButtonPredicates = {
    # Arrow button uses a physical arrow direction.
    "p_01": lambda _: _["key"] in {key for _, _, key in ARROWS},
    # Qt clicked payload is a Boolean check state.
    "p_02": lambda _: isinstance(cast(object, _["_checked"]), bool),
}


window_arrow_button = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Arrow button uses a physical arrow direction.
    deal.pre(
        _WINDOW_ARROW_BUTTON_PREDICATES["p_01"],
        message="arrow button uses a physical arrow direction",
    ),
    # Qt clicked payload is a Boolean check state.
    deal.pre(
        _WINDOW_ARROW_BUTTON_PREDICATES["p_02"],
        message="Qt clicked payload is a Boolean check state",
    ),
)


class _WindowShortcutsArgs(TypedDict):
    """Arguments used by window shortcuts validators."""

    self: _WindowState
    enabled: bool


class _WindowShortcutsPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowShortcutsArgs], bool]
    p_02: Callable[[_WindowShortcutsArgs], bool]
    p_03: Callable[[_WindowShortcutsArgs], bool]
    p_04: Callable[[_WindowShortcutsArgs], bool]


_WINDOW_SHORTCUTS_PREDICATES: _WindowShortcutsPredicates = {
    # Shortcut state is an explicit Boolean.
    "p_01": lambda _: isinstance(cast(object, _["enabled"]), bool),
    # Toggle checkbox reflects the requested state.
    "p_02": lambda _: _["self"].shortcut_toggle.isChecked() == _["enabled"],
    # Toggle label reflects the requested state.
    "p_03": lambda _: (
        _["self"].shortcut_toggle.text()
        == ("Shortcuts: On" if _["enabled"] else "Shortcuts: Off")
    ),
    # Every existing native editor has the requested shortcut state.
    "p_04": lambda _: _tab_modes(_["self"], _["enabled"]),
}


window_shortcuts = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Shortcut state is an explicit Boolean.
    deal.pre(
        _WINDOW_SHORTCUTS_PREDICATES["p_01"],
        message="shortcut state is an explicit Boolean",
    ),
    # Toggle checkbox reflects the requested state.
    deal.ensure(
        _WINDOW_SHORTCUTS_PREDICATES["p_02"],
        message="toggle checkbox reflects the requested state",
    ),
    # Toggle label reflects the requested state.
    deal.ensure(
        _WINDOW_SHORTCUTS_PREDICATES["p_03"],
        message="toggle label reflects the requested state",
    ),
    # Every existing native editor has the requested shortcut state.
    deal.ensure(
        _WINDOW_SHORTCUTS_PREDICATES["p_04"],
        message=("every existing native editor has the requested "
                 "shortcut state"),
    ),
)


class _WindowRefreshArgs(TypedDict):
    """Arguments used by window refresh validators."""

    self: _WindowState


class _WindowRefreshPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowRefreshArgs], bool]
    p_02: Callable[[_WindowRefreshArgs], bool]


_WINDOW_REFRESH_PREDICATES: _WindowRefreshPredicates = {
    # Delete-tab control reflects the number of pages.
    "p_01": lambda _: (
        _["self"]
        .buttons["delete_tab"]
        .isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        == (_["self"].tabs.count() > 1)
    ),
    # Selection-required controls reflect the current page only.
    "p_02": lambda _: _selection_buttons_match(_["self"]),
}


window_refresh = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Delete-tab control reflects the number of pages.
    deal.ensure(
        _WINDOW_REFRESH_PREDICATES["p_01"],
        message="delete-tab control reflects the number of pages",
    ),
    # Selection-required controls reflect the current page only.
    deal.ensure(
        _WINDOW_REFRESH_PREDICATES["p_02"],
        message="selection-required controls reflect the current page only",
    ),
)


class _WindowPerformArgs(TypedDict):
    """Arguments used by window perform validators."""

    action: str


class _WindowPerformPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowPerformArgs], bool]


_WINDOW_PERFORM_PREDICATES: _WindowPerformPredicates = {
    # Dispatch receives a command name string.
    "p_01": lambda _: isinstance(cast(object, _["action"]), str),
}


window_perform = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Dispatch receives a command name string.
    deal.pre(
        _WINDOW_PERFORM_PREDICATES["p_01"],
        message="dispatch receives a command name string",
    ),
    # Explicit Boolean command outcome.
    deal.ensure(
        OUTCOME_POST["p_01"], message="explicit Boolean command outcome"
    ),
)


class _WindowRouteArgs(TypedDict):
    """Arguments used by window route validators."""

    action: str


class _WindowRoutePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowRouteArgs], bool]


_WINDOW_ROUTE_PREDICATES: _WindowRoutePredicates = {
    # Dispatch receives a command name string.
    "p_01": lambda _: isinstance(cast(object, _["action"]), str),
}


window_route = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Dispatch receives a command name string.
    deal.pre(
        _WINDOW_ROUTE_PREDICATES["p_01"],
        message="dispatch receives a command name string",
    ),
    # Explicit Boolean command outcome.
    deal.ensure(
        OUTCOME_POST["p_01"], message="explicit Boolean command outcome"
    ),
)


class _WindowSelectionArgs(TypedDict):
    """Arguments used by window selection validators."""

    action: str


class _WindowSelectionPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowSelectionArgs], bool]


_WINDOW_SELECTION_PREDICATES: _WindowSelectionPredicates = {
    # Selection command name is textual.
    "p_01": lambda _: isinstance(cast(object, _["action"]), str),
}


window_selection = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Attach fresh documented lifecycle preconditions.
    live_origin,
    # Selection command name is textual.
    deal.pre(
        _WINDOW_SELECTION_PREDICATES["p_01"],
        message="selection command name is textual",
    ),
    # Explicit Boolean command outcome.
    deal.ensure(
        OUTCOME_POST["p_01"], message="explicit Boolean command outcome"
    ),
)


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


_WINDOW_COPY_PREDICATES: _WindowCopyPredicates = {
    # Copy and cut receive a nonempty selected union.
    "p_01": lambda _: bool(_["ranges"]),
    # Selection stays within the originating document.
    "p_02": lambda _: within(
        _["ranges"], _["editor"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Cut is an explicit Boolean flag.
    "p_03": lambda _: isinstance(cast(object, _["cut"]), bool),
}


window_copy = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Attach fresh documented lifecycle preconditions.
    live_origin,
    # Copy and cut receive a nonempty selected union.
    deal.pre(
        _WINDOW_COPY_PREDICATES["p_01"],
        message="copy and cut receive a nonempty selected union",
    ),
    # Selection stays within the originating document.
    deal.pre(
        _WINDOW_COPY_PREDICATES["p_02"],
        message="selection stays within the originating document",
    ),
    # Cut is an explicit Boolean flag.
    deal.pre(
        _WINDOW_COPY_PREDICATES["p_03"],
        message="cut is an explicit Boolean flag",
    ),
    # Explicit Boolean command outcome.
    deal.ensure(
        OUTCOME_POST["p_01"], message="explicit Boolean command outcome"
    ),
)


class _WindowPasteArgs(TypedDict):
    """Arguments used by window paste validators."""

    editor: S
    ranges: Sequence[Range]


class _WindowPastePredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowPasteArgs], bool]
    p_02: Callable[[_WindowPasteArgs], bool]


_WINDOW_PASTE_PREDICATES: _WindowPastePredicates = {
    # Clipboard operation receives reusable ranges.
    "p_01": lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Replacement endpoints stay within the originating document.
    "p_02": lambda _: within(
        _["ranges"], _["editor"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
}


window_paste = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Attach fresh documented lifecycle preconditions.
    live_origin,
    # Clipboard operation receives reusable ranges.
    deal.pre(
        _WINDOW_PASTE_PREDICATES["p_01"],
        message="clipboard operation receives reusable ranges",
    ),
    # Replacement endpoints stay within the originating document.
    deal.pre(
        _WINDOW_PASTE_PREDICATES["p_02"],
        message="replacement endpoints stay within the originating document",
    ),
    # Explicit Boolean command outcome.
    deal.ensure(
        OUTCOME_POST["p_01"], message="explicit Boolean command outcome"
    ),
)


class _WindowSwapArgs(TypedDict):
    """Arguments used by window swap validators."""

    editor: S
    ranges: Sequence[Range]
    outgoing: bytes


class _WindowSwapPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowSwapArgs], bool]
    p_02: Callable[[_WindowSwapArgs], bool]
    p_03: Callable[[_WindowSwapArgs], bool]


_WINDOW_SWAP_PREDICATES: _WindowSwapPredicates = {
    # Clipboard operation receives reusable ranges.
    "p_01": lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Replacement endpoints stay within the originating document.
    "p_02": lambda _: within(
        _["ranges"], _["editor"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Outgoing swap payload is bytes.
    "p_03": lambda _: isinstance(cast(object, _["outgoing"]), bytes),
}


window_swap = deal.chain(
    # Attach fresh documented lifecycle preconditions.
    live_widget,
    # Attach fresh documented lifecycle preconditions.
    live_origin,
    # Clipboard operation receives reusable ranges.
    deal.pre(
        _WINDOW_SWAP_PREDICATES["p_01"],
        message="clipboard operation receives reusable ranges",
    ),
    # Replacement endpoints stay within the originating document.
    deal.pre(
        _WINDOW_SWAP_PREDICATES["p_02"],
        message="replacement endpoints stay within the originating document",
    ),
    # Outgoing swap payload is bytes.
    deal.pre(
        _WINDOW_SWAP_PREDICATES["p_03"],
        message="outgoing swap payload is bytes",
    ),
    # Explicit Boolean command outcome.
    deal.ensure(
        OUTCOME_POST["p_01"], message="explicit Boolean command outcome"
    ),
)
