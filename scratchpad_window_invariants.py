# Native scratchpad window configuration and command postconditions.
"""Independently verify tab ownership, toolbar policy and live UI state."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from itertools import pairwise
from threading import current_thread, main_thread
from typing import TYPE_CHECKING, TypedDict, cast

from scratchpad_clipboard import clipboard_transfer
from scratchpad_geometry import Range
from scratchpad_key_helpers import TOOLBAR_ACTIONS
from scratchpad_keys import ARROWS
from scratchpad_qt import NO_FOCUS, QtCore, QtWidgets, S, sip

if TYPE_CHECKING:
    from scratchpad_swap_evidence import CopyReceipt, PasteReceipt, SwapReceipt
    from scratchpad_types import EditorState, WindowState

COMMANDS = {name for name, *_ in TOOLBAR_ACTIONS}
DIRECTIONS = {direction.lower() for _, direction, _ in ARROWS}
SELECTED = {"cut", "copy", "delete_selected", "swap_selected"}


class WindowArgs(TypedDict):
    """The concrete scratchpad window consumed by read-only checks."""

    self: WindowState


# Delete-tab enablement is the same invariant after all window mutations
# and after a toolbar-specific refresh.
delete_tab_enabled: Callable[[WindowArgs], bool] = (
    # The native control is enabled precisely when another page exists.
    lambda _: (
        _["self"].buttons["delete_tab"].isEnabledTo(
            cast(QtWidgets.QWidget, _["self"])
        ) == (_["self"].tabs.count() > 1)
    )
)


STATE: tuple[Callable[[WindowArgs], bool], ...] = (
    # Tab container remains owned by window.
    lambda _: _["self"].tabs.parent() is cast(QtWidgets.QWidget, _["self"]),
    # Tab container is a live native object.
    lambda _: not sip.isdeleted(_["self"].tabs),
    # Tab container remains on owner thread.
    lambda _: _["self"].tabs.thread() == QtCore.QThread.currentThread(),
    # Tab bar is available.
    lambda _: _["self"].tabs.tabBar() is not None,
    # Tab bar cannot steal typing focus.
    lambda _: (
        (bar := _["self"].tabs.tabBar()) is not None
        and bar.focusPolicy() == NO_FOCUS
    ),
    # Tab bar cannot accept native drops.
    lambda _: (
        (bar := _["self"].tabs.tabBar()) is not None and not bar.acceptDrops()
    ),
    # Removal selects the right neighbor.
    lambda _: (
        (bar := _["self"].tabs.tabBar()) is not None
        and bar.selectionBehaviorOnRemove()
        == QtWidgets.QTabBar.SelectionBehavior.SelectRightTab
    ),
    # Tab reordering remains disabled.
    lambda _: not _["self"].tabs.isMovable(),
    # Inline tab closing remains disabled.
    lambda _: not _["self"].tabs.tabsClosable(),
    # Container cannot accept native drops.
    lambda _: not _["self"].tabs.acceptDrops(),
    # Container cannot steal keyboard focus.
    lambda _: _["self"].tabs.focusPolicy() == NO_FOCUS,
    # Active tab index is within membership.
    lambda _: 0 <= _["self"].tabs.currentIndex() < _["self"].tabs.count(),
    # Native index and current widget agree.
    lambda _: (
        _["self"].tabs.currentWidget()
        is _["self"].tabs.widget(_["self"].tabs.currentIndex())
    ),
    # Every page remains a live native editor.
    lambda _: all(
        isinstance(page := _["self"].tabs.widget(i), S)
        and not sip.isdeleted(page)
        for i in range(_["self"].tabs.count())
    ),
    # Tab titles identify separate documents.
    lambda _: (
        len({_["self"].tabs.tabText(i) for i in range(_["self"].tabs.count())})
        == _["self"].tabs.count()
    ),
    # Tab membership has distinct widget identities.
    lambda _: (
        len(
            {
                id(_["self"].tabs.widget(i))
                for i in range(_["self"].tabs.count())
            }
        )
        == _["self"].tabs.count()
    ),
    # All tabs share the selected shortcut mode.
    lambda _: all(
        isinstance(page := _["self"].tabs.widget(i), S)
        and cast("EditorState", page).shortcuts_enabled
        == _["self"].shortcut_toggle.isChecked()
        for i in range(_["self"].tabs.count())
    ),
    # Editing command set has no file operations.
    lambda _: set(_["self"].buttons) == COMMANDS,
    # Cursor controls cover declared arrows.
    lambda _: set(_["self"].arrow_buttons) == DIRECTIONS,
    # Command buttons never steal typing focus.
    lambda _: all(
        b.focusPolicy() == NO_FOCUS for b in _["self"].buttons.values()
    ),
    # Cursor buttons never steal typing focus.
    lambda _: all(
        b.focusPolicy() == NO_FOCUS for b in _["self"].arrow_buttons.values()
    ),
    # Command buttons have no native accelerators.
    lambda _: all(b.shortcut().isEmpty() for b in _["self"].buttons.values()),
    # Arrow buttons have no native accelerators.
    lambda _: all(
        b.shortcut().isEmpty() for b in _["self"].arrow_buttons.values()
    ),
    # Deletion buttons repeat while held.
    lambda _: all(
        _["self"].buttons[name].autoRepeat()
        for name in ("backspace", "delete_forward")
    ),
    # Other commands do not auto-repeat.
    lambda _: all(
        not b.autoRepeat()
        for name, b in _["self"].buttons.items()
        if name not in ("backspace", "delete_forward")
    ),
    # All arrow buttons repeat while held.
    lambda _: all(b.autoRepeat() for b in _["self"].arrow_buttons.values()),
    # Arrow buttons have accessible direction names.
    lambda _: all(
        b.accessibleName() == "Move cursor " + direction
        for direction, b in _["self"].arrow_buttons.items()
    ),
    # Shortcut toggle preserves editor focus.
    lambda _: _["self"].shortcut_toggle.focusPolicy() == NO_FOCUS,
    # Shortcut toggle has no native accelerator.
    lambda _: _["self"].shortcut_toggle.shortcut().isEmpty(),
    # Shortcut control can represent both modes.
    lambda _: _["self"].shortcut_toggle.isCheckable(),
    # Delete tab enabled only with multiple pages.
    delete_tab_enabled,
    # Selection tools reflect live native ranges.
    lambda _: all(
        _["self"].buttons[name].isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        == (
            isinstance(page := _["self"].tabs.currentWidget(), S)
            and not bool(cast(S, page).SendScintilla(S.SCI_GETSELECTIONEMPTY))
        )
        for name in SELECTED
    ),
    # Ordinary toolbar commands remain enabled.
    lambda _: all(
        b.isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        for name, b in _["self"].buttons.items()
        if name not in SELECTED | {"delete_tab"}
    ),
    # Mouse cursor buttons remain enabled.
    lambda _: all(
        b.isEnabledTo(cast(QtWidgets.QWidget, _["self"]))
        for b in _["self"].arrow_buttons.values()
    ),
    # Shortcut toggle remains enabled.
    lambda _: _["self"].shortcut_toggle.isEnabledTo(
        cast(QtWidgets.QWidget, _["self"])
    ),
    # Window clipboard exposes the required transfer operation.
    lambda _: callable(_["self"].clipboard),
    # Window continues to reject file drops.
    lambda _: not cast(QtWidgets.QWidget, _["self"]).acceptDrops(),
    # Window caption remains the scratchpad name.
    lambda _: cast(QtWidgets.QWidget, _["self"]).windowTitle() == "Scratchpad",
    # Native tab bar remains owned by its tab container.
    lambda _: (
        (bar := _["self"].tabs.tabBar()) is not None
        and bar.parent() is _["self"].tabs
    ),
)


class Origin(WindowArgs):
    """The source editor for a clipboard operation."""

    editor: S


ORIGIN: tuple[Callable[[Origin], bool], ...] = (
    # Origin belongs to the scratchpad tabs.
    lambda _: _["self"].tabs.indexOf(_["editor"]) >= 0,
    # Origin is the active page at dispatch.
    lambda _: _["self"].tabs.currentWidget() is _["editor"],
    # Clipboard transaction has one callable native transfer operation.
    lambda _: callable(_["self"].clipboard),
    # Origin document uses UTF-8 byte coordinates.
    lambda _: _["editor"].SendScintilla(S.SCI_GETCODEPAGE) == S.SC_CP_UTF8,
    # Origin native undo collection is disabled.
    lambda _: not _["editor"].SendScintilla(S.SCI_GETUNDOCOLLECTION),
    # Origin document is writable for replacement.
    lambda _: not _["editor"].SendScintilla(S.SCI_GETREADONLY),
)


class Mutation(Origin):
    """Boolean outcome or transient successful clipboard edit receipt."""

    result: bool | CopyReceipt | PasteReceipt | SwapReceipt | None


MUTATION: tuple[Callable[[Mutation], bool], ...] = (
    # Successful mutation still targets originating page.
    lambda _: not _["result"] or _["self"].tabs.currentWidget() is _["editor"],
    # Successful mutation leaves one native selection.
    lambda _: (
        not _["result"] or _["editor"].SendScintilla(S.SCI_GETSELECTIONS) == 1
    ),
    # Successful mutation leaves a collapsed caret.
    lambda _: (
        not _["result"]
        or _["editor"].SendScintilla(S.SCI_GETCURRENTPOS)
        == _["editor"].SendScintilla(S.SCI_GETANCHOR)
    ),
    # Successful mutation caret is within document.
    lambda _: (
        not _["result"]
        or 0
        <= _["editor"].SendScintilla(S.SCI_GETCURRENTPOS)
        <= _["editor"].SendScintilla(S.SCI_GETLENGTH)
    ),
    # Successful mutation keeps native undo disabled.
    lambda _: (
        not _["result"]
        or not _["editor"].SendScintilla(S.SCI_GETUNDOCOLLECTION)
    ),
)


class Ranged(Origin):
    """The source selection passed into replacement."""

    ranges: Sequence[Range]


RANGED: tuple[Callable[[Ranged], bool], ...] = (
    # Replacement intervals are sorted and disjoint.
    lambda _: all(
        left[1] <= right[0] for left, right in pairwise(_["ranges"])
    ),
)


class Cut(Mutation, Ranged):
    """The explicit cut/copy flag and selected input."""

    cut: bool


CUT: tuple[Callable[[Cut], bool], ...] = (
    # Successful cut remains on originating tab.
    lambda _: (
        not _["result"]
        or not _["cut"]
        or _["self"].tabs.currentWidget() is _["editor"]
    ),
    # Successful cut retains one native caret.
    lambda _: (
        not _["result"]
        or not _["cut"]
        or _["editor"].SendScintilla(S.SCI_GETSELECTIONS) == 1
    ),
    # Successful cut collapses selection.
    lambda _: (
        not _["result"]
        or not _["cut"]
        or _["editor"].SendScintilla(S.SCI_GETSELECTIONEMPTY) != 0
    ),
    # Cut intervals retain selected bytes.
    lambda _: all(a < b for a, b in _["ranges"]),
)


class SelectionAction(Mutation):
    """The selection command and its Boolean result."""

    action: str


SELECTION: tuple[Callable[[SelectionAction], bool], ...] = (
    # Selection route accepts declared selection commands.
    lambda _: _["action"] in SELECTED | {"paste"},
    # Successful editing route preserves origin.
    lambda _: (
        not _["result"]
        or _["action"] == "copy"
        or _["self"].tabs.currentWidget() is _["editor"]
    ),
    # Successful editing route collapses selection.
    lambda _: (
        not _["result"]
        or _["action"] == "copy"
        or _["editor"].SendScintilla(S.SCI_GETSELECTIONEMPTY) != 0
    ),
    # Successful editing route retains one caret.
    lambda _: (
        not _["result"]
        or _["action"] == "copy"
        or _["editor"].SendScintilla(S.SCI_GETSELECTIONS) == 1
    ),
)


class _LaunchArgs(TypedDict):
    """Read-only startup contract inputs and observed launch result."""

    arguments: Sequence[str]
    result: tuple[QtWidgets.QApplication, WindowState]


LAUNCH_PRE: tuple[Callable[[_LaunchArgs], bool], ...] = (
    # Qt may only create one application object per process.
    lambda _: QtCore.QCoreApplication.instance() is None,
    # GUI creation must run in the Python main thread.
    lambda _: current_thread() is main_thread(),
    # Accept a reusable argument sequence, not a single path string.
    lambda _: (
        isinstance(cast(object, _["arguments"]), Sequence)
        and not isinstance(cast(object, _["arguments"]), (str, bytes))
    ),
    # Qt needs an executable argument, even if all other arguments are ignored.
    lambda _: bool(_["arguments"]),
    # Only the executable argument is passed through to Qt.
    lambda _: isinstance(cast(object, _["arguments"][0]), str),
)


LAUNCH_POST: tuple[Callable[[_LaunchArgs], bool], ...] = (
    # Preserve both native objects so a top-level window cannot be collected.
    lambda _: (
        isinstance(cast(object, _["result"]), tuple)
        and len(cast(tuple[object, ...], _["result"])) == 2
    ),
    # A graphical Qt application, not just a core event loop, was created.
    lambda _: isinstance(
        cast(object, _["result"][0]), QtWidgets.QApplication
    ),
    # The returned application is the native process singleton.
    lambda _: _["result"][0] is QtCore.QCoreApplication.instance(),
    # Startup shows the scratchpad before entering the native event loop.
    lambda _: cast(QtWidgets.QWidget, _["result"][1]).isVisible(),
    # The parentless scratchpad is registered in the native top-level roster.
    lambda _: (
        cast(QtWidgets.QWidget, _["result"][1])
        in _["result"][0].topLevelWidgets()
    ),
    # Both objects belong to the native GUI thread.
    lambda _: (
        cast(QtWidgets.QWidget, _["result"][1]).thread()
        == _["result"][0].thread()
    ),
    # No path or option supplied after argv[0] reaches Qt's argument parser.
    lambda _: len(_["result"][0].arguments()) == 1,
    # Start with one independent document, never restored tabs.
    lambda _: _["result"][1].tabs.count() == 1,
    # The initial document has no recovered, loaded or cached bytes.
    lambda _: _["result"][1].editor.length() == 0,
    # Every fresh launch enables the allowed keyboard shortcuts.
    lambda _: _["result"][1].shortcut_toggle.isChecked(),
    # The first tab uses the default name, never a remembered filename.
    lambda _: _["result"][1].tabs.tabText(0) == "Tab 1",
    # The launched window uses the actual native clipboard backend.
    lambda _: _["result"][1].clipboard is clipboard_transfer,
)
