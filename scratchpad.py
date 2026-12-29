# Application entry point and tabbed scratchpad controls.

"""Memory-only tabbed scratchpad using native Scintilla."""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from functools import partial
from typing import TYPE_CHECKING, cast

# Keep public Qt aliases for scripts/tests using the historical entry point.
import scratchpad_contracts as deal
import scratchpad_native_contracts as native
import scratchpad_window_contracts as window_contracts
import scratchpad_window_invariants as wi
from scratchpad_clipboard import clipboard_transfer
from scratchpad_core import (
    TypingPlan,
    complement,
    merge_ranges,
    normalize,
    selection_bytes,
    typing_carets,
    union_ranges,
)
from scratchpad_editor import (
    WINDOWS_KEYPAD_ARROW_VIRTUAL_KEYS,
    Editor,
)
from scratchpad_key_helpers import (
    ARROW_ACTIONS,
    INSERTABLE_TEXT,
    TOOLBAR_ACTIONS,
)
from scratchpad_keys import (
    ACTIONS,
    ARROWS,
    NAVIGATION,
    KeyEvent,
    is_keypad_navigation,
    route_key,
)
from scratchpad_qt import (
    NO_FOCUS,
    Event,
    Key,
    Mod,
    Qsci,
    Qt,
    QtCore,
    QtGui,
    QtWidgets,
    S,
    sip,
)
from scratchpad_transactions import (
    SELECTION_REQUIRED,
    perform_selection_action,
    swap,
)
from scratchpad_zoom import change_zoom

if TYPE_CHECKING:
    from scratchpad_types import ClipboardAccess

__all__ = [
    "ACTIONS",
    "ARROWS",
    "NAVIGATION",
    "WINDOWS_KEYPAD_ARROW_VIRTUAL_KEYS",
    "Editor",
    "Event",
    "Key",
    "KeyEvent",
    "Mod",
    "Qsci", "Qt", "QtCore", "QtGui", "QtWidgets",
    "S",
    "Scratchpad",
    "TypingPlan",
    "clipboard_transfer",
    "complement",
    "is_keypad_navigation",
    "main",
    "merge_ranges",
    "normalize",
    "route_key",
    "selection_bytes",
    "sip",
    "start_application",
    "typing_carets",
    "union_ranges",
]


