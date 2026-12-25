#!/usr/bin/env python3
"""An eleven-button, memory-only scratchpad using the native Scintilla widget."""

import sys
import unicodedata

# Check the Scintilla binding first. Qt6 itself may be installed without
# QScintilla, in which case the application must use Qt5 consistently.
try:
    from PyQt6 import Qsci, QtCore, QtGui, QtWidgets, sip
except ImportError:
    from PyQt5 import Qsci, QtCore, QtGui, QtWidgets, sip

Qt = QtCore.Qt
Key = Qt.Key
Mod = Qt.KeyboardModifier
Event = QtCore.QEvent.Type
S = Qsci.QsciScintillaBase

# Ten editing commands; nine also have a keyboard binding.
ACTIONS = (
    ("cut", "Cut", Key.Key_X, Mod.ControlModifier, "Ctrl+X"),
    ("copy", "Copy", Key.Key_C, Mod.ControlModifier, "Ctrl+C"),
    ("paste", "Paste", Key.Key_V, Mod.ControlModifier, "Ctrl+V"),
    ("delete_selected", "Delete Selected", Key.Key_Delete, Mod.NoModifier, "Delete"),
    ("backspace", "Delete Backwards", Key.Key_Backspace, Mod.NoModifier, "Backspace"),
    ("delete_forward", "Delete Forward", None, None, "Mouse only"),
    ("select_all", "Select All", Key.Key_A, Mod.ControlModifier, "Ctrl+A"),
    ("invert_selection", "Invert Selection", Key.Key_I, Mod.ControlModifier, "Ctrl+I"),
    ("swap_clipboard", "Swap Clipboard", Key.Key_X,
     Mod.ControlModifier | Mod.ShiftModifier, "Ctrl+Shift+X"),
    ("swap_selected", "Swap Selected", Key.Key_I,
     Mod.ControlModifier | Mod.ShiftModifier, "Ctrl+Shift+I"),
)


def enum_value(value):
    """Qt 5 and Qt 6 use different Python representations for flags."""
    return value.value if hasattr(value, "value") else int(value)


SHORTCUTS = {(enum_value(key), enum_value(mod)): name
             for name, _, key, mod, _ in ACTIONS if key is not None}

# Ordinary text navigation, including Shift+arrow selection, is not an
# application shortcut. All native Scintilla command bindings are cleared.
NAVIGATION = {
    Key.Key_Left: (S.SCI_CHARLEFT, S.SCI_CHARLEFTEXTEND),
    Key.Key_Right: (S.SCI_CHARRIGHT, S.SCI_CHARRIGHTEXTEND),
    Key.Key_Up: (S.SCI_LINEUP, S.SCI_LINEUPEXTEND),
    Key.Key_Down: (S.SCI_LINEDOWN, S.SCI_LINEDOWNEXTEND),
    Key.Key_Home: (S.SCI_HOME, S.SCI_HOMEEXTEND),
    Key.Key_End: (S.SCI_LINEEND, S.SCI_LINEENDEXTEND),
    Key.Key_PageUp: (S.SCI_PAGEUP, S.SCI_PAGEUPEXTEND),
    Key.Key_PageDown: (S.SCI_PAGEDOWN, S.SCI_PAGEDOWNEXTEND),
}
EDIT_KEYS = {
    Key.Key_Return: S.SCI_NEWLINE,
    Key.Key_Enter: S.SCI_NEWLINE,
    Key.Key_Tab: S.SCI_TAB,
}


def normalize(data):
    """Normalize CRLF/CR and trim ASCII spaces, tabs and line breaks."""
    data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return b"\n".join(line.rstrip(b" \t") for line in data.split(b"\n")).strip(b" \t\n")


def merge_ranges(ranges):
    """Return the sorted union of non-empty, half-open byte ranges."""
    merged = []
    for start, end in sorted((min(a, b), max(a, b)) for a, b in ranges if a != b):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def complement(ranges, length):
    """Return the complement of merged ranges within [0, length)."""
    result = []
    cursor = 0
    for start, end in ranges:
        if cursor < start:
            result.append((cursor, start))
        cursor = end
    if cursor < length:
        result.append((cursor, length))
    return result


def selection_bytes(data, ranges):
    """Concatenate selected ranges in document order without a separator."""
    return b"".join(data[start:end] for start, end in ranges)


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


