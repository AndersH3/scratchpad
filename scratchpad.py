# Application entry point, native editor and tabbed scratchpad controls.

"""Memory-only tabbed scratchpad using native Scintilla."""

import logging
import sys
from collections.abc import Callable, Sequence
from functools import partial
from typing import cast

# Keep public Qt aliases for scripts/tests using the historical entry point.
import scratchpad_contracts as deal
import scratchpad_editor_contracts as editor_contracts
import scratchpad_native_contracts as native
import scratchpad_window_contracts as window_contracts
from scratchpad_compat import override
from scratchpad_core import (
    Range,
    TypingPlan,
    complement,
    merge_ranges,
    normalize,
    selection_bytes,
    typing_carets,
    union_ranges,
)
from scratchpad_keys import (
    ACTIONS,
    ARROWS,
    NAVIGATION,
    KeyEvent,
    is_keypad_navigation,
    route_key,
)
from scratchpad_native_contracts import ClipboardAccess
from scratchpad_qt import (
    NO_FOCUS,
    STRONG_FOCUS,
    Event,
    Key,
    Mod,
    ModifierFlags,
    Qsci,
    Qt,
    QtCore,
    QtGui,
    QtWidgets,
    S,
    sip,
)

__all__ = [
    "ACTIONS", "ARROWS", "NAVIGATION", "Clipboard",
    "Editor", "Event", "Key", "KeyEvent",
    "Mod", "Qsci", "Qt", "QtCore",
    "QtGui", "QtWidgets", "S", "Scratchpad",
    "TypingPlan", "complement", "is_keypad_navigation", "main",
    "merge_ranges", "normalize", "route_key", "selection_bytes",
    "sip", "typing_carets", "union_ranges",
]
SELECTION_REQUIRED = frozenset(
    {"cut", "copy", "delete_selected", "swap_selected"}
)
# Win32 VK_NUMPAD2/4/6/8 identify physical arrow-position digit keys
# even when the Windows Qt backend omits KeypadModifier.
WINDOWS_KEYPAD_ARROW_VIRTUAL_KEYS = frozenset((0x62, 0x64, 0x66, 0x68))


# Attach the documented native boundary pre/postconditions.
@native.palette_color
# Convert Qt RGB channels to the byte order used by Scintilla COLORREF.
def palette_color(
    palette: QtGui.QPalette, which: QtGui.QPalette.ColorRole
) -> int:
    """Encode a palette role with red in the low byte."""
    rgb = palette.color(which)
    return rgb.red() | rgb.green() << 8 | rgb.blue() << 16


class Clipboard:
    """Plain UTF-8 text; reads refuse a clipboard containing only non-text
    data.
    """

    # Attach the documented native boundary pre/postconditions.
    @native.clipboard_init
    # Acquire the application's existing clipboard after Qt initialization.
    def __init__(self) -> None:
        qt = QtWidgets.QApplication.clipboard()
        if qt is None:
            raise RuntimeError("Qt application clipboard is unavailable")
        self.qt: QtGui.QClipboard = qt

    # Attach the documented native boundary pre/postconditions.
    @native.clipboard_read
    # Inspect MIME formats before asking Qt to encode its current text.
    def read(self) -> bytes | None:
        """Read UTF-8 text or distinguish non-text clipboard data."""
        mime = self.qt.mimeData()
        if mime is None or not mime.formats():
            return b""  # an empty clipboard can participate in a swap
        if not mime.hasText():
            return None
        return mime.text().encode("utf-8")

    # Attach the documented native boundary pre/postconditions.
    @native.clipboard_write
    # Use a read-back check because Qt's setter has no success result.
    def write(self, data: bytes) -> bool:
        """Write plain text and verify the result before destructive edits."""
        self.qt.setText(data.decode("utf-8"))
        # QClipboard.setText has no success return. Read back before edits
        # that remove text. This is not a cross-process atomic transaction.
        received = self.read()
        if received == data:
            return True
        # Windows transports multiline text using CRLF. Accept only that
        # newline representation difference, never trimmed or missing text.
        return (
            QtGui.QGuiApplication.platformName().lower() == "windows"
            and received is not None
            and received.replace(b"\r\n", b"\n")
            == data.replace(b"\r\n", b"\n")
        )


