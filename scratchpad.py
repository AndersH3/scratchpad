#!/usr/bin/env python3
"""A fifteen-button, memory-only scratchpad using the native Scintilla widget."""

import sys

from scratchpad_core import (complement, merge_ranges, normalize, selection_bytes,
                             typing_carets, union_ranges)
# Keep public Qt aliases for scripts/tests using the historical entry point.
from scratchpad_keys import (ACTIONS, ARROWS, NAVIGATION, Event, Key, Mod, Qt,
                             QtCore, QtGui, QtWidgets, Qsci, S, is_keypad_navigation,
                             route_key, sip)


SELECTION_REQUIRED = frozenset({"cut", "copy", "delete_selected", "swap_selected"})


class Clipboard:
    """Plain UTF-8 text; reads refuse a clipboard containing only non-text data."""

    def __init__(self):
        self.qt = QtWidgets.QApplication.clipboard()

    def read(self):
        mime = self.qt.mimeData()
        if mime is None or not mime.formats():
            return b""  # an empty clipboard can participate in a swap
        if not mime.hasText():
            return None
        return mime.text().encode("utf-8")

    def write(self, data):
        self.qt.setText(data.decode("utf-8"))
        # QClipboard.setText has no success return. Read back before edits
        # that remove text. This is not a cross-process atomic transaction.
        return self.read() == data


