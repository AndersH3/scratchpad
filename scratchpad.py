# Application entry point and tabbed scratchpad controls.

"""Memory-only tabbed scratchpad using native Scintilla."""

from __future__ import annotations

import sys
from collections.abc import Callable
from functools import partial
from typing import TYPE_CHECKING

# Keep public Qt aliases for scripts/tests using the historical entry point.
import scratchpad_contracts as deal
import scratchpad_native_contracts as native
import scratchpad_window_contracts as window_contracts
import scratchpad_window_invariants as wi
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
    Clipboard,
    Editor,
    palette_color,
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

if TYPE_CHECKING:
    from scratchpad_types import ClipboardAccess

__all__ = [
    "ACTIONS",
    "ARROWS",
    "NAVIGATION",
    "WINDOWS_KEYPAD_ARROW_VIRTUAL_KEYS",
    "Clipboard",
    "Editor",
    "Event",
    "Key",
    "KeyEvent",
    "Mod",
    "Qsci", "Qt", "QtCore", "QtGui", "QtWidgets",
    "S",
    "Scratchpad",
    "TypingPlan",
    "complement",
    "is_keypad_navigation",
    "main",
    "merge_ranges",
    "normalize",
    "palette_color",
    "route_key",
    "selection_bytes",
    "sip",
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
    @deal.ensure(wi.STATE[38],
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
    # Provided clipboard exposes a callable write operation.
    @deal.pre(window_contracts.WINDOW_INIT_PREDICATES['p_02'],
              message='provided clipboard exposes a callable write operation')
    # Provided clipboard exposes a callable read operation.
    @deal.pre(window_contracts.WINDOW_INIT_PREDICATES['p_01'],
              message='provided clipboard exposes a callable read operation')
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
            clipboard if clipboard is not None else Clipboard()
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
    # Returned page is a live Scintilla widget.
    @deal.ensure(window_contracts.WINDOW_EDITOR_PREDICATES['p_02'],
                 message='returned page is a live Scintilla widget')
    # Returned page is the current Qt widget.
    @deal.ensure(window_contracts.WINDOW_EDITOR_PREDICATES['p_01'],
                 message='returned page is the current Qt widget')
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
    @deal.ensure(wi.STATE[39], message="tab bar belongs to tab container")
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
        """Put the two tab commands first, then the existing editing tools."""
        # Keep tab management out of the keyboard policy: both new commands
        # are mouse-only. The existing ten editing commands are unchanged.
        commands = (
            ("create_tab", "Create Tab", "Create an empty scratchpad tab"),
            ("delete_tab", "Delete Tab", "Discard the active tab"),
            *((name, label, hint) for name, label, _, _, hint in ACTIONS),
        )
        toolbar = QtWidgets.QHBoxLayout()
        second_row = QtWidgets.QHBoxLayout()
        for index, (name, label, shortcut) in enumerate(commands):
            button = QtWidgets.QPushButton(label)
            button.setFocusPolicy(NO_FOCUS)
            button.setToolTip(shortcut)
            if name in ("backspace", "delete_forward"):
                button.setAutoRepeat(True)
            _ = button.clicked.connect(partial(self._button_action, name))
            self.buttons[name] = button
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
        second_row.addWidget(self.shortcut_toggle)
        # No keyboard accelerators: native arrow keys already navigate.
        # NoFocus ensures pressing a button never steals the editor's focus.
        for label, direction, key in ARROWS:
            button = QtWidgets.QPushButton(label)
            button.setAccessibleName("Move cursor " + direction.lower())
            button.setToolTip("Move cursor " + direction.lower())
            button.setFocusPolicy(NO_FOCUS)
            button.setAutoRepeat(True)
            button.setMaximumWidth(48)
            _ = button.clicked.connect(partial(self._button_arrow, key))
            self.arrow_buttons[direction.lower()] = button
            second_row.addWidget(button)
        toolbar.addStretch()
        second_row.addStretch()
        layout.addLayout(toolbar)
        layout.addLayout(second_row)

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

        active_result: Callable[[object], bool] = (
            # Compare the callback outcome to the captured native page.
            lambda result: result == (self.tabs.currentWidget() is editor)
        )

        # Query only the Qt thread that owns the originating scratchpad.
        @deal.pre(
            # Read the owner thread only after the liveness check.
            lambda: self.thread() == QtCore.QThread.currentThread(),
            message="active-page owner thread",
        )
        # The originating scratchpad must not have been destroyed.
        @deal.pre(
            # Check the lifetime of the captured Qt page container.
            lambda: not sip.isdeleted(self),
            message="live callback owner",
        )
        # Require a running Qt application before querying its active page.
        @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
        # Require the result to describe the captured native page exactly.
        @deal.ensure(active_result, message='captured page identity')
        # Do not substitute a truthy non-Boolean status for page identity.
        @deal.ensure(native.OUTCOME_POST['p_01'],
                     message='Boolean page identity')
        # Bind the callback to this page so queued keys cannot target another
        # tab.
        def is_active() -> bool:
            """Use Qt's current page to validate keyboard delivery."""
            return self.tabs.currentWidget() is editor

        editor = Editor(self.perform, is_active)
        editor.shortcuts_enabled = self.shortcut_toggle.isChecked()
        # Even a hidden document's update signal recomputes button state
        # from the active page, never from the signal-emitting editor.
        _ = editor.SCN_UPDATEUI.connect(self.refresh_buttons)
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

    # Qt clicked payload is a Boolean check state.
    @deal.pre(window_contracts.WINDOW_ACTION_BUTTON_PREDICATES['p_02'],
              message='Qt clicked payload is a Boolean check state')
    # Button dispatch is restricted to declared commands.
    @deal.pre(window_contracts.WINDOW_ACTION_BUTTON_PREDICATES['p_01'],
              message='button dispatch is restricted to declared commands')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Ignore Qt's checked argument so a mouse press invokes the named action
    # only.
    def _button_action(self, action: str, _checked: bool = False) -> None:
        """Dispatch the button command independently of its check state."""
        _ = self.perform(action)

    # Qt clicked payload is a Boolean check state.
    @deal.pre(window_contracts.WINDOW_ARROW_BUTTON_PREDICATES['p_02'],
              message='Qt clicked payload is a Boolean check state')
    # Arrow button uses a physical arrow direction.
    @deal.pre(window_contracts.WINDOW_ARROW_BUTTON_PREDICATES['p_01'],
              message='arrow button uses a physical arrow direction')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Use the native movement command even when physical arrow keys are
    # disabled.
    def _button_arrow(self, key: int, _checked: bool = False) -> None:
        """Move the caret without extending when an arrow button is clicked."""
        self.editor.move_cursor(key)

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
        window_contracts.WINDOW_SHORTCUTS_PREDICATES["p_04"],
        message=(
            "every existing native editor has the requested shortcut state"
        ),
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
    # Selection-required controls reflect the current page only.
    @deal.ensure(
        window_contracts.WINDOW_REFRESH_PREDICATES["p_02"],
        message="selection-required controls reflect the current page only",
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
    def perform(self, action: str) -> bool:
        """Dispatch toolbar actions, including those with keyboard bindings."""
        try:
            return self._perform(action)
        finally:
            self.refresh_buttons()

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
    # Window clipboard exposes a read operation.
    @deal.ensure(wi.STATE[35],
                 message='window clipboard exposes a read operation')
    # Window clipboard exposes a write operation.
    @deal.ensure(wi.STATE[36],
                 message='window clipboard exposes a write operation')
    # Explicit Boolean command outcome.
    @deal.ensure(native.OUTCOME_POST['p_01'],
                 message='explicit Boolean command outcome')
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
        if action in ("create_tab", "delete_tab"):
            return (
                self._create_tab()
                if action == "create_tab"
                else self._delete_tab()
            )
        editor = self.editor
        if action in ("backspace", "delete_forward"):
            return editor.delete_character(action == "backspace")
        if action == "select_all":
            _ = editor.SendScintilla(S.SCI_SELECTALL)
            return True
        if action == "invert_selection":
            editor.set_ranges(complement(editor.ranges(), editor.length()))
            return True

        if action == "swap_clipboard":
            # A whole-document swap must not consult the selected ranges.
            return swap(
                self, editor, [(0, editor.length())], editor.contents()
            )
        return perform_selection_action(self, editor, action)


# Native GUI event loop mutates external application state.
@deal.has('io', 'global')
# Qt exit status is an integer.
@deal.ensure(native.MAIN_PREDICATES['p_04'],
             message='Qt exit status is an integer')
# Executable argument is a string.
@deal.pre(native.MAIN_PREDICATES['p_03'],
          message='executable argument is a string')
# Process has an executable argument.
@deal.pre(native.MAIN_PREDICATES['p_02'],
          message='process has an executable argument')
# Entry point starts without an existing Qt application.
@deal.pre(native.MAIN_PREDICATES['p_01'],
          message='entry point starts without an existing Qt application')
# Start Qt with only the executable name so file arguments cannot load
# documents.
def main() -> int:
    """Start a fresh memory-only tabbed window and run Qt’s event loop."""
    # Ignore positional filenames and application flags: this is not a file
    # editor.
    app = QtWidgets.QApplication([sys.argv[0]])
    window = Scratchpad()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