class Scratchpad(QtWidgets.QWidget):
    """Independent native editors in tabs, with one shared toolbar."""

    # Tab container remains owned by window.
    @deal.ensure(wi.STATE[0], message='tab container remains owned by window')
    # Tab bar cannot steal typing focus.
    @deal.ensure(wi.STATE[4], message='tab bar cannot steal typing focus')
    # Tab bar cannot accept native drops.
    @deal.ensure(wi.STATE[5], message='tab bar cannot accept native drops')
    # Removal selects the right neighbor.
    @deal.ensure(wi.STATE[6], message='removal selects the right neighbor')
    # Active tab index is within membership.
    @deal.ensure(wi.STATE[11], message='active tab index is within membership')
    # All tabs share the selected shortcut mode.
    @deal.ensure(wi.STATE[16],
                 message='all tabs share the selected shortcut mode')
    # Editing command set has no file operations.
    @deal.ensure(wi.STATE[17],
                 message='editing command set has no file operations')
    # Cursor controls cover declared arrows.
    @deal.ensure(wi.STATE[18], message='cursor controls cover declared arrows')
    # Window caption remains the scratchpad name.
    @deal.ensure(wi.STATE[37],
                 message='window caption remains the scratchpad name')
    # Scratchpad window refuses native drops.
    @deal.ensure(window_contracts.WINDOW_INIT_PREDICATES['p_06'],
                 message='scratchpad window refuses native drops')
    # Fresh shortcut toggle defaults to on.
    @deal.ensure(window_contracts.WINDOW_INIT_PREDICATES['p_05'],
                 message='fresh shortcut toggle defaults to on')
    # Fresh scratchpad starts with an empty document.
    @deal.ensure(window_contracts.WINDOW_INIT_PREDICATES['p_04'],
                 message='fresh scratchpad starts with an empty document')
    # Fresh scratchpad contains one native page.
    @deal.ensure(window_contracts.WINDOW_INIT_PREDICATES['p_03'],
                 message='fresh scratchpad contains one native page')
    # Constructor preserves the exact caller-supplied clipboard backend.
    @deal.ensure(window_contracts.WINDOW_INIT_PREDICATES['p_02'],
                 message='provided clipboard backend identity is preserved')
    # Provided clipboard exposes a callable transfer operation.
    @deal.pre(
        window_contracts.WINDOW_INIT_PREDICATES['p_01'],
        message='provided clipboard exposes a callable transfer operation',
    )
    # Construction must occur on the application's owning thread.
    @deal.pre(native.APP_PRE['p_02'],
              message='construction runs on the Qt application thread')
    # Require the QApplication before constructing native objects.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Build one shared toolbar and memory-only tab container with an initial
    # empty page.
    def __init__(self, clipboard: ClipboardAccess | None = None) -> None:
        super().__init__()
        self.setWindowTitle("Scratchpad")
        self.setAcceptDrops(False)
        self.clipboard: ClipboardAccess = (
            clipboard if clipboard is not None else clipboard_transfer
        )
        self.buttons: dict[str, QtWidgets.QPushButton] = {}
        self.arrow_buttons: dict[str, QtWidgets.QPushButton] = {}
        self.tabs: QtWidgets.QTabWidget = QtWidgets.QTabWidget(self)
        self._next_tab_number: int = 1
        self._configure_tabs()
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        self._build_toolbar(layout)
        layout.addWidget(self.tabs)
        _ = self.tabs.currentChanged.connect(self._activate_tab)
        _ = self._create_tab()
        self.resize(920, 400)

    @property
    # Check that the active page occupies the native selected index.
    @deal.ensure(window_contracts.ACTIVE_PAGE[0],
                 message="active page occupies the native selected index")
    # Check that the active page belongs to the tab widget subtree.
    @deal.ensure(window_contracts.ACTIVE_PAGE[1],
                 message="active page belongs to the tab widget subtree")
    # Check that the active editor belongs to the calling Qt thread.
    @deal.ensure(window_contracts.ACTIVE_PAGE[2],
                 message="active editor belongs to the calling Qt thread")
    # Check that the active page uses UTF-8 byte positions.
    @deal.ensure(window_contracts.ACTIVE_PAGE[3],
                 message="active page uses UTF-8 byte positions")
    # Check that the active scratchpad page is writable.
    @deal.ensure(window_contracts.ACTIVE_PAGE[4],
                 message="active scratchpad page is writable")
    # Check that the active page has no undo collection.
    @deal.ensure(window_contracts.ACTIVE_PAGE[5],
                 message="active page has no undo collection")
    # Check that the active page rejects native drops.
    @deal.ensure(window_contracts.ACTIVE_PAGE[6],
                 message="active page rejects native drops")
    # Returned page is a live Scintilla widget.
    @deal.ensure(window_contracts.WINDOW_EDITOR_PREDICATES['p_02'],
                 message='returned page is a live Scintilla widget')
    # Returned page is the current Qt widget.
    @deal.ensure(window_contracts.WINDOW_EDITOR_PREDICATES['p_01'],
                 message='returned page is the current Qt widget')
    # The tab container belongs to this window.
    @deal.pre(wi.STATE[0], message="active tab container belongs to window")
    # The tab container is accessible from its native owner thread.
    @deal.pre(wi.STATE[2], message="active tab container belongs to thread")
    # Validate native liveness before dereferencing the tab container.
    @deal.pre(wi.STATE[1], message="active tab container is live")
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Resolve the current page from Qt rather than maintaining competing tab
    # state.
    def editor(self) -> Editor:
        """Return the current native page; Qt owns all tab membership."""
        page = self.tabs.currentWidget()
        if page is None:
            raise RuntimeError("Scratchpad has no active editor tab")
        if not isinstance(page, Editor):
            raise TypeError("Scratchpad tab is not an Editor")
        return page

    # Native tab bar remains owned by its tab container.
    @deal.ensure(wi.STATE[38], message="tab bar belongs to tab container")
    # Tab container remains owned by window.
    @deal.ensure(wi.STATE[0], message='tab container remains owned by window')
    # Tab container is a live native object.
    @deal.ensure(wi.STATE[1], message='tab container is a live native object')
    # Tab container remains on owner thread.
    @deal.ensure(wi.STATE[2], message='tab container remains on owner thread')
    # Tab bar is available.
    @deal.ensure(wi.STATE[3], message='tab bar is available')
    # Tab bar cannot steal typing focus.
    @deal.ensure(wi.STATE[4], message='tab bar cannot steal typing focus')
    # Tab bar cannot accept native drops.
    @deal.ensure(wi.STATE[5], message='tab bar cannot accept native drops')
    # Removal selects the right neighbor.
    @deal.ensure(wi.STATE[6], message='removal selects the right neighbor')
    # Native tab container cannot steal editor keyboard focus.
    @deal.ensure(
        window_contracts.WINDOW_CONFIGURE_PREDICATES["p_04"],
        message="native tab container cannot steal editor keyboard focus",
    )
    # Tab container refuses native drops.
    @deal.ensure(window_contracts.WINDOW_CONFIGURE_PREDICATES['p_03'],
                 message='tab container refuses native drops')
    # Native tab reorder is disabled.
    @deal.ensure(window_contracts.WINDOW_CONFIGURE_PREDICATES['p_02'],
                 message='native tab reorder is disabled')
    # Native tabs cannot be closed by inline buttons.
    @deal.ensure(window_contracts.WINDOW_CONFIGURE_PREDICATES['p_01'],
                 message='native tabs cannot be closed by inline buttons')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Disable native focus and drop behaviors that could bypass toolbar policy.
    def _configure_tabs(self) -> None:
        """Use native mouse-operated tabs, without close icons."""
        self.tabs.setFocusPolicy(NO_FOCUS)
        self.tabs.setTabsClosable(False)
        self.tabs.setMovable(False)
        self.tabs.setAcceptDrops(False)
        tab_bar = self.tabs.tabBar()
        if tab_bar is None:
            raise RuntimeError("Qt tab bar is unavailable")
        tab_bar.setFocusPolicy(NO_FOCUS)
        tab_bar.setAcceptDrops(False)
        tab_bar.setSelectionBehaviorOnRemove(
            QtWidgets.QTabBar.SelectionBehavior.SelectRightTab
        )

    # Command buttons never steal typing focus.
    @deal.ensure(wi.STATE[19],
                 message='command buttons never steal typing focus')
    # Cursor buttons never steal typing focus.
    @deal.ensure(wi.STATE[20],
                 message='cursor buttons never steal typing focus')
    # Command buttons have no native accelerators.
    @deal.ensure(wi.STATE[21],
                 message='command buttons have no native accelerators')
    # Arrow buttons have no native accelerators.
    @deal.ensure(wi.STATE[22],
                 message='arrow buttons have no native accelerators')
    # Deletion buttons repeat while held.
    @deal.ensure(wi.STATE[23], message='deletion buttons repeat while held')
    # Other commands do not auto-repeat.
    @deal.ensure(wi.STATE[24], message='other commands do not auto-repeat')
    # All arrow buttons repeat while held.
    @deal.ensure(wi.STATE[25], message='all arrow buttons repeat while held')
    # Arrow buttons have accessible direction names.
    @deal.ensure(wi.STATE[26],
                 message='arrow buttons have accessible direction names')
    # Shortcut toggle preserves editor focus.
    @deal.ensure(wi.STATE[27],
                 message='shortcut toggle preserves editor focus')
    # Shortcut toggle has no native accelerator.
    @deal.ensure(wi.STATE[28],
                 message='shortcut toggle has no native accelerator')
    # Shortcut control supports a toggle state.
    @deal.ensure(window_contracts.WINDOW_TOOLBAR_PREDICATES['p_04'],
                 message='shortcut control supports a toggle state')
    # Arrow controls cover all four directions.
    @deal.ensure(window_contracts.WINDOW_TOOLBAR_PREDICATES['p_03'],
                 message='arrow controls cover all four directions')
    # Toolbar contains only the declared command names.
    @deal.ensure(window_contracts.WINDOW_TOOLBAR_PREDICATES['p_02'],
                 message='toolbar contains only the declared command names')
    # Toolbar is installed in a vertical Qt layout.
    @deal.pre(window_contracts.WINDOW_TOOLBAR_PREDICATES['p_01'],
              message='toolbar is installed in a vertical Qt layout')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Create controls from the shared command table without adding
    # accelerators.
    def _build_toolbar(self, layout: QtWidgets.QVBoxLayout) -> None:
        """Put tab commands first; keep the navigation controls compact."""
        toolbar = QtWidgets.QHBoxLayout()
        second_row = QtWidgets.QHBoxLayout()
        navigation_row = QtWidgets.QHBoxLayout()
        for index, (name, label, shortcut) in enumerate(TOOLBAR_ACTIONS):
            button = QtWidgets.QPushButton(label)
            button.setFocusPolicy(NO_FOCUS)
            button.setToolTip(shortcut)
            if name in ("backspace", "delete_forward"):
                button.setAutoRepeat(True)
            # Qt discards the slot return; direct callers retain the outcome.
            _ = button.clicked.connect(
                cast(Callable[..., None], partial(self.perform, name))
            )
            self.buttons[name] = button
            if name in ("zoom_in", "zoom_out"):
                # Describe the symbols for assistive technology.
                button.setAccessibleName(shortcut)
                button.setMaximumWidth(48)
            else:
                (toolbar if index < 8 else second_row).addWidget(button)
        self.shortcut_toggle: QtWidgets.QPushButton = QtWidgets.QPushButton(
            "Shortcuts: On"
        )
        self.shortcut_toggle.setCheckable(True)
        self.shortcut_toggle.setChecked(True)
        self.shortcut_toggle.setFocusPolicy(NO_FOCUS)
        self.shortcut_toggle.setToolTip(
            "Toggle keyboard shortcuts, Backspace and physical arrow keys"
        )
        _ = self.shortcut_toggle.toggled.connect(self.set_shortcuts_enabled)
        navigation_row.addWidget(self.shortcut_toggle)
        # No keyboard accelerators: native arrow keys already navigate.
        # NoFocus ensures pressing a button never steals the editor's focus.
        for label, direction, _key in ARROWS:
            button = QtWidgets.QPushButton(label)
            button.setAccessibleName("Move cursor " + direction.lower())
            button.setToolTip("Move cursor " + direction.lower())
            button.setFocusPolicy(NO_FOCUS)
            button.setAutoRepeat(True)
            button.setMaximumWidth(48)
            _ = button.clicked.connect(
                cast(
                    Callable[..., None],
                    partial(self.perform, "move_" + direction.lower()),
                )
            )
            self.arrow_buttons[direction.lower()] = button
            navigation_row.addWidget(button)
        # Zoom controls share the navigation row.
        for name in ("zoom_in", "zoom_out"):
            navigation_row.addWidget(self.buttons[name])
        for row in (toolbar, second_row, navigation_row):
            row.addStretch()
            layout.addLayout(row)

    # Tab container remains owned by window.
    @deal.ensure(wi.STATE[0], message='tab container remains owned by window')
    # Active tab index is within membership.
    @deal.ensure(wi.STATE[11], message='active tab index is within membership')
    # Native index and current widget agree.
    @deal.ensure(wi.STATE[12], message='native index and current widget agree')
    # Every page remains a live native editor.
    @deal.ensure(wi.STATE[13],
                 message='every page remains a live native editor')
    # Tab titles identify separate documents.
    @deal.ensure(wi.STATE[14],
                 message='tab titles identify separate documents')
    # Tab membership has distinct widget identities.
    @deal.ensure(wi.STATE[15],
                 message='tab membership has distinct widget identities')
    # All tabs share the selected shortcut mode.
    @deal.ensure(wi.STATE[16],
                 message='all tabs share the selected shortcut mode')
    # Delete tab enabled only with multiple pages.
    @deal.ensure(wi.STATE[30],
                 message='delete tab enabled only with multiple pages')
    # Selection tools reflect live native ranges.
    @deal.ensure(wi.STATE[31],
                 message='selection tools reflect live native ranges')
    # New tab inherits window shortcut mode.
    @deal.ensure(window_contracts.WINDOW_CREATE_PREDICATES['p_03'],
                 message='new tab inherits window shortcut mode')
    # Newly active tab starts empty.
    @deal.ensure(window_contracts.WINDOW_CREATE_PREDICATES['p_02'],
                 message='newly active tab starts empty')
    # Tab creation reports success.
    @deal.ensure(window_contracts.WINDOW_CREATE_PREDICATES['p_01'],
                 message='tab creation reports success')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Attach a separate native document and activate it while preserving other
    # pages.
    def _create_tab(self) -> bool:
        """Append an empty native editor and immediately activate it."""

        # The native container itself identifies the active document.
        editor = Editor(self.perform, self.tabs)
        editor.shortcuts_enabled = self.shortcut_toggle.isChecked()
        # Even a hidden document's update signal recomputes button state
        # from the active page, never from the signal-emitting editor.
        _ = editor.SCN_UPDATEUI.connect(self.refresh_buttons)
        # A user may have renamed another tab to a future default name.
        names = {self.tabs.tabText(i) for i in range(self.tabs.count())}
        while f"Tab {self._next_tab_number}" in names:
            self._next_tab_number += 1
        index = self.tabs.addTab(editor, f"Tab {self._next_tab_number}")
        self._next_tab_number += 1
        self.tabs.setCurrentIndex(index)
        return True

    # Tab container remains owned by window.
    @deal.ensure(wi.STATE[0], message='tab container remains owned by window')
    # Active tab index is within membership.
    @deal.ensure(wi.STATE[11], message='active tab index is within membership')
    # Native index and current widget agree.
    @deal.ensure(wi.STATE[12], message='native index and current widget agree')
    # Every page remains a live native editor.
    @deal.ensure(wi.STATE[13],
                 message='every page remains a live native editor')
    # Tab titles identify separate documents.
    @deal.ensure(wi.STATE[14],
                 message='tab titles identify separate documents')
    # Tab membership has distinct widget identities.
    @deal.ensure(wi.STATE[15],
                 message='tab membership has distinct widget identities')
    # All tabs share the selected shortcut mode.
    @deal.ensure(wi.STATE[16],
                 message='all tabs share the selected shortcut mode')
    # Delete tab enabled only with multiple pages.
    @deal.ensure(wi.STATE[30],
                 message='delete tab enabled only with multiple pages')
    # Selection tools reflect live native ranges.
    @deal.ensure(wi.STATE[31],
                 message='selection tools reflect live native ranges')
    # Refusal means the final tab was retained.
    @deal.ensure(window_contracts.WINDOW_DELETE_PREDICATES['p_02'],
                 message='refusal means the final tab was retained')
    # At least one tab remains.
    @deal.ensure(window_contracts.WINDOW_DELETE_PREDICATES['p_01'],
                 message='at least one tab remains')
    # Explicit Boolean command outcome.
    @deal.ensure(native.OUTCOME_POST['p_01'],
                 message='explicit Boolean command outcome')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Retain the final scratchpad and defer destruction of removed native
    # pages.
    def _delete_tab(self) -> bool:
        """Discard only the active tab; always retain at least one editor."""
        if self.tabs.count() <= 1:
            return False
        page = self.editor
        self.tabs.removeTab(self.tabs.currentIndex())
        # removeTab alone does not destroy a Qt page. Defer destruction
        # safely until pending native events have finished.
        page.deleteLater()
        return True

    # Ensure the renamed active page is live.
    @deal.ensure(
        window_contracts.RENAME[0], message="renamed active page is live"
    )
    # Ensure the renamed title is nonblank.
    @deal.ensure(
        window_contracts.RENAME[1], message="renamed title is nonblank"
    )
    # Ensure the renamed title has trimmed boundaries.
    @deal.ensure(
        window_contracts.RENAME[2],
        message="renamed title has trimmed boundaries",
    )
    # Ensure the renamed title excludes control characters.
    @deal.ensure(
        window_contracts.RENAME[3],
        message="renamed title excludes control characters",
    )
    # Ensure the renamed title has no mnemonic.
    @deal.ensure(
        window_contracts.RENAME[4], message="renamed title has no mnemonic"
    )
    # All tabs share the selected shortcut mode.
    @deal.ensure(
        wi.STATE[16], message="all tabs share the selected shortcut mode"
    )
    # Tab membership has distinct widget identities.
    @deal.ensure(
        wi.STATE[15], message="tab membership has distinct widget identities"
    )
    # Tab titles identify separate documents.
    @deal.ensure(
        wi.STATE[14], message="tab titles identify separate documents"
    )
    # Native index and current widget agree.
    @deal.ensure(wi.STATE[12], message="native index and current widget agree")
    # Active tab index is within membership.
    @deal.ensure(wi.STATE[11], message="active tab index is within membership")
    # A rename has an explicit success or cancellation/refusal result.
    @deal.ensure(native.OUTCOME_POST["p_01"], message="rename outcome")
    # The tab container belongs to the window.
    @deal.pre(wi.STATE[0], message="rename container belongs to window")
    # Native access must be on the tab container's thread.
    @deal.pre(wi.STATE[2], message="rename container belongs to thread")
    # Reject a destroyed container before accessing it.
    @deal.pre(wi.STATE[1], message="rename container is live")
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE["p_02"], message="rename on widget thread")
    # Reject a destroyed window before opening the dialog.
    @deal.pre(native.WIDGET_PRE["p_01"], message="rename window is live")
    # Native dialogs require a QApplication.
    @deal.pre(native.APP_PRE["p_01"], message="Qt application exists")
    # Ask Qt for plain text and recheck page identity after the nested loop.
    def _rename_tab(self) -> bool:
        """Rename only the active tab, preserving native editor state."""
        editor = self.editor
        original = self.tabs.tabText(self.tabs.currentIndex())
        title, accepted = QtWidgets.QInputDialog.getText(
            self, "Rename Tab", "New unique tab name:",
            text=original.replace("&&", "&"),
        )
        if (
            not accepted or sip.isdeleted(editor)
            or self.tabs.currentWidget() is not editor
            or self.tabs.tabText(self.tabs.currentIndex()) != original
        ):
            return False
        title = title.strip()
        # QTabBar interprets '&' as an accelerator. Double it for literal
        # display, keeping all tab selection exclusively mouse-operated.
        escaped = title.replace("&", "&&")
        index = self.tabs.indexOf(editor)
        if not INSERTABLE_TEXT.fullmatch(title) or any(
            self.tabs.tabText(i) == escaped
            for i in range(self.tabs.count()) if i != index
        ):
            _ = QtWidgets.QMessageBox.warning(
                self, "Rename Tab",
                "Enter a nonblank, unique name without control characters.",
            )
            return False
        self.tabs.setTabText(index, escaped)
        return True

    # Tab container remains owned by window.
    @deal.pre(wi.STATE[0], message='tab container remains owned by window')
    # Tab container is a live native object.
    @deal.pre(wi.STATE[1], message='tab container is a live native object')
    # Tab container remains on owner thread.
    @deal.pre(wi.STATE[2], message='tab container remains on owner thread')
    # Tab bar is available.
    @deal.pre(wi.STATE[3], message='tab bar is available')
    # Tab bar cannot steal typing focus.
    @deal.pre(wi.STATE[4], message='tab bar cannot steal typing focus')
    # Tab bar cannot accept native drops.
    @deal.pre(wi.STATE[5], message='tab bar cannot accept native drops')
    # Tab reordering remains disabled.
    @deal.pre(wi.STATE[7], message='tab reordering remains disabled')
    # Inline tab closing remains disabled.
    @deal.pre(wi.STATE[8], message='inline tab closing remains disabled')
    # Container cannot accept native drops.
    @deal.pre(wi.STATE[9], message='container cannot accept native drops')
    # Container cannot steal keyboard focus.
    @deal.pre(wi.STATE[10], message='container cannot steal keyboard focus')
    # Activation index is minus one or an existing tab index.
    @deal.pre(window_contracts.WINDOW_ACTIVATE_PREDICATES['p_02'],
              message='activation index is minus one or an existing tab index')
    # Qt currentChanged index is an integer.
    @deal.pre(window_contracts.WINDOW_ACTIVATE_PREDICATES['p_01'],
              message='Qt currentChanged index is an integer')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Reconcile active-page controls and focus after Qt changes its current
    # index.
    def _activate_tab(self, index: int) -> None:
        """Refresh active selection controls and direct typing to that page."""
        if index >= 0:
            self.refresh_buttons()
            self.editor.setFocus()

    # Command buttons never steal typing focus.
    @deal.ensure(wi.STATE[19],
                 message='command buttons never steal typing focus')
    # Cursor buttons never steal typing focus.
    @deal.ensure(wi.STATE[20],
                 message='cursor buttons never steal typing focus')
    # Command buttons have no native accelerators.
    @deal.ensure(wi.STATE[21],
                 message='command buttons have no native accelerators')
    # Arrow buttons have no native accelerators.
    @deal.ensure(wi.STATE[22],
                 message='arrow buttons have no native accelerators')
    # Shortcut toggle preserves editor focus.
    @deal.ensure(wi.STATE[27],
                 message='shortcut toggle preserves editor focus')
    # Shortcut control can represent both modes.
    @deal.ensure(wi.STATE[29],
                 message='shortcut control can represent both modes')
    # Ordinary toolbar commands remain enabled.
    @deal.ensure(wi.STATE[32],
                 message='ordinary toolbar commands remain enabled')
    # Mouse cursor buttons remain enabled.
    @deal.ensure(wi.STATE[33], message='mouse cursor buttons remain enabled')
    # Shortcut toggle remains enabled.
    @deal.ensure(wi.STATE[34], message='shortcut toggle remains enabled')
    # Every existing native editor has the requested shortcut state.
    @deal.ensure(
        wi.STATE[16],
        message="every native editor has the requested shortcut state",
    )
    # Toggle label reflects the requested state.
    @deal.ensure(window_contracts.WINDOW_SHORTCUTS_PREDICATES['p_03'],
                 message='toggle label reflects the requested state')
    # Toggle checkbox reflects the requested state.
    @deal.ensure(window_contracts.WINDOW_SHORTCUTS_PREDICATES['p_02'],
                 message='toggle checkbox reflects the requested state')
    # Shortcut state is an explicit Boolean.
    @deal.pre(window_contracts.WINDOW_SHORTCUTS_PREDICATES['p_01'],
              message='shortcut state is an explicit Boolean')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Synchronize the window-wide toggle with every existing native editor.
    def set_shortcuts_enabled(self, enabled: bool) -> None:
        """Toggle keyboard commands; leave mouse-operated commands active."""
        # This is one window-wide toggle, including tabs created later.
        # Also synchronize a direct call to this public setter.
        if self.shortcut_toggle.isChecked() != enabled:
            # A direct call updates button and editors without recursively
            # re-entering the setter through the button's toggled signal.
            with QtCore.QSignalBlocker(self.shortcut_toggle):
                self.shortcut_toggle.setChecked(enabled)
        for index in range(self.tabs.count()):
            page = self.tabs.widget(index)
            if isinstance(page, Editor):
                page.shortcuts_enabled = enabled
        self.shortcut_toggle.setText(
            "Shortcuts: On" if enabled else "Shortcuts: Off"
        )

    # Editing command set has no file operations.
    @deal.ensure(wi.STATE[17],
                 message='editing command set has no file operations')
    # Cursor controls cover declared arrows.
    @deal.ensure(wi.STATE[18], message='cursor controls cover declared arrows')
    # Command buttons never steal typing focus.
    @deal.ensure(wi.STATE[19],
                 message='command buttons never steal typing focus')
    # Cursor buttons never steal typing focus.
    @deal.ensure(wi.STATE[20],
                 message='cursor buttons never steal typing focus')
    # Shortcut toggle preserves editor focus.
    @deal.ensure(wi.STATE[27],
                 message='shortcut toggle preserves editor focus')
    # Shortcut control can represent both modes.
    @deal.ensure(wi.STATE[29],
                 message='shortcut control can represent both modes')
    # Ordinary toolbar commands remain enabled.
    @deal.ensure(wi.STATE[32],
                 message='ordinary toolbar commands remain enabled')
    # Mouse cursor buttons remain enabled.
    @deal.ensure(wi.STATE[33], message='mouse cursor buttons remain enabled')
    # Shortcut toggle remains enabled.
    @deal.ensure(wi.STATE[34], message='shortcut toggle remains enabled')
    # Cut availability follows the current document's selection.
    @deal.ensure(
        window_contracts.WINDOW_REFRESH_PREDICATES["p_02"],
        message="cut availability reflects active selection",
    )
    # Copy availability follows the current document's selection.
    @deal.ensure(
        window_contracts.WINDOW_REFRESH_PREDICATES["p_03"],
        message="copy availability reflects active selection",
    )
    # Delete selected availability follows the current document's selection.
    @deal.ensure(
        window_contracts.WINDOW_REFRESH_PREDICATES["p_04"],
        message="delete selected availability reflects active selection",
    )
    # Swap selected availability follows the current document's selection.
    @deal.ensure(
        window_contracts.WINDOW_REFRESH_PREDICATES["p_05"],
        message="swap selected availability reflects active selection",
    )
    # Delete-tab control reflects the number of pages.
    @deal.ensure(window_contracts.WINDOW_REFRESH_PREDICATES['p_01'],
                 message='delete-tab control reflects the number of pages')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Read the active selection to prevent stale hidden-page signals driving
    # controls.
    def refresh_buttons(self, *_: object) -> None:
        """Refresh tab deletion and selection buttons from the active page."""
        page = self.tabs.currentWidget()
        selected = page is not None and not self.editor.SendScintilla(
            S.SCI_GETSELECTIONEMPTY
        )
        self.buttons["delete_tab"].setEnabled(self.tabs.count() > 1)
        for name in SELECTION_REQUIRED:
            self.buttons[name].setEnabled(selected)

    # Active tab index is within membership.
    @deal.ensure(wi.STATE[11], message='active tab index is within membership')
    # Native index and current widget agree.
    @deal.ensure(wi.STATE[12], message='native index and current widget agree')
    # Every page remains a live native editor.
    @deal.ensure(wi.STATE[13],
                 message='every page remains a live native editor')
    # Tab membership has distinct widget identities.
    @deal.ensure(wi.STATE[15],
                 message='tab membership has distinct widget identities')
    # All tabs share the selected shortcut mode.
    @deal.ensure(wi.STATE[16],
                 message='all tabs share the selected shortcut mode')
    # Editing command set has no file operations.
    @deal.ensure(wi.STATE[17],
                 message='editing command set has no file operations')
    # Cursor controls cover declared arrows.
    @deal.ensure(wi.STATE[18], message='cursor controls cover declared arrows')
    # Delete tab enabled only with multiple pages.
    @deal.ensure(wi.STATE[30],
                 message='delete tab enabled only with multiple pages')
    # Selection tools reflect live native ranges.
    @deal.ensure(wi.STATE[31],
                 message='selection tools reflect live native ranges')
    # Ordinary toolbar commands remain enabled.
    @deal.ensure(wi.STATE[32],
                 message='ordinary toolbar commands remain enabled')
    # Mouse cursor buttons remain enabled.
    @deal.ensure(wi.STATE[33], message='mouse cursor buttons remain enabled')
    # Explicit Boolean command outcome.
    @deal.ensure(native.OUTCOME_POST['p_01'],
                 message='explicit Boolean command outcome')
    # Qt clicked carries a Boolean; its check state never changes dispatch.
    @deal.pre(
        window_contracts.WINDOW_PERFORM_PREDICATES["p_02"],
        message="Qt clicked payload is a Boolean check state",
    )
    # Only actual command and mouse-direction names can dispatch.
    @deal.pre(
        window_contracts.WINDOW_PERFORM_PREDICATES["p_03"],
        message="dispatch command is declared",
    )
    # Dispatch receives a command name string.
    @deal.pre(window_contracts.WINDOW_PERFORM_PREDICATES['p_01'],
              message='dispatch receives a command name string')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Refresh toolbar state even if a command fails or raises while
    # dispatching.
    def perform(self, action: str, _checked: bool = False) -> bool:
        """Dispatch commands and mouse directions; ignore Qt check state."""
        try:
            return self._perform(action)
        finally:
            self.refresh_buttons()

    # A successful clear-tab leaves only an empty byte document.
    @deal.ensure(window_contracts.CLEAR_TAB[0], message="cleared tab is empty")
    # A successful clear-tab collapses every selection at position zero.
    @deal.ensure(window_contracts.CLEAR_TAB[1],
                 message="cleared tab has one caret at zero")
    # Active tab index is within membership.
    @deal.ensure(wi.STATE[11], message='active tab index is within membership')
    # Native index and current widget agree.
    @deal.ensure(wi.STATE[12], message='native index and current widget agree')
    # Every page remains a live native editor.
    @deal.ensure(wi.STATE[13],
                 message='every page remains a live native editor')
    # Tab titles identify separate documents.
    @deal.ensure(wi.STATE[14],
                 message='tab titles identify separate documents')
    # Tab membership has distinct widget identities.
    @deal.ensure(wi.STATE[15],
                 message='tab membership has distinct widget identities')
    # All tabs share the selected shortcut mode.
    @deal.ensure(wi.STATE[16],
                 message='all tabs share the selected shortcut mode')
    # Editing command set has no file operations.
    @deal.ensure(wi.STATE[17],
                 message='editing command set has no file operations')
    # Cursor controls cover declared arrows.
    @deal.ensure(wi.STATE[18], message='cursor controls cover declared arrows')
    # Window clipboard exposes a transfer operation.
    @deal.ensure(wi.STATE[35],
                 message='window clipboard exposes a transfer operation')
    # Explicit Boolean command outcome.
    @deal.ensure(native.OUTCOME_POST['p_01'],
                 message='explicit Boolean command outcome')
    # Even a direct invocation of the inner dispatcher must use a declared
    # command; do not rely on the toolbar's separate validation.
    @deal.pre(window_contracts.WINDOW_PERFORM_PREDICATES["p_03"],
              message="dispatch command is declared")
    # Dispatch receives a command name string.
    @deal.pre(window_contracts.WINDOW_ROUTE_PREDICATES['p_01'],
              message='dispatch receives a command name string')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Handle tab and whole-document operations before consulting selected
    # ranges.
    def _perform(self, action: str) -> bool:
        """Route commands; keep selection requirements in one place."""
        tabs = {
            "create_tab": self._create_tab,
            "delete_tab": self._delete_tab,
            "rename_tab": self._rename_tab,
        }
        if action in tabs:
            return tabs[action]()
        if action == "clear_clipboard":
            # The native transfer verifies that no MIME formats remain.
            return self.clipboard("clear").verified is True
        editor = self.editor
        if action in ARROW_ACTIONS:
            editor.move_cursor(ARROW_ACTIONS[action])
            result = True
        elif action in ("zoom_in", "zoom_out"):
            zoom = change_zoom(editor, action == "zoom_in")
            result = zoom.after != zoom.before
        elif action in ("backspace", "delete_forward"):
            result = editor.delete_character(action == "backspace")
        elif action in ("select_all", "invert_selection", "clear_tab"):
            if action == "clear_tab":
                editor.replace_ranges([(0, editor.length())], b"")
            elif action == "select_all":
                _ = editor.SendScintilla(S.SCI_SELECTALL)
            else:
                editor.set_ranges(complement(editor.ranges(), editor.length()))
            result = self.tabs.currentWidget() is editor
        elif action == "swap_clipboard":
            # A whole-document swap must not consult the selected ranges.
            result = swap(
                self, editor, [(0, editor.length())], editor.contents()
            ) is not None
        else:
            result = perform_selection_action(self, editor, action)
        return result