class Editor(S):
    """A raw Scintilla widget; no high-level editor or file commands."""

    def __init__(self, dispatch):
        super().__init__()
        self.dispatch = dispatch
        self.shortcuts_enabled = True
        self.setAcceptDrops(False)
        self.viewport().setAcceptDrops(False)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.PreventContextMenu)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        # Scintilla has its own document and key bindings; configure the
        # byte encoding and clear commands before accepting user input.
        send = self.SendScintilla
        send(S.SCI_SETCODEPAGE, S.SC_CP_UTF8)
        send(S.SCI_SETEOLMODE, S.SC_EOL_LF)
        send(S.SCI_SETMULTIPLESELECTION, 1)
        send(S.SCI_SETADDITIONALSELECTIONTYPING, 1)
        send(S.SCI_SETVIRTUALSPACEOPTIONS, 0)
        send(S.SCI_SETWRAPMODE, S.SC_WRAP_WORD)
        send(S.SCI_SETMARGINS, 0)
        send(S.SCI_USEPOPUP, 0)
        send(S.SCI_CLEARALLCMDKEYS)
        # A scratchpad has no undo history, including native undo storage.
        send(S.SCI_SETUNDOCOLLECTION, 0)
        send(S.SCI_EMPTYUNDOBUFFER)
        self.apply_palette()

    def apply_palette(self):
        """Map desktop palette and fixed font to native Scintilla styles."""
        palette = self.palette()
        role = QtGui.QPalette.ColorRole
        font = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont)

        def color(which):
            # Scintilla accepts COLORREF byte order (red in the low byte).
            rgb = palette.color(which)
            return rgb.red() | rgb.green() << 8 | rgb.blue() << 16

        send = self.SendScintilla
        send(S.SCI_STYLESETFONT, S.STYLE_DEFAULT, font.family().encode("utf-8"))
        send(S.SCI_STYLESETSIZE, S.STYLE_DEFAULT, max(10, font.pointSize()))
        send(S.SCI_STYLESETFORE, S.STYLE_DEFAULT, color(role.Text))
        send(S.SCI_STYLESETBACK, S.STYLE_DEFAULT, color(role.Base))
        send(S.SCI_STYLECLEARALL)
        send(S.SCI_SETSELFORE, 1, color(role.HighlightedText))
        send(S.SCI_SETSELBACK, 1, color(role.Highlight))
        send(S.SCI_SETADDITIONALSELFORE, color(role.HighlightedText))
        send(S.SCI_SETADDITIONALSELBACK, color(role.Highlight))
        send(S.SCI_SETCARETFORE, color(role.Text))
        send(S.SCI_SETADDITIONALCARETFORE, color(role.Text))

    def length(self):
        return self.SendScintilla(S.SCI_GETLENGTH)

    def contents(self):
        # Use a writable buffer and byte lengths rather than QString indices.
        size = self.length()
        data = bytearray(size + 1)
        self.SendScintilla(S.SCI_GETTEXT, size + 1, sip.voidptr(data))
        return bytes(data[:size])

    def raw_ranges(self):
        send = self.SendScintilla
        return [(send(S.SCI_GETSELECTIONNSTART, i), send(S.SCI_GETSELECTIONNEND, i))
                for i in range(send(S.SCI_GETSELECTIONS))]

    def ranges(self):
        return merge_ranges(self.raw_ranges())

    def set_ranges(self, ranges):
        send = self.SendScintilla
        # On Scintilla 5.x, SETSELECTIONMODE toggles move-extends even
        # when the existing mode is already stream. Turn that latch off.
        if send(S.SCI_GETSELECTIONMODE) != S.SC_SEL_STREAM:
            send(S.SCI_SETSELECTIONMODE, S.SC_SEL_STREAM)
        if send(S.SCI_GETMOVEEXTENDSSELECTION):
            send(S.SCI_SETSELECTIONMODE, S.SC_SEL_STREAM)
        if not ranges:
            send(S.SCI_SETEMPTYSELECTION, 0)
            return
        start, end = ranges[0]
        send(S.SCI_SETSELECTION, end, start)
        for start, end in ranges[1:]:
            send(S.SCI_ADDSELECTION, end, start)

    def replace_ranges(self, ranges, data):
        """Remove the selected ranges and insert once at the first start."""
        send = self.SendScintilla
        pos = ranges[0][0] if ranges else send(S.SCI_GETCURRENTPOS)
        for start, end in reversed(ranges):
            send(S.SCI_DELETERANGE, start, end - start)
        if data:
            # Explicit byte length also preserves embedded NUL characters.
            send(S.SCI_SETTARGETRANGE, pos, pos)
            send(S.SCI_REPLACETARGET, len(data), data)
        self.set_ranges([(pos + len(data), pos + len(data))])
        send(S.SCI_CHOOSECARETX)
        send(S.SCI_SCROLLCARET)

    def delete_character(self, backwards):
        """Delete one Unicode character next to the main caret, preserving selections."""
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
            send(S.SCI_DELETERANGE, start, end - start)
            send(S.SCI_CHOOSECARETX)
            send(S.SCI_SCROLLCARET)
            return True
        return False

    def type_text(self, text):
        """Insert UTF-8 directly at each selection or caret, including non-BMP text."""
        data = text.encode("utf-8")
        send = self.SendScintilla
        # The shared union also keeps standalone carets for ordinary typing.
        # Plan the final positions before editing: right-to-left replacement
        # preserves the original byte coordinates until each edit is applied.
        ranges = union_ranges(self.raw_ranges(), True)
        carets = typing_carets(ranges, len(data), self.length())
        for start, end in reversed(ranges):
            send(S.SCI_SETTARGETRANGE, start, end)
            send(S.SCI_REPLACETARGET, len(data), data)
        self.set_ranges(carets)
        send(S.SCI_CHOOSECARETX)
        send(S.SCI_SCROLLCARET)

    def move_cursor(self, key, extend=False):
        """Delegate movement, wrapped-line geometry and Unicode to Scintilla."""
        self.SendScintilla(NAVIGATION[key][extend])

    def event(self, event):
        if event.type() == Event.ShortcutOverride:
            event.accept()
            return True
        if event.type() == Event.KeyPress:
            # Bypass QWidget's Tab-focus dispatch; Tab is normal text input.
            self.keyPressEvent(event)
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        # Record physical keypad identity before normalizing modifier flags.
        # Linux Qt's native keysym and XKB scancode distinguish keypad aliases
        # from identical digits on the ordinary keyboard.
        key, raw_mods = event.key(), event.modifiers()
        platform = QtGui.QGuiApplication.platformName().lower()
        xkb = platform == "xcb" or platform.startswith("wayland")
        keypad_navigation = is_keypad_navigation(
            key, raw_mods, event.nativeVirtualKey(), event.nativeScanCode(), xkb
        )
        mods = raw_mods & ~Mod.KeypadModifier
        route, payload = route_key(key, mods, self.shortcuts_enabled,
                                   event.isAutoRepeat(), event.text(),
                                   keypad_navigation)
        if route == "action":
            self.dispatch(payload)
        elif route == "native":
            self.SendScintilla(payload)
        elif route == "text":
            # Older QScintilla may crash on a Qt key event containing a
            # surrogate pair. Use the native byte-oriented replacement API.
            self.type_text(payload)
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            event.accept()  # X11 PRIMARY paste must not bypass normalization
        else:
            super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):
        event.accept()

    def dragEnterEvent(self, event):
        event.ignore()

    def dragMoveEvent(self, event):
        event.ignore()

    def dropEvent(self, event):
        event.ignore()


