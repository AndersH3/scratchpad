# Typed contracts for scratchpad window and clipboard command orchestration.
"""Read-only validation of native tab, toolbar and command boundaries."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from operator import is_
from typing import TYPE_CHECKING, TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_core import Range
from scratchpad_keys import ACTIONS, ARROWS
from scratchpad_native_contracts import within
from scratchpad_qt import NO_FOCUS, QtCore, QtWidgets, S, sip

if TYPE_CHECKING:
    from scratchpad_types import ClipboardAccess, EditorState, WindowState

_COMMANDS = {name for name, *_ in ACTIONS} | {"create_tab", "delete_tab"}
_SELECTION = {"cut", "copy", "delete_selected", "swap_selected"}


class _TabModesSpec(TypedDict):
    """Deal argument namespace for _tab_modes."""

    window: WindowState
    enabled: bool
    result: bool


_TAB_MODES_CHECKS: tuple[Callable[[_TabModesSpec], bool], ...] = (
    # Read native state only on the owning thread.
    lambda _: _["window"].tabs.thread() == QtCore.QThread.currentThread(),
    # The tab container must still be alive.
    lambda _: not sip.isdeleted(_["window"].tabs),
    # Require enabled to be bool.
    lambda _: isinstance(cast(object, _["enabled"]), bool),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # A container with no pages cannot disagree with the mode.
    lambda _: _["window"].tabs.count() > 0 or _["result"],
    # The returned mode agreement includes each Scintilla page.
    lambda _: (
        not _["result"]
        or all(
            not isinstance(page, S)
            or cast("EditorState", page).shortcuts_enabled == _["enabled"]
            for i in range(_["window"].tabs.count())
            if (page := _["window"].tabs.widget(i)) is not None
        )
    ),
)


# Read native Qt state without changing clipboard or document contents.
@deal.has("global")
# The returned mode agreement includes each Scintilla page.
@deal.ensure(
    _TAB_MODES_CHECKS[5],
    message="the returned mode agreement includes each scintilla page",
)
# A container with no pages cannot disagree with the mode.
@deal.ensure(
    _TAB_MODES_CHECKS[4],
    message="a container with no pages cannot disagree with the mode",
)
# Return an actual Boolean.
@deal.ensure(
    _TAB_MODES_CHECKS[3],
    message="return an actual boolean",
)
# Require enabled to be bool.
@deal.pre(
    _TAB_MODES_CHECKS[2],
    message="require enabled to be bool",
)
# Read native state only on the owning thread.
@deal.pre(
    _TAB_MODES_CHECKS[0],
    message="read native state only on the owning thread",
)
# The tab container must still be alive.
@deal.pre(
    _TAB_MODES_CHECKS[1],
    message="the tab container must still be alive",
)
# Check window-wide mode without accessing a deleted or hidden active page.
def _tab_modes(window: WindowState, enabled: bool) -> bool:
    """Verify each native tab carries the requested mode."""
    for index in range(window.tabs.count()):
        page = window.tabs.widget(index)
        if (
            isinstance(page, S)
            and cast("EditorState", page).shortcuts_enabled != enabled
        ):
            return False
    return True


class _SelectionButtonsMatchSpec(TypedDict):
    """Deal argument namespace for _selection_buttons_match."""

    window: WindowState
    result: bool


_SELECTION_BUTTONS_MATCH_CHECKS: tuple[
    Callable[[_SelectionButtonsMatchSpec], bool], ...
] = (
    # Read native state only on the owning thread.
    lambda _: _["window"].tabs.thread() == QtCore.QThread.currentThread(),
    # The tab container must still be alive.
    lambda _: not sip.isdeleted(_["window"].tabs),
    # The expected selection controls exist.
    lambda _: _SELECTION <= _["window"].buttons.keys(),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # A matching empty tab state has disabled selection controls.
    lambda _: (
        not _["result"]
        or _["window"].tabs.currentWidget() is not None
        or all(
            not _["window"]
            .buttons[name]
            .isEnabledTo(cast(QtWidgets.QWidget, _["window"]))
            for name in _SELECTION
        )
    ),
)


# Read native Qt state without changing clipboard or document contents.
@deal.has("global")
# A matching empty tab state has disabled selection controls.
@deal.ensure(
    _SELECTION_BUTTONS_MATCH_CHECKS[4],
    message="a matching empty tab state has disabled selection controls",
)
# Return an actual Boolean.
@deal.ensure(
    _SELECTION_BUTTONS_MATCH_CHECKS[3],
    message="return an actual boolean",
)
# The expected selection controls exist.
@deal.pre(
    _SELECTION_BUTTONS_MATCH_CHECKS[2],
    message="the expected selection controls exist",
)
# Read native state only on the owning thread.
@deal.pre(
    _SELECTION_BUTTONS_MATCH_CHECKS[0],
    message="read native state only on the owning thread",
)
# The tab container must still be alive.
@deal.pre(
    _SELECTION_BUTTONS_MATCH_CHECKS[1],
    message="the tab container must still be alive",
)
# Compare enabled controls to the actual page, never a cached selection.
def _selection_buttons_match(window: WindowState) -> bool:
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
    "p_02": lambda _: set(_["self"].buttons) == _COMMANDS,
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


class _WindowActionButtonArgs(TypedDict):
    """Arguments used by window action button validators."""

    action: str
    _checked: bool


class _WindowActionButtonPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowActionButtonArgs], bool]
    p_02: Callable[[_WindowActionButtonArgs], bool]


WINDOW_ACTION_BUTTON_PREDICATES: _WindowActionButtonPredicates = {
    # Button dispatch is restricted to declared commands.
    "p_01": lambda _: _["action"] in _COMMANDS,
    # Qt clicked payload is a Boolean check state.
    "p_02": lambda _: isinstance(cast(object, _["_checked"]), bool),
}


class _WindowArrowButtonArgs(TypedDict):
    """Arguments used by window arrow button validators."""

    key: int
    _checked: bool


class _WindowArrowButtonPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowArrowButtonArgs], bool]
    p_02: Callable[[_WindowArrowButtonArgs], bool]


WINDOW_ARROW_BUTTON_PREDICATES: _WindowArrowButtonPredicates = {
    # Arrow button uses a physical arrow direction.
    "p_01": lambda _: _["key"] in {key for _, _, key in ARROWS},
    # Qt clicked payload is a Boolean check state.
    "p_02": lambda _: isinstance(cast(object, _["_checked"]), bool),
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
    p_04: Callable[[_WindowShortcutsArgs], bool]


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
    # Every existing native editor has the requested shortcut state.
    "p_04": lambda _: _tab_modes(_["self"], _["enabled"]),
}


class _WindowRefreshArgs(TypedDict):
    """Arguments used by window refresh validators."""

    self: WindowState


class _WindowRefreshPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowRefreshArgs], bool]
    p_02: Callable[[_WindowRefreshArgs], bool]


WINDOW_REFRESH_PREDICATES: _WindowRefreshPredicates = {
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


class _WindowPerformArgs(TypedDict):
    """Arguments used by window perform validators."""

    action: str


class _WindowPerformPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowPerformArgs], bool]


WINDOW_PERFORM_PREDICATES: _WindowPerformPredicates = {
    # Dispatch receives a command name string.
    "p_01": lambda _: isinstance(cast(object, _["action"]), str),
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

    editor: S
    ranges: Sequence[Range]
    outgoing: bytes


class _WindowSwapPredicates(TypedDict):
    """Typed boolean validators used by Deal."""

    p_01: Callable[[_WindowSwapArgs], bool]
    p_02: Callable[[_WindowSwapArgs], bool]
    p_03: Callable[[_WindowSwapArgs], bool]


WINDOW_SWAP_PREDICATES: _WindowSwapPredicates = {
    # Clipboard operation receives reusable ranges.
    "p_01": lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # Replacement endpoints stay within the originating document.
    "p_02": lambda _: within(
        _["ranges"], _["editor"].SendScintilla(S.SCI_GETLENGTH), ordered=True
    ),
    # Outgoing swap payload is bytes.
    "p_03": lambda _: isinstance(cast(object, _["outgoing"]), bytes),
}