class Editor(S):
    """A raw Scintilla widget; no high-level editor or file commands."""

    # Attach the documented native boundary pre/postconditions.
    @native.editor_init
    # Configure a native memory-only editor and intercept forbidden GUI
    # commands.
    def __init__(
        self,
        dispatch: Callable[[str], bool],
        is_active: Callable[[], bool] | None = None,
    ) -> None:
        super().__init__()
        self.dispatch: Callable[[str], bool] = dispatch
        # Standalone editors retain their original behavior. Tabbed editors
        # receive a predicate querying Qt's current page, not a second
        # independently maintained selection index.
        self._is_active: Callable[[], bool] | None = is_active
        self.shortcuts_enabled: bool = True
        self.setAcceptDrops(False)
        viewport = self.viewport()
        if viewport is None:
            raise RuntimeError("Scintilla viewport is unavailable")
        viewport.setAcceptDrops(False)
        # Both editor and viewport receive Qt events. Filter before native
        # QScintilla processing; unrelated events pass through unchanged.
        self.installEventFilter(self)
        viewport.installEventFilter(self)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.PreventContextMenu)
        self.setFocusPolicy(STRONG_FOCUS)
        # Scintilla has its own document and key bindings; configure the
        # byte encoding and clear commands before accepting user input.
        send = self.SendScintilla
        _ = send(S.SCI_SETCODEPAGE, S.SC_CP_UTF8)
        _ = send(S.SCI_SETEOLMODE, S.SC_EOL_LF)
        _ = send(S.SCI_SETMULTIPLESELECTION, 1)
        _ = send(S.SCI_SETADDITIONALSELECTIONTYPING, 1)
        _ = send(S.SCI_SETVIRTUALSPACEOPTIONS, 0)
        _ = send(S.SCI_SETWRAPMODE, S.SC_WRAP_WORD)
        _ = send(S.SCI_SETMARGINS, 0)
        _ = send(S.SCI_USEPOPUP, 0)
        _ = send(S.SCI_CLEARALLCMDKEYS)
        # A scratchpad has no undo history, including native undo storage.
        _ = send(S.SCI_SETUNDOCOLLECTION, 0)
        _ = send(S.SCI_EMPTYUNDOBUFFER)
        self.apply_palette()

    # Attach the documented native boundary pre/postconditions.
    @native.editor_palette
    # Keep native editor colors and fixed-width font aligned with desktop
    # settings.
    def apply_palette(self) -> None:
        """Map desktop palette and fixed font to native Scintilla styles."""
        palette = self.palette()
        role = QtGui.QPalette.ColorRole
        font = QtGui.QFontDatabase.systemFont(
            QtGui.QFontDatabase.SystemFont.FixedFont
        )

        send = self.SendScintilla
        _ = send(
            S.SCI_STYLESETFONT, S.STYLE_DEFAULT, font.family().encode("utf-8")
        )
        _ = send(
            S.SCI_STYLESETSIZE, S.STYLE_DEFAULT, max(10, font.pointSize())
        )
        _ = send(
            S.SCI_STYLESETFORE,
            S.STYLE_DEFAULT,
            palette_color(palette, role.Text),
        )
        _ = send(
            S.SCI_STYLESETBACK,
            S.STYLE_DEFAULT,
            palette_color(palette, role.Base),
        )
        _ = send(S.SCI_STYLECLEARALL)
        _ = send(
            S.SCI_SETSELFORE, 1, palette_color(palette, role.HighlightedText)
        )
        _ = send(S.SCI_SETSELBACK, 1, palette_color(palette, role.Highlight))
        _ = send(
            S.SCI_SETADDITIONALSELFORE,
            palette_color(palette, role.HighlightedText),
        )
        _ = send(
            S.SCI_SETADDITIONALSELBACK, palette_color(palette, role.Highlight)
        )
        _ = send(S.SCI_SETCARETFORE, palette_color(palette, role.Text))
        _ = send(
            S.SCI_SETADDITIONALCARETFORE, palette_color(palette, role.Text)
        )

    # Attach the documented native boundary pre/postconditions.
    @editor_contracts.editor_length
    # Use the editor engine's byte count rather than a decoded character count.
    def length(self) -> int:
        """Return the native document byte length."""
        return self.SendScintilla(S.SCI_GETLENGTH)

    # Attach the documented native boundary pre/postconditions.
    @editor_contracts.editor_contents
    # Copy through a native buffer so embedded NULs are not treated as
    # terminators.
    def contents(self) -> bytes:
        """Read the complete native byte document, including embedded NULs."""
        # Use a writable buffer and byte lengths rather than QString indices.
        size = self.length()
        data = bytearray(size + 1)
        _ = self.SendScintilla(S.SCI_GETTEXT, size + 1, sip.voidptr(data))
        return bytes(data[:size])

    # Attach the documented native boundary pre/postconditions.
    @editor_contracts.editor_raw_ranges
    # Read the engine's original selection direction and offsets before
    # canonicalizing.
    def raw_ranges(self) -> list[Range]:
        """Snapshot native selections and carets before merging."""
        send = self.SendScintilla
        return [
            (
                send(S.SCI_GETSELECTIONNSTART, i),
                send(S.SCI_GETSELECTIONNEND, i),
            )
            for i in range(send(S.SCI_GETSELECTIONS))
        ]

    # Attach the documented native boundary pre/postconditions.
    @editor_contracts.editor_ranges
    # Derive the canonical selected byte union for clipboard and range
    # operations.
    def ranges(self) -> list[Range]:
        """Return the canonical nonempty selection union."""
        return merge_ranges(self.raw_ranges())

    # Attach the documented native boundary pre/postconditions.
    @editor_contracts.editor_set_ranges
    # Translate application half-open range pairs back into native selections.
    def set_ranges(self, ranges: Sequence[Range]) -> None:
        """Replace the widget selection set with the supplied byte ranges."""
        send = self.SendScintilla
        # On Scintilla 5.x, SETSELECTIONMODE toggles move-extends even
        # when the existing mode is already stream. Turn that latch off.
        if send(S.SCI_GETSELECTIONMODE) != S.SC_SEL_STREAM:
            _ = send(S.SCI_SETSELECTIONMODE, S.SC_SEL_STREAM)
        if send(S.SCI_GETMOVEEXTENDSSELECTION):
            _ = send(S.SCI_SETSELECTIONMODE, S.SC_SEL_STREAM)
        if not ranges:
            _ = send(S.SCI_SETEMPTYSELECTION, 0)
            return
        start, end = ranges[0]
        _ = send(S.SCI_SETSELECTION, end, start)
        for start, end in ranges[1:]:
            _ = send(S.SCI_ADDSELECTION, end, start)

    # Attach the documented native boundary pre/postconditions.
    @editor_contracts.editor_replace
    # Remove disjoint ranges from right to left and insert once at the earliest
    # range.
    def replace_ranges(self, ranges: Sequence[Range], data: bytes) -> None:
        """Remove the selected ranges and insert once at the first start."""
        send = self.SendScintilla
        pos = ranges[0][0] if ranges else send(S.SCI_GETCURRENTPOS)
        for start, end in reversed(ranges):
            _ = send(S.SCI_DELETERANGE, start, end - start)
        if data:
            # Explicit byte length also preserves embedded NUL characters.
            _ = send(S.SCI_SETTARGETRANGE, pos, pos)
            _ = send(S.SCI_REPLACETARGET, len(data), data)
        self.set_ranges([(pos + len(data), pos + len(data))])
        _ = send(S.SCI_CHOOSECARETX)
        _ = send(S.SCI_SCROLLCARET)

    # Attach the documented native boundary pre/postconditions.
    @editor_contracts.editor_delete
    # Use native Unicode position movement without deleting unrelated
    # selections.
    def delete_character(self, backwards: bool) -> bool:
        """Delete one Unicode character next to the main caret, preserving
        selections.
        """
        send = self.SendScintilla
        pos = send(S.SCI_GETCURRENTPOS)
        length = self.length()
        if backwards:
            start, end = send(S.SCI_POSITIONBEFORE, pos), pos
        else:
            start, end = pos, send(S.SCI_POSITIONAFTER, pos)
        if 0 <= start < end <= length:
            # SCI_DELETERANGE removes only these bytes and lets Scintilla
            # adjust all existing selection anchors, carets and the main index.
            _ = send(S.SCI_DELETERANGE, start, end - start)
            _ = send(S.SCI_CHOOSECARETX)
            _ = send(S.SCI_SCROLLCARET)
            return True
        return False

    # Attach the documented native boundary pre/postconditions.
    @editor_contracts.editor_type
    # Plan every resulting caret and verify native byte counts before restoring
    # them.
    def type_text(self, text: str) -> None:
        """Insert UTF-8 directly at each selection or caret, including non-BMP
        text.
        """
        data = text.encode("utf-8")
        send = self.SendScintilla
        # The shared union also keeps standalone carets for ordinary typing.
        # Plan the final positions before editing: right-to-left replacement
        # preserves the original byte coordinates until each edit is applied.
        ranges = union_ranges(self.raw_ranges(), True)
        plan = typing_carets(ranges, len(data), self.length())
        for start, end in reversed(ranges):
            _ = send(S.SCI_SETTARGETRANGE, start, end)
            inserted = send(S.SCI_REPLACETARGET, len(data), data)
            if inserted != len(data):
                # Do not continue a partially failed native edit or restore
                # carets based on a document that may not exist.
                logging.getLogger(__name__).warning(
                    "Scintilla inserted %s bytes; expected %s",
                    inserted,
                    len(data),
                )
                return
        actual_length = self.length()
        if actual_length != plan.final_length:
            # Native selections remain in place. Undo is intentionally off,
            # so this check cannot roll back a partially completed edit.
            logging.getLogger(__name__).warning(
                "Scratchpad typing length %s differs from planned %s",
                actual_length,
                plan.final_length,
            )
            return
        self.set_ranges(plan.carets)
        _ = send(S.SCI_CHOOSECARETX)
        _ = send(S.SCI_SCROLLCARET)

    # Attach the documented native boundary pre/postconditions.
    @editor_contracts.editor_move
    # Map the requested arrow or navigation key to the existing native
    # operation.
    def move_cursor(self, key: int, extend: bool = False) -> None:
        """Delegate movement, wrapping and Unicode to Scintilla."""
        _ = self.SendScintilla(NAVIGATION[key][extend])

    @override
    # Attach the documented native boundary pre/postconditions.
    @editor_contracts.editor_filter
    # Prevent restricted events from falling through to built-in Scintilla
    # behavior.
    def eventFilter(
        self, a0: QtCore.QObject | None, a1: QtCore.QEvent | None
    ) -> bool:
        """Intercept only restricted events before native widget processing."""
        if a1 is None:
            return False
        kind = a1.type()
        if kind == Event.ShortcutOverride:
            a1.accept()
        elif kind == Event.KeyPress and isinstance(a1, QtGui.QKeyEvent):
            # Intercept Tab before QWidget uses it for focus traversal.
            self._route_key_event(a1)
        elif kind == Event.ContextMenu or (
            kind
            in (
                Event.MouseButtonPress,
                Event.MouseButtonRelease,
                Event.MouseButtonDblClick,
            )
            and isinstance(a1, QtGui.QMouseEvent)
            and a1.button() == Qt.MouseButton.MiddleButton
        ):
            # Never expose hidden editing actions or X11 PRIMARY paste.
            a1.accept()
        elif kind in (Event.DragEnter, Event.DragMove, Event.Drop):
            a1.ignore()
        else:
            return super().eventFilter(a0, a1)
        return True

    # Attach the documented native boundary pre/postconditions.
    @editor_contracts.editor_key
    # Classify physical and logical keys before the editor executes one allowed
    # route.
    def _route_key_event(self, event: QtGui.QKeyEvent) -> None:
        """Dispatch allowed input, including physical keypad identity."""
        # A queued key delivered to a previous tab must not type there
        # or invoke a shortcut on whichever tab is now current.
        if self._is_active is not None and not self._is_active():
            event.accept()
            return
        # Record physical keypad identity before normalizing modifier flags.
        # XKB native codes are meaningful only on Linux XCB/Wayland;
        # Windows exposes distinct virtual-key values for keypad digits.
        key, raw_mods = event.key(), event.modifiers()
        platform = QtGui.QGuiApplication.platformName().lower()
        xkb = platform == "xcb" or platform.startswith("wayland")
        keypad_navigation = is_keypad_navigation(
            key,
            raw_mods,
            event.nativeVirtualKey(),
            event.nativeScanCode(),
            xkb,
        ) or (
            platform == "windows"
            and event.nativeVirtualKey() in WINDOWS_KEYPAD_ARROW_VIRTUAL_KEYS
        )
        mods = cast(ModifierFlags, raw_mods & ~Mod.KeypadModifier)
        decision = route_key(
            KeyEvent(
                key=key,
                modifiers=mods,
                enabled=self.shortcuts_enabled,
                repeat=event.isAutoRepeat(),
                value=event.text(),
                keypad_navigation=keypad_navigation,
            )
        )
        if decision[0] == "action":
            _ = self.dispatch(decision[1])
        elif decision[0] == "native":
            _ = self.SendScintilla(decision[1])
        elif decision[0] == "text":
            # Older QScintilla may crash on a Qt key event containing a
            # surrogate pair. Use the native byte-oriented replacement API.
            self.type_text(decision[1])
        event.accept()