class Scratchpad(QtWidgets.QWidget):
    """One editor, ten editing commands, four arrows and a shortcut toggle."""

    def __init__(self, clipboard=None):
        super().__init__()
        self.setWindowTitle("Scratchpad")
        self.setAcceptDrops(False)
        self.clipboard = clipboard if clipboard is not None else Clipboard()
        self.editor = Editor(self.perform)
        self.buttons = {}
        self.arrow_buttons = {}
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
            button.clicked.connect(lambda checked=False, action=name: self.perform(action))
            self.buttons[name] = button
            (toolbar if index < 6 else second_row).addWidget(button)
        self.shortcut_toggle = QtWidgets.QPushButton("Shortcuts: On")
        self.shortcut_toggle.setCheckable(True)
        self.shortcut_toggle.setChecked(True)
        self.shortcut_toggle.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.shortcut_toggle.setToolTip("Toggle keyboard shortcuts, Backspace and physical arrow keys")
        self.shortcut_toggle.toggled.connect(self.set_shortcuts_enabled)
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
            button.clicked.connect(lambda checked=False, arrow=key: self.editor.move_cursor(arrow))
            self.arrow_buttons[direction.lower()] = button
            second_row.addWidget(button)
        toolbar.addStretch()
        second_row.addStretch()
        layout.addLayout(toolbar)
        layout.addLayout(second_row)
        layout.addWidget(self.editor)
        self.editor.SCN_UPDATEUI.connect(self.refresh_buttons)
        self.refresh_buttons()
        self.resize(920, 400)
        self.editor.setFocus()

    def set_shortcuts_enabled(self, enabled):
        """Only keyboard dispatch changes; mouse-operated commands stay active."""
        self.editor.shortcuts_enabled = enabled
        self.shortcut_toggle.setText("Shortcuts: On" if enabled else "Shortcuts: Off")

    def refresh_buttons(self, *_):
        selected = not self.editor.SendScintilla(S.SCI_GETSELECTIONEMPTY)
        for name in SELECTION_REQUIRED:
            self.buttons[name].setEnabled(selected)

    def perform(self, action):
        """Dispatch toolbar actions, including those with keyboard bindings."""
        try:
            return self._perform(action)
        finally:
            self.refresh_buttons()

    def _perform(self, action):
        """Route commands; keep selection requirements in one place."""
        editor = self.editor
        if action in ("backspace", "delete_forward"):
            return editor.delete_character(action == "backspace")
        if action == "select_all":
            editor.SendScintilla(S.SCI_SELECTALL)
            return True
        if action == "invert_selection":
            editor.set_ranges(complement(editor.ranges(), editor.length()))
            return True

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
        if action == "swap_clipboard":
            # Whole-document swap must ignore selection and preserve empty
            # documents: raw contents avoid inventing a nonempty selection.
            return self._swap([(0, editor.length())], editor.contents())
        if action == "swap_selected":
            return self._swap(ranges, selection_bytes(editor.contents(), ranges))
        raise ValueError("Unknown scratchpad action: " + action)

    def _copy_selection(self, ranges, cut):
        """Write and verify clipboard text before making any destructive cut."""
        outgoing = normalize(selection_bytes(self.editor.contents(), ranges))
        if not self.clipboard.write(outgoing):
            return False
        if cut:
            self.editor.replace_ranges(ranges, b"")
        return True

    def _paste(self, ranges):
        """A non-text or normalization-empty clipboard must not erase text."""
        incoming = self.clipboard.read()
        if incoming is None or not (incoming := normalize(incoming)):
            return False
        self.editor.replace_ranges(ranges, incoming)
        return True

    def _swap(self, ranges, outgoing):
        """Read old clipboard first; replace only after verified write."""
        incoming = self.clipboard.read()
        if incoming is None:
            return False
        if not self.clipboard.write(normalize(outgoing)):
            return False
        self.editor.replace_ranges(ranges, normalize(incoming))
        return True


def main():
    # Ignore positional filenames and application flags: this is not a file editor.
    app = QtWidgets.QApplication([sys.argv[0]])
    window = Scratchpad()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
