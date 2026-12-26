"""Memory-only fifteen-button scratchpad using native Scintilla."""

import logging
import sys
from collections.abc import Callable, Sequence
from functools import partial
from typing import Protocol, cast

# Keep public Qt aliases for scripts/tests using the historical entry point.
import scratchpad_qt as qt_binding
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
from scratchpad_qt import (
    Event,
    Mod,
    ModifierFlags,
    Qt,
    QtCore,
    QtGui,
    QtWidgets,
    S,
    sip,
)

# The two here are compatibility exports rather than implementation imports.
Key = qt_binding.Key
Qsci = qt_binding.Qsci

__all__ = [
    "ACTIONS",
    "ARROWS",
    "NAVIGATION",
    "Clipboard",
    "Editor",
    "KeyEvent",
    "Scratchpad",
    "TypingPlan",
    "complement",
    "is_keypad_navigation",
    "main",
    "merge_ranges",
    "normalize",
    "route_key",
    "selection_bytes",
    "typing_carets",
    "union_ranges",
]

__all__.extend(qt_binding.__all__)
SELECTION_REQUIRED = frozenset(
    {"cut", "copy", "delete_selected", "swap_selected"}
)


class ClipboardAccess(Protocol):
    """Text clipboard boundary shared with the in-memory test double."""

    def read(self) -> bytes | None:
        """Return text bytes, or None for a non-text clipboard."""
        raise NotImplementedError

    def write(self, data: bytes) -> bool:
        """Return whether the requested clipboard write succeeded."""
        raise NotImplementedError


class Clipboard:
    """Plain UTF-8 text; reads refuse a clipboard containing only non-text
    data.
    """

    def __init__(self) -> None:
        qt = QtWidgets.QApplication.clipboard()
        if qt is None:
            raise RuntimeError("Qt application clipboard is unavailable")
        self.qt: QtGui.QClipboard = qt

    def read(self) -> bytes | None:
        """Read UTF-8 text or distinguish non-text clipboard data."""
        mime = self.qt.mimeData()
        if mime is None or not mime.formats():
            return b""  # an empty clipboard can participate in a swap
        if not mime.hasText():
            return None
        return mime.text().encode("utf-8")

    def write(self, data: bytes) -> bool:
        """Write plain text and verify the result before destructive edits."""
        self.qt.setText(data.decode("utf-8"))
        # QClipboard.setText has no success return. Read back before edits
        # that remove text. This is not a cross-process atomic transaction.
        return self.read() == data