# Keep the window alive alongside the Qt application for the full event loop.
LaunchSession = tuple[QtWidgets.QApplication, Scratchpad]

# Check the specific application-owned window type without a circular import.
_launch_window: Callable[[Sequence[str], LaunchSession], bool] = (
    # The second result component is a concrete Scratchpad, not any QWidget.
    lambda arguments, result: isinstance(cast(object, result[1]), Scratchpad)
)


# Application construction and showing a native window require GUI effects.
@deal.has("io", "global")
# Use the actual native clipboard transfer.
@deal.ensure(
    wi.LAUNCH_POST[11], message="launch uses native clipboard backend"
)
# Initial tab identity does not come from a filename.
@deal.ensure(wi.LAUNCH_POST[10], message="launch uses default tab name")
# Startup always enables allowed shortcuts.
@deal.ensure(wi.LAUNCH_POST[9], message="launch enables shortcuts")
# Initial native text is empty.
@deal.ensure(wi.LAUNCH_POST[8], message="launch document is empty")
# Startup creates only one tab.
@deal.ensure(wi.LAUNCH_POST[7], message="launch has exactly one tab")
# File paths and other command arguments never reach Qt.
@deal.ensure(
    wi.LAUNCH_POST[6], message="launch passes only executable argument"
)
# The window and GUI application must belong to the same native thread.
@deal.ensure(wi.LAUNCH_POST[5], message="launch window belongs to GUI thread")
# A top-level window is registered by the native library.
@deal.ensure(wi.LAUNCH_POST[4], message="launch window is top level")
# The actual window is shown before running the event loop.
@deal.ensure(wi.LAUNCH_POST[3], message="launch window is visible")
# Return the concrete scratchpad.
@deal.ensure(_launch_window, message="launch window is a scratchpad")
# Return the active process Qt application.
@deal.ensure(wi.LAUNCH_POST[2], message="launch application is Qt singleton")
# Application must be a GUI application.
@deal.ensure(wi.LAUNCH_POST[1], message="launch application is graphical")
# Preserve ownership references to both application and window.
@deal.ensure(
    wi.LAUNCH_POST[0], message="launch retains application and window"
)
# The executable argument is textual.
@deal.pre(wi.LAUNCH_PRE[4], message="launch executable argument is a string")
# An executable argument must be present.
@deal.pre(wi.LAUNCH_PRE[3], message="launch has an executable argument")
# Do not treat the characters of a path as individual arguments.
@deal.pre(wi.LAUNCH_PRE[2], message="launch receives an argument sequence")
# Construct native GUI objects only from the Python main thread.
@deal.pre(wi.LAUNCH_PRE[1], message="launch runs on main thread")
# Creating a second Qt application in the process is unsafe.
@deal.pre(wi.LAUNCH_PRE[0], message="launch starts without a Qt application")
# Separate testable native startup from the library-owned event loop.
def start_application(arguments: Sequence[str]) -> LaunchSession:
    """Create a fresh visible scratchpad without running the event loop."""
    # Ignore positional filenames and application flags: not a file editor.
    app = QtWidgets.QApplication([arguments[0]])
    window = Scratchpad()
    window.show()
    return app, window