def text_input(event, modifiers):
    """Recognize ordinary text and AltGr-generated printable input."""
    value = event.text()
    if not value or any(unicodedata.category(char) in {"Cc", "Cs"} for char in value):
        return False
    if modifiers in (Mod.NoModifier, Mod.ShiftModifier):
        return True
    if modifiers & Mod.GroupSwitchModifier and not modifiers & Mod.MetaModifier:
        return True
    # Some Qt/X11 layouts describe AltGr as Ctrl+Alt. Do not treat plain
    # Ctrl+Alt+letter shortcuts as typing; allow the generated symbol.
    altgr = Mod.ControlModifier | Mod.AltModifier
    if modifiers in (altgr, altgr | Mod.ShiftModifier):
        key = event.key()
        return not (ord("A") <= key <= ord("Z") and value.casefold() == chr(key).lower())
    return False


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
        send(S.SCI_SETUNDOCOLLECTION, 0)
        send(S.SCI_EMPTYUNDOBUFFER)
        self.apply_palette()

    def apply_palette(self):
        palette = self.palette()
        role = QtGui.QPalette.ColorRole
        font = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont)

        def color(which):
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
        # Coalesce touching/overlapping ranges but retain standalone carets.
        ranges = []
        for start, end in sorted(self.raw_ranges()):
            if ranges and start <= ranges[-1][1]:
                ranges[-1] = (ranges[-1][0], max(end, ranges[-1][1]))
            else:
                ranges.append((start, end))
        delta, carets = 0, []
        for start, end in ranges:
            pos = start + delta + len(data)
            carets.append((pos, pos))
            delta += len(data) - (end - start)
        for start, end in reversed(ranges):
            send(S.SCI_SETTARGETRANGE, start, end)
            send(S.SCI_REPLACETARGET, len(data), data)
        self.set_ranges(carets)
        send(S.SCI_CHOOSECARETX)
        send(S.SCI_SCROLLCARET)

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
        mods = event.modifiers() & ~Mod.KeypadModifier
        key = event.key()
        action = SHORTCUTS.get((enum_value(key), enum_value(mods)))
        if action is not None:
            # Consume recognized commands even while disabled so they
            # never fall through to Scintilla or ordinary text insertion.
            if self.shortcuts_enabled and (action == "backspace" or not event.isAutoRepeat()):
                self.dispatch(action)
        elif mods in (Mod.NoModifier, Mod.ShiftModifier) and key in NAVIGATION:
            self.SendScintilla(NAVIGATION[key][mods == Mod.ShiftModifier])
        elif mods == Mod.NoModifier and key in EDIT_KEYS:
            self.SendScintilla(EDIT_KEYS[key])
        elif text_input(event, mods):
            # Do not forward Qt key events to old QScintilla versions: a
            # multi-character event containing a surrogate pair may crash.
            self.type_text(event.text())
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
    """One editor, ten commands, a shortcut toggle and no persistent state."""

    def __init__(self, clipboard=None):
        super().__init__()
        self.setWindowTitle("Scratchpad")
        self.setAcceptDrops(False)
        self.clipboard = clipboard if clipboard is not None else Clipboard()
        self.editor = Editor(self.perform)
        self.buttons = {}
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        toolbar = QtWidgets.QHBoxLayout()
        for name, label, _, _, shortcut in ACTIONS:
            button = QtWidgets.QPushButton(label)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setToolTip(shortcut)
            if name in ("backspace", "delete_forward"):
                button.setAutoRepeat(True)
            button.clicked.connect(lambda checked=False, action=name: self.perform(action))
            self.buttons[name] = button
            toolbar.addWidget(button)
        self.shortcut_toggle = QtWidgets.QPushButton("Shortcuts: On")
        self.shortcut_toggle.setCheckable(True)
        self.shortcut_toggle.setChecked(True)
        self.shortcut_toggle.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.shortcut_toggle.setToolTip("Toggle keyboard shortcuts and Backspace")
        self.shortcut_toggle.toggled.connect(self.set_shortcuts_enabled)
        toolbar.addWidget(self.shortcut_toggle)
        toolbar.addStretch()
        layout.addLayout(toolbar)
        layout.addWidget(self.editor)
        self.editor.SCN_UPDATEUI.connect(self.refresh_buttons)
        self.refresh_buttons()
        self.resize(1240, 400)
        self.editor.setFocus()

    def set_shortcuts_enabled(self, enabled):
        """Only keyboard dispatch changes; mouse-operated commands stay active."""
        self.editor.shortcuts_enabled = enabled
        self.shortcut_toggle.setText("Shortcuts: On" if enabled else "Shortcuts: Off")

    def refresh_buttons(self, *_):
        selected = not self.editor.SendScintilla(S.SCI_GETSELECTIONEMPTY)
        for name in ("cut", "copy", "delete_selected", "swap_selected"):
            self.buttons[name].setEnabled(selected)

    def perform(self, action):
        """Dispatch toolbar actions, including those with keyboard bindings."""
        try:
            return self._perform(action)
        finally:
            self.refresh_buttons()

    def _perform(self, action):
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
        if action in ("cut", "copy", "delete_selected", "swap_selected") and not ranges:
            return False
        if action == "delete_selected":
            editor.replace_ranges(ranges, b"")
            return True
        if action in ("cut", "copy"):
            outgoing = normalize(selection_bytes(editor.contents(), ranges))
            if not self.clipboard.write(outgoing):
                return False
            if action == "cut":
                editor.replace_ranges(ranges, b"")
            return True

        if action not in ("paste", "swap_clipboard", "swap_selected"):
            raise ValueError("Unknown scratchpad action: " + action)
        incoming = self.clipboard.read()
        if incoming is None:
            return False
        incoming = normalize(incoming)
        if action == "paste":
            if not incoming:
                return False
            editor.replace_ranges(ranges, incoming)
            return True

        if action == "swap_clipboard":
            ranges = [(0, editor.length())]
        outgoing = normalize(selection_bytes(editor.contents(), ranges))
        if not self.clipboard.write(outgoing):
            return False
        editor.replace_ranges(ranges, incoming)
        return True


def main():
    # Ignore positional filenames and application flags: this is not a file editor.
    app = QtWidgets.QApplication([sys.argv[0]])
    window = Scratchpad()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