class Editor(S):
    """A raw Scintilla widget; no high-level editor or file commands."""

    def __init__(self, dispatch: Callable[[str], bool]) -> None:
        super().__init__()
        self.dispatch: Callable[[str], bool] = dispatch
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
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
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

    def apply_palette(self) -> None:
        """Map desktop palette and fixed font to native Scintilla styles."""
        palette = self.palette()
        role = QtGui.QPalette.ColorRole
        font = QtGui.QFontDatabase.systemFont(
            QtGui.QFontDatabase.SystemFont.FixedFont
        )

        def color(which: QtGui.QPalette.ColorRole) -> int:
            # Scintilla accepts COLORREF byte order (red in the low byte).
            rgb = palette.color(which)
            return rgb.red() | rgb.green() << 8 | rgb.blue() << 16

        send = self.SendScintilla
        _ = send(
            S.SCI_STYLESETFONT, S.STYLE_DEFAULT, font.family().encode("utf-8")
        )
        _ = send(
            S.SCI_STYLESETSIZE, S.STYLE_DEFAULT, max(10, font.pointSize())
        )
        _ = send(S.SCI_STYLESETFORE, S.STYLE_DEFAULT, color(role.Text))
        _ = send(S.SCI_STYLESETBACK, S.STYLE_DEFAULT, color(role.Base))
        _ = send(S.SCI_STYLECLEARALL)
        _ = send(S.SCI_SETSELFORE, 1, color(role.HighlightedText))
        _ = send(S.SCI_SETSELBACK, 1, color(role.Highlight))
        _ = send(S.SCI_SETADDITIONALSELFORE, color(role.HighlightedText))
        _ = send(S.SCI_SETADDITIONALSELBACK, color(role.Highlight))
        _ = send(S.SCI_SETCARETFORE, color(role.Text))
        _ = send(S.SCI_SETADDITIONALCARETFORE, color(role.Text))

    def length(self) -> int:
        """Return the native document byte length."""
        return self.SendScintilla(S.SCI_GETLENGTH)

    def contents(self) -> bytes:
        """Read the complete native byte document, including embedded NULs."""
        # Use a writable buffer and byte lengths rather than QString indices.
        size = self.length()
        data = bytearray(size + 1)
        _ = self.SendScintilla(S.SCI_GETTEXT, size + 1, sip.voidptr(data))
        return bytes(data[:size])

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

    def ranges(self) -> list[Range]:
        """Return the canonical nonempty selection union."""
        return merge_ranges(self.raw_ranges())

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

    def move_cursor(self, key: int, extend: bool = False) -> None:
        """Delegate movement, wrapping and Unicode to Scintilla."""
        _ = self.SendScintilla(NAVIGATION[key][extend])

    @override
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

    def _route_key_event(self, event: QtGui.QKeyEvent) -> None:
        """Dispatch allowed input, including physical keypad identity."""
        # Record physical keypad identity before normalizing modifier flags.
        # Linux Qt's native keysym and XKB scancode distinguish keypad aliases
        # from identical digits on the ordinary keyboard.
        key, raw_mods = event.key(), event.modifiers()
        platform = QtGui.QGuiApplication.platformName().lower()
        xkb = platform == "xcb" or platform.startswith("wayland")
        keypad_navigation = is_keypad_navigation(
            key,
            raw_mods,
            event.nativeVirtualKey(),
            event.nativeScanCode(),
            xkb,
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
    """One editor, ten editing commands, four arrows and a shortcut toggle."""

    def __init__(self, clipboard: ClipboardAccess | None = None) -> None:
        super().__init__()
        self.setWindowTitle("Scratchpad")
        self.setAcceptDrops(False)
        self.clipboard: ClipboardAccess = (
            clipboard if clipboard is not None else Clipboard()
        )
        self.editor: Editor = Editor(self.perform)
        self.buttons: dict[str, QtWidgets.QPushButton] = {}
        self.arrow_buttons: dict[str, QtWidgets.QPushButton] = {}
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        # Two rows keep the expanded toolbar usable on a narrower window.
        toolbar = QtWidgets.QHBoxLayout()
        second_row = QtWidgets.QHBoxLayout()
        for index, (name, label, _, _, shortcut) in enumerate(ACTIONS):
            button = QtWidgets.QPushButton(label)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setToolTip(shortcut)
            if name in ("backspace", "delete_forward"):
                button.setAutoRepeat(True)
            _ = button.clicked.connect(partial(self._button_action, name))
            self.buttons[name] = button
            (toolbar if index < 6 else second_row).addWidget(button)
        self.shortcut_toggle: QtWidgets.QPushButton = QtWidgets.QPushButton(
            "Shortcuts: On"
        )
        self.shortcut_toggle.setCheckable(True)
        self.shortcut_toggle.setChecked(True)
        self.shortcut_toggle.setFocusPolicy(Qt.FocusPolicy.NoFocus)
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
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setAutoRepeat(True)
            button.setMaximumWidth(48)
            _ = button.clicked.connect(partial(self._button_arrow, key))
            self.arrow_buttons[direction.lower()] = button
            second_row.addWidget(button)
        toolbar.addStretch()
        second_row.addStretch()
        layout.addLayout(toolbar)
        layout.addLayout(second_row)
        layout.addWidget(self.editor)
        _ = self.editor.SCN_UPDATEUI.connect(self.refresh_buttons)
        self.refresh_buttons()
        self.resize(920, 400)
        self.editor.setFocus()

    def _button_action(self, action: str, _checked: bool = False) -> None:
        """Dispatch the button command independently of its check state."""
        _ = self.perform(action)

    def _button_arrow(self, key: int, _checked: bool = False) -> None:
        """Move the caret without extending when an arrow button is clicked."""
        self.editor.move_cursor(key)

    def set_shortcuts_enabled(self, enabled: bool) -> None:
        """Toggle keyboard commands; leave mouse-operated commands active."""
        self.editor.shortcuts_enabled = enabled
        self.shortcut_toggle.setText(
            "Shortcuts: On" if enabled else "Shortcuts: Off"
        )

    def refresh_buttons(self, *_: object) -> None:
        """Enable selection-dependent buttons only when a selection exists."""
        selected = not self.editor.SendScintilla(S.SCI_GETSELECTIONEMPTY)
        for name in SELECTION_REQUIRED:
            self.buttons[name].setEnabled(selected)

    def perform(self, action: str) -> bool:
        """Dispatch toolbar actions, including those with keyboard bindings."""
        try:
            return self._perform(action)
        finally:
            self.refresh_buttons()

    def _perform(self, action: str) -> bool:
        """Route commands; keep selection requirements in one place."""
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
            return self._swap([(0, editor.length())], editor.contents())
        return self._perform_selection_action(action)

    def _perform_selection_action(self, action: str) -> bool:
        """Apply a selection command or paste at the caret."""
        editor = self.editor
        ranges = editor.ranges()
        if action in SELECTION_REQUIRED and not ranges:
            return False
        if action == "delete_selected":
            editor.replace_ranges(ranges, b"")
            return True
        if action in ("cut", "copy"):
            return self._copy_selection(ranges, cut=action == "cut")
        if action == "paste":
            return self._paste(ranges)
        if action == "swap_selected":
            return self._swap(
                ranges, selection_bytes(editor.contents(), ranges)
            )
        raise ValueError("Unknown scratchpad action: " + action)

    def _copy_selection(self, ranges: list[Range], cut: bool) -> bool:
        """Verify the clipboard write before any destructive cut."""
        outgoing = normalize(selection_bytes(self.editor.contents(), ranges))
        if not self.clipboard.write(outgoing):
            return False
        if cut:
            self.editor.replace_ranges(ranges, b"")
        return True

    def _paste(self, ranges: Sequence[Range]) -> bool:
        """A non-text or normalization-empty clipboard must not erase text."""
        incoming = self.clipboard.read()
        if incoming is None or not (incoming := normalize(incoming)):
            return False
        self.editor.replace_ranges(ranges, incoming)
        return True

    def _swap(self, ranges: Sequence[Range], outgoing: bytes) -> bool:
        """Read old clipboard first; replace only after verified write."""
        incoming = self.clipboard.read()
        if incoming is None:
            return False
        if not self.clipboard.write(normalize(outgoing)):
            return False
        self.editor.replace_ranges(ranges, normalize(incoming))
        return True


def main() -> int:
    """Start a new memory-only document and run Qt’s event loop."""
    # Ignore positional filenames and application flags: this is not a file
    # editor.
    app = QtWidgets.QApplication([sys.argv[0]])
    window = Scratchpad()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