# Native GUI event loop mutates external application state.
@deal.has('io', 'global')
# The native event-loop status must fit the actual C integer width.
@deal.ensure(native.MAIN_PREDICATES['p_07'],
             message='Qt exit status fits native integer')
# Qt exit status is an integer.
@deal.ensure(native.MAIN_PREDICATES['p_04'],
             message='Qt exit status is an integer')
# Executable argument is a string.
@deal.pre(native.MAIN_PREDICATES['p_03'],
          message='executable argument is a string')
# Process has an executable argument.
@deal.pre(native.MAIN_PREDICATES['p_02'],
          message='process has an executable argument')
# Arguments must be a sequence rather than one string of path characters.
@deal.pre(native.MAIN_PREDICATES['p_06'],
          message='process arguments are a sequence')
# Native GUI construction must occur on the main thread.
@deal.pre(native.MAIN_PREDICATES['p_05'],
          message='entry point runs on main thread')
# Entry point starts without an existing Qt application.
@deal.pre(native.MAIN_PREDICATES['p_01'],
          message='entry point starts without an existing Qt application')
# Start Qt with only the executable name so file arguments cannot load
# documents.
def main() -> int:
    """Start a fresh memory-only tabbed window and run Qt’s event loop."""
    # Retain the launch session (and its window) until Qt's loop exits.
    session = start_application(sys.argv)
    return session[0].exec()


if __name__ == "__main__":
    sys.exit(main())