class Scratchpad(QtWidgets.QWidget):
    """Independent native editors in tabs, with one shared toolbar."""

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_init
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
    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_editor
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

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_configure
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

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_toolbar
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

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_create
    # Attach a separate native document and activate it while preserving other
    # pages.
    def _create_tab(self) -> bool:
        """Append an empty native editor and immediately activate it."""

        # Verify the callback result without querying a different document.
        def active_result(result: object) -> bool:
            """Require the Boolean to describe the captured native page."""
            return result == (self.tabs.currentWidget() is editor)

        # Validate result type separately from its truth value.
        def active_boolean(result: object) -> bool:
            """Require a Boolean, not an integer or other truthy value."""
            return isinstance(result, bool)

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
        @deal.pre(native.APP_PRE["p_01"], message="Qt application exists")
        # Require the result to describe the captured native page exactly.
        @deal.ensure(active_result, message="captured page identity")
        # Do not substitute a truthy non-Boolean status for page identity.
        @deal.ensure(active_boolean, message="Boolean page identity")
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

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_delete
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

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_activate
    # Reconcile active-page controls and focus after Qt changes its current
    # index.
    def _activate_tab(self, index: int) -> None:
        """Refresh active selection controls and direct typing to that page."""
        if index >= 0:
            self.refresh_buttons()
            self.editor.setFocus()

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_action_button
    # Ignore Qt's checked argument so a mouse press invokes the named action
    # only.
    def _button_action(self, action: str, _checked: bool = False) -> None:
        """Dispatch the button command independently of its check state."""
        _ = self.perform(action)

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_arrow_button
    # Use the native movement command even when physical arrow keys are
    # disabled.
    def _button_arrow(self, key: int, _checked: bool = False) -> None:
        """Move the caret without extending when an arrow button is clicked."""
        self.editor.move_cursor(key)

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_shortcuts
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

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_refresh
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

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_perform
    # Refresh toolbar state even if a command fails or raises while
    # dispatching.
    def perform(self, action: str) -> bool:
        """Dispatch toolbar actions, including those with keyboard bindings."""
        try:
            return self._perform(action)
        finally:
            self.refresh_buttons()

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_route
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
            return self._swap(
                editor, [(0, editor.length())], editor.contents()
            )
        return self._perform_selection_action(editor, action)

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_selection
    # Route range-based commands through the originating editor snapshot.
    def _perform_selection_action(self, editor: Editor, action: str) -> bool:
        """Apply a selection command or paste in the originating editor."""
        ranges = editor.ranges()
        if action in SELECTION_REQUIRED and not ranges:
            return False
        if action == "delete_selected":
            editor.replace_ranges(ranges, b"")
            return True
        if action in ("cut", "copy"):
            return self._copy_selection(editor, ranges, cut=action == "cut")
        if action == "paste":
            return self._paste(editor, ranges)
        if action == "swap_selected":
            return self._swap(
                editor, ranges, selection_bytes(editor.contents(), ranges)
            )
        raise ValueError("Unknown scratchpad action: " + action)

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_copy
    # Verify the clipboard write before removing text and check the original
    # tab.
    def _copy_selection(
        self, editor: Editor, ranges: list[Range], cut: bool
    ) -> bool:
        """Verify clipboard write and active page before destructive cut."""
        outgoing = normalize(selection_bytes(editor.contents(), ranges))
        if not self.clipboard.write(outgoing):
            return False
        if cut:
            # A clipboard backend may process events while it owns the
            # clipboard. Never redirect an edit to a newly selected tab.
            if self.tabs.currentWidget() is not editor:
                return False
            editor.replace_ranges(ranges, b"")
        return True

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_paste
    # Reject nontext or normalized-empty clipboard data before replacing
    # ranges.
    def _paste(self, editor: Editor, ranges: Sequence[Range]) -> bool:
        """A non-text or normalization-empty clipboard must not erase text."""
        incoming = self.clipboard.read()
        if incoming is None or not (incoming := normalize(incoming)):
            return False
        if self.tabs.currentWidget() is not editor:
            return False
        editor.replace_ranges(ranges, incoming)
        return True

    # Attach the documented native boundary pre/postconditions.
    @window_contracts.window_swap
    # Preserve transaction ordering and verify the page before committing the
    # replacement.
    def _swap(
        self, editor: Editor, ranges: Sequence[Range], outgoing: bytes
    ) -> bool:
        """Read old clipboard first; replace only after verified write."""
        incoming = self.clipboard.read()
        if incoming is None or self.tabs.currentWidget() is not editor:
            return False
        if not self.clipboard.write(normalize(outgoing)):
            return False
        if self.tabs.currentWidget() is not editor:
            return False
        editor.replace_ranges(ranges, normalize(incoming))
        return True


# Attach the documented native boundary pre/postconditions.
@native.main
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
