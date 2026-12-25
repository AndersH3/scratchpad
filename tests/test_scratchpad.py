"""Integration tests against an actual Scintilla widget (no display required)."""

import os
import unittest
from unittest.mock import patch
from importlib import import_module

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from scratchpad import (ACTIONS, Clipboard, Key, Mod, Qt, QtCore, QtGui, QtWidgets,
                        S, Scratchpad, complement, merge_ranges, normalize)

# QtTest must come from the binding selected by scratchpad, not whichever
# QtTest happens to be importable. PyQt6.QtTest can exist even if
# PyQt6.Qsci is missing and scratchpad falls back to PyQt5.
QTest = import_module(f"{QtCore.__package__}.QtTest").QTest


class MemoryClipboard:
    def __init__(self):
        self.data = b""
        self.fail_write = False

    def read(self):
        return self.data

    def write(self, data):
        if self.fail_write:
            return False
        self.data = data
        return True


class ScratchpadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def setUp(self):
        self.clipboard = MemoryClipboard()
        self.window = Scratchpad(self.clipboard)
        self.window.show()
        self.editor = self.window.editor
        self.editor.setFocus()
        self.app.processEvents()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def document(self, data, ranges=()):
        self.editor.replace_ranges([(0, self.editor.length())], data)
        self.editor.set_ranges(list(ranges))
        self.window.refresh_buttons()
        self.app.processEvents()

    def action(self, name):
        return self.window.perform(name)

    def key(self, key, mods=Mod.NoModifier):
        QTest.keyClick(self.editor, key, mods)
        self.app.processEvents()

    def test_qt_test_uses_application_binding(self):
        self.assertEqual(QTest.__module__.split(".")[0], QtCore.__package__)

    def test_exactly_fifteen_buttons(self):
        self.assertEqual(list(self.window.buttons),
                         [action[0] for action in ACTIONS])
        self.assertEqual(len(self.window.findChildren(QtWidgets.QPushButton)), 15)
        self.assertEqual(sum(key is not None for _, _, key, _, _ in ACTIONS), 9)
        self.assertEqual(self.window.buttons["backspace"].text(), "Delete Backwards")
        self.assertEqual(self.window.buttons["delete_forward"].text(), "Delete Forward")
        self.assertEqual(self.window.windowTitle(), "Scratchpad")
        self.assertEqual(self.window.findChildren(QtWidgets.QMenuBar), [])
        self.assertFalse(self.window.buttons["swap_selected"].isEnabled())
        self.assertTrue(self.window.shortcut_toggle.isEnabled())
        self.assertTrue(self.window.shortcut_toggle.isChecked())
        self.assertEqual(self.window.shortcut_toggle.text(), "Shortcuts: On")

    def test_arrow_buttons_available_and_focusless(self):
        self.assertEqual(list(self.window.arrow_buttons), ["left", "up", "down", "right"])
        for direction, button in self.window.arrow_buttons.items():
            self.assertTrue(button.isEnabled())
            self.assertTrue(button.autoRepeat())
            self.assertEqual(button.focusPolicy(), Qt.FocusPolicy.NoFocus)
            self.assertIn(direction, button.accessibleName())
        self.window.shortcut_toggle.click()
        for button in self.window.arrow_buttons.values():
            self.assertTrue(button.isEnabled())

    def test_arrows_when_shortcuts_off(self):
        # Equal-width lines provide unambiguous native vertical movement.
        self.document(b"abc\ndef\nghi", [(5, 5)])
        self.window.shortcut_toggle.click()
        self.clipboard.data = b"untouched"
        for direction, position in (("left", 4), ("right", 5),
                                    ("up", 1), ("down", 5), ("down", 9)):
            with self.subTest(direction=direction):
                QTest.mouseClick(self.window.arrow_buttons[direction], Qt.MouseButton.LeftButton)
                self.app.processEvents()
                self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), position)
                self.assertTrue(self.editor.hasFocus())
                self.assertEqual(self.editor.contents(), b"abc\ndef\nghi")
                self.assertEqual(self.clipboard.data, b"untouched")
                self.assertFalse(self.editor.shortcuts_enabled)

    def test_arrow_buttons_match_native_keys_with_selections(self):
        data = "å中🙂\nabc\ndef".encode()
        for direction, key in (("left", Key.Key_Left), ("right", Key.Key_Right),
                               ("up", Key.Key_Up), ("down", Key.Key_Down)):
            for ranges in ([(0, 2), (9, 12)], [(2, 2)], [(0, 0)], [(len(data), len(data))]):
                with self.subTest(direction=direction, ranges=ranges):
                    self.window.shortcut_toggle.setChecked(True)
                    self.document(data, ranges)
                    self.key(key)
                    expected = (self.editor.raw_ranges(),
                                self.editor.SendScintilla(S.SCI_GETCURRENTPOS))
                    self.document(data, ranges)
                    self.window.shortcut_toggle.setChecked(False)
                    self.window.arrow_buttons[direction].click()
                    self.app.processEvents()
                    self.assertEqual((self.editor.raw_ranges(),
                                      self.editor.SendScintilla(S.SCI_GETCURRENTPOS)), expected)
                    self.assertEqual(self.editor.contents(), data)

    def test_physical_arrows_blocked_with_shortcuts_off(self):
        data = "åbc\ndef\nghi".encode()
        self.window.shortcut_toggle.click()
        self.clipboard.data = b"untouched"
        send = self.editor.SendScintilla

        def state():
            return (
                self.editor.contents(), self.clipboard.data,
                send(S.SCI_GETCURRENTPOS), send(S.SCI_GETMAINSELECTION),
                tuple((send(S.SCI_GETSELECTIONNANCHOR, i),
                       send(S.SCI_GETSELECTIONNCARET, i))
                      for i in range(send(S.SCI_GETSELECTIONS))),
            )

        for ranges in ([(5, 5)], [(0, 2), (5, 7)]):
            self.document(data, ranges)
            expected = state()
            for key in (Key.Key_Left, Key.Key_Right, Key.Key_Up, Key.Key_Down):
                for mods in (Mod.NoModifier, Mod.ShiftModifier, Mod.KeypadModifier,
                             Mod.ShiftModifier | Mod.KeypadModifier, Mod.ControlModifier):
                    with self.subTest(key=key, mods=mods, ranges=ranges):
                        self.key(key, mods)
                        self.assertEqual(state(), expected)
                        event = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress,
                                               key, mods, "", True)
                        self.app.sendEvent(self.editor, event)
                        self.app.processEvents()
                        self.assertEqual(state(), expected)

        # Re-enabling restores ordinary arrows, Shift-selection and repeat.
        self.window.shortcut_toggle.click()
        for key, position in ((Key.Key_Left, 4), (Key.Key_Right, 6),
                              (Key.Key_Up, 1), (Key.Key_Down, 9)):
            self.document(b"abc\ndef\nghi", [(5, 5)])
            send(S.SCI_CHOOSECARETX)
            self.key(key)
            self.assertEqual(send(S.SCI_GETCURRENTPOS), position)
            self.document(b"abc\ndef\nghi", [(5, 5)])
            send(S.SCI_CHOOSECARETX)
            self.key(key, Mod.ShiftModifier)
            self.assertEqual(self.editor.ranges(), [(min(5, position), max(5, position))])
            self.document(b"abc\ndef\nghi", [(5, 5)])
            send(S.SCI_CHOOSECARETX)
            event = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, key,
                                   Mod.NoModifier, "", True)
            self.app.sendEvent(self.editor, event)
            self.assertEqual(send(S.SCI_GETCURRENTPOS), position)

    def test_keypad_native_aliases_blocked_without_disabling_regular_digits(self):
        self.document(b"abc\ndef\nghi", [(5, 5)])
        self.clipboard.data = b"untouched"
        self.window.shortcut_toggle.click()
        send = self.editor.SendScintilla

        def post(key, mods, scan, sym, value, repeat=False):
            event = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, key, mods,
                                    scan, sym, 0, value, repeat)
            self.app.sendEvent(self.editor, event)
            self.app.processEvents()

        # Simulate the actual extended QKeyEvent fields passed by XCB/Wayland
        # while running real editor widgets using the offscreen backend.
        with patch.object(QtGui.QGuiApplication, "platformName", return_value="wayland"):
            for digit, arrow, digit_sym, arrow_sym, scan in (
                (2, Key.Key_Down, 0xffb2, 0xff99, 88),
                (4, Key.Key_Left, 0xffb4, 0xff96, 83),
                (6, Key.Key_Right, 0xffb6, 0xff98, 85),
                (8, Key.Key_Up, 0xffb8, 0xff97, 80),
            ):
                key = getattr(Key, f"Key_{digit}")
                for repeat in (False, True):
                    for args in (
                        (key, Mod.KeypadModifier, 0, 0, str(digit)),
                        (key, Mod.NoModifier, scan, digit_sym, str(digit)),
                        (key, Mod.NoModifier, scan, 0, str(digit)),
                        (Key.Key_unknown, Mod.NoModifier, scan, arrow_sym, ""),
                        (arrow, Mod.KeypadModifier, scan, arrow_sym, ""),
                        (arrow, Mod.ShiftModifier, scan, arrow_sym, ""),
                    ):
                        with self.subTest(digit=digit, args=args, repeat=repeat):
                            post(*args, repeat=repeat)
                            self.assertEqual(self.editor.contents(), b"abc\ndef\nghi")
                            self.assertEqual(send(S.SCI_GETCURRENTPOS), 5)
                            self.assertEqual(self.editor.raw_ranges(), [(5, 5)])
                            self.assertEqual(self.clipboard.data, b"untouched")
            # Distinguish keypad navigation from normal dedicated Home.
            post(Key.Key_Home, Mod.NoModifier, 79, 0xff95, "")
            self.assertEqual(send(S.SCI_GETCURRENTPOS), 5)
            post(Key.Key_Home, Mod.NoModifier, 110, 0xff50, "")
            self.assertEqual(send(S.SCI_GETCURRENTPOS), 4)
            # Top-row digits continue to type even when shortcuts are off.
            for digit in (2, 4, 6, 8):
                post(getattr(Key, f"Key_{digit}"), Mod.NoModifier,
                     digit + 9, ord(str(digit)), str(digit))
            self.assertEqual(self.editor.contents(), b"abc\n2468def\nghi")
            # Restore keypad input in enabled mode.
            self.window.shortcut_toggle.click()
            post(Key.Key_2, Mod.KeypadModifier, 88, 0xffb2, "2")
            self.assertEqual(self.editor.contents(), b"abc\n24682def\nghi")
            post(Key.Key_Left, Mod.KeypadModifier, 83, 0xff96, "")
            self.assertEqual(send(S.SCI_GETCURRENTPOS), 8)

    def test_arrow_button_repeats_with_shortcuts_off(self):
        self.document(b"abcdefgh", [(8, 8)])
        self.window.shortcut_toggle.click()
        button = self.window.arrow_buttons["left"]
        button.setAutoRepeatDelay(30)
        button.setAutoRepeatInterval(30)
        QTest.mousePress(button, Qt.MouseButton.LeftButton)
        QTest.qWait(115)
        QTest.mouseRelease(button, Qt.MouseButton.LeftButton)
        self.assertLessEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 6)
        self.assertEqual(self.editor.contents(), b"abcdefgh")

    def test_normalization(self):
        self.assertEqual(normalize(b" \r\n\t first \t\rsecond \n\t "), b"first\nsecond")
        self.assertEqual(normalize(b" \t\n "), b"")
        self.assertEqual(normalize(b"  a\n  b  "), b"a\n  b")
        self.assertEqual(normalize(" å 🙂 ".encode()), "å 🙂".encode())
        self.assertEqual(merge_ranges([(5, 1), (3, 7), (7, 9), (0, 0)]), [(1, 9)])

    def test_exhaustive_complement_real_scintilla(self):
        self.document(b"abcdefgh")
        for mask in range(256):
            ranges = merge_ranges((i, i + 1) for i in range(8) if mask & (1 << i))
            self.editor.set_ranges(ranges)
            self.assertEqual(self.editor.ranges(), ranges)
            self.action("invert_selection")
            self.assertEqual(self.editor.ranges(), complement(ranges, 8), mask)
            self.action("invert_selection")
            self.assertEqual(self.editor.ranges(), ranges, mask)
            self.assertEqual(self.editor.contents(), b"abcdefgh")

    def test_copy_and_cut_disconnected(self):
        self.document(b"one two three", [(0, 4), (7, 13)])
        self.assertTrue(self.action("copy"))
        self.assertEqual(self.clipboard.data, b"one  three")
        self.assertEqual(self.editor.contents(), b"one two three")
        self.assertTrue(self.action("cut"))
        self.assertEqual(self.editor.contents(), b"two")
        self.assertEqual(self.editor.ranges(), [])

    def test_multirange_paste_and_unicode(self):
        data = "å中🙂 Z".encode()
        self.document(data, [(0, 2), (5, 9)])
        self.clipboard.data = " ö\r\n ".encode()
        self.action("paste")
        self.assertEqual(self.editor.contents(), "ö中 Z".encode())
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 2)

    def test_paste_blank_does_not_erase(self):
        self.document(b"abc", [(0, 3)])
        self.clipboard.data = b" \t\r\n"
        self.assertFalse(self.action("paste"))
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.editor.ranges(), [(0, 3)])

    def test_swap_whole_ignores_selection(self):
        self.document(b"  one two  ", [(2, 5)])
        self.clipboard.data = b"\r\n new \t\r\n"
        self.assertTrue(self.action("swap_clipboard"))
        self.assertEqual(self.editor.contents(), b"new")
        self.assertEqual(self.clipboard.data, b"one two")
        self.assertEqual(self.editor.ranges(), [])
        self.action("swap_clipboard")
        self.assertEqual(self.editor.contents(), b"one two")
        self.assertEqual(self.clipboard.data, b"new")

    def test_swap_with_empty_clipboard_and_document(self):
        self.document(b"abc")
        self.clipboard.data = b""
        self.assertTrue(self.action("swap_clipboard"))
        self.assertEqual(self.editor.contents(), b"")
        self.assertEqual(self.clipboard.data, b"abc")
        self.assertTrue(self.action("swap_clipboard"))
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.clipboard.data, b"")

    def test_swap_selected_disconnected(self):
        self.document(b"one two three", [(0, 4), (7, 13)])
        self.clipboard.data = b" X "
        self.window.buttons["swap_selected"].click()
        self.assertEqual(self.editor.contents(), b"Xtwo")
        self.assertEqual(self.clipboard.data, b"one  three")
        self.assertEqual(self.editor.ranges(), [])
        self.assertFalse(self.window.buttons["swap_selected"].isEnabled())

    def test_swap_selected_empty_selection(self):
        self.document(b"abc")
        self.clipboard.data = b"new"
        self.assertFalse(self.action("swap_selected"))
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.clipboard.data, b"new")

    def test_nontext_and_failed_clipboard_protect_document(self):
        self.document(b"abc", [(0, 3)])
        self.clipboard.data = None
        for action in ("paste", "swap_clipboard", "swap_selected"):
            self.assertFalse(self.action(action))
            self.assertEqual(self.editor.contents(), b"abc")
        self.clipboard.data = b"original"
        self.clipboard.fail_write = True
        for action in ("cut", "swap_clipboard", "swap_selected"):
            self.assertFalse(self.action(action))
            self.assertEqual(self.editor.contents(), b"abc")
            self.assertEqual(self.clipboard.data, b"original")

    def test_nul_and_unicode_byte_boundaries(self):
        data = "å🙂".encode() + b"\x00" + "中".encode()
        self.document(data, [(2, 6), (7, 10)])
        self.action("copy")
        self.assertEqual(self.clipboard.data, "🙂中".encode())
        self.action("invert_selection")
        self.assertEqual(self.editor.ranges(), [(0, 2), (6, 7)])
        self.action("copy")
        self.assertEqual(self.clipboard.data, "å".encode() + b"\x00")
        self.clipboard.data = b"A\x00B"
        self.action("swap_clipboard")
        self.assertEqual(self.editor.contents(), b"A\x00B")
        self.assertEqual(self.clipboard.data, data)

    def test_all_nine_shortcuts(self):
        for name, _, key, mods, _ in ACTIONS:
            if key is None:
                continue
            with self.subTest(name=name):
                self.document(b"abcdef", [(2, 4)])
                self.clipboard.data = b"X"
                self.key(key, mods)
                expected = {
                    "cut": (b"abef", b"cd", []),
                    "copy": (b"abcdef", b"cd", [(2, 4)]),
                    "paste": (b"abXef", b"X", []),
                    "delete_selected": (b"abef", b"X", []),
                    "backspace": (b"abcef", b"X", [(2, 3)]),
                    "select_all": (b"abcdef", b"X", [(0, 6)]),
                    "invert_selection": (b"abcdef", b"X", [(0, 2), (4, 6)]),
                    "swap_clipboard": (b"X", b"abcdef", []),
                    "swap_selected": (b"abXef", b"cd", []),
                }[name]
                self.assertEqual((self.editor.contents(), self.clipboard.data,
                                  self.editor.ranges()), expected)

    def test_toggle_blocks_every_command_shortcut_and_backspace(self):
        self.document(b"abcdef", [(2, 4)])
        self.clipboard.data = b"keep"
        QTest.mouseClick(self.window.shortcut_toggle, Qt.MouseButton.LeftButton)
        self.app.processEvents()
        self.assertFalse(self.window.shortcut_toggle.isChecked())
        self.assertFalse(self.editor.shortcuts_enabled)
        self.assertEqual(self.window.shortcut_toggle.text(), "Shortcuts: Off")
        for name, _, key, mods, _ in ACTIONS:
            if key is None:
                continue
            with self.subTest(shortcut=name):
                self.key(key, mods)
                self.assertEqual(self.editor.contents(), b"abcdef")
                self.assertEqual(self.clipboard.data, b"keep")
                self.assertEqual(self.editor.ranges(), [(2, 4)])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcdef")
        self.assertEqual(self.editor.ranges(), [(2, 4)])
        self.assertEqual(self.clipboard.data, b"keep")
        event = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, Key.Key_Backspace,
                               Mod.NoModifier, "", True)
        self.app.sendEvent(self.editor, event)
        self.assertEqual(self.editor.contents(), b"abcdef")
        QTest.mouseClick(self.window.shortcut_toggle, Qt.MouseButton.LeftButton)
        self.assertTrue(self.editor.shortcuts_enabled)
        self.assertEqual(self.window.shortcut_toggle.text(), "Shortcuts: On")
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcef")
        self.assertEqual(self.editor.ranges(), [(2, 3)])
        self.key(Key.Key_C, Mod.ControlModifier)
        self.assertEqual(self.clipboard.data, b"c")

    def test_toggle_off_keeps_all_toolbar_commands_available(self):
        self.window.shortcut_toggle.click()
        self.assertFalse(self.editor.shortcuts_enabled)
        expected = {
            "cut": (b"abef", b"cd", []),
            "copy": (b"abcdef", b"cd", [(2, 4)]),
            "paste": (b"abXef", b"X", []),
            "delete_selected": (b"abef", b"X", []),
            "backspace": (b"abcef", b"X", [(2, 3)]),
            "delete_forward": (b"abcdf", b"X", [(2, 4)]),
            "select_all": (b"abcdef", b"X", [(0, 6)]),
            "invert_selection": (b"abcdef", b"X", [(0, 2), (4, 6)]),
            "swap_clipboard": (b"X", b"abcdef", []),
            "swap_selected": (b"abXef", b"cd", []),
        }
        for name, *_ in ACTIONS:
            with self.subTest(button=name):
                self.document(b"abcdef", [(2, 4)])
                self.clipboard.data = b"X"
                self.assertTrue(self.window.buttons[name].isEnabled())
                QTest.mouseClick(self.window.buttons[name], Qt.MouseButton.LeftButton)
                self.app.processEvents()
                self.assertEqual((self.editor.contents(), self.clipboard.data,
                                  self.editor.ranges()), expected[name])
                self.assertFalse(self.editor.shortcuts_enabled)

    def test_toggle_off_keeps_ordinary_typing_and_home_end(self):
        self.document(b"")
        self.window.shortcut_toggle.click()
        QTest.keyClicks(self.editor, "abc")
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abc")
        self.key(Key.Key_Home)
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 0)
        self.key(Key.Key_End)
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 3)
        self.window.arrow_buttons["left"].click()
        self.editor.set_ranges([(1, 2)])
        self.assertEqual(self.editor.ranges(), [(1, 2)])
        self.key(Key.Key_Enter)
        self.assertEqual(self.editor.contents(), b"a\nc")
        self.key(Key.Key_Tab)
        self.assertEqual(self.editor.contents(), b"a\n\tc")

    def test_new_window_defaults_to_shortcuts_enabled(self):
        self.window.shortcut_toggle.click()
        self.assertFalse(self.editor.shortcuts_enabled)
        other = Scratchpad(self.clipboard)
        try:
            self.assertTrue(other.editor.shortcuts_enabled)
            self.assertTrue(other.shortcut_toggle.isChecked())
        finally:
            other.close()
            other.deleteLater()

    def test_disallowed_shortcuts(self):
        self.document(b"abc", [(0, 3)])
        self.clipboard.data = b"keep"
        allowed = {(key, int(mods.value if hasattr(mods, "value") else mods))
                   for _, _, key, mods, _ in ACTIONS if key is not None}
        for mod in (Mod.ControlModifier, Mod.ControlModifier | Mod.ShiftModifier):
            for key in range(ord("A"), ord("Z") + 1):
                if (key, int(mod.value if hasattr(mod, "value") else mod)) in allowed:
                    continue
                self.key(Key(key), mod)
                self.assertEqual(self.editor.contents(), b"abc")
                self.assertEqual(self.editor.ranges(), [(0, 3)])
                self.assertEqual(self.clipboard.data, b"keep")
        for key, mods in (
            (Key.Key_Insert, Mod.ShiftModifier), (Key.Key_Delete, Mod.ShiftModifier),
            (Key.Key_Delete, Mod.ControlModifier), (Key.Key_Delete, Mod.AltModifier),
            (Key.Key_Insert, Mod.ControlModifier), (Key.Key_F1, Mod.NoModifier),
            (Key.Key_F5, Mod.NoModifier), (Key.Key_Left, Mod.ControlModifier),
            (Key.Key_Return, Mod.ControlModifier), (Key.Key_Tab, Mod.ControlModifier),
            (Key.Key_Backtab, Mod.ShiftModifier), (Key.Key_Menu, Mod.NoModifier),
        ):
            self.key(key, mods)
            self.assertEqual(self.editor.contents(), b"abc")
            self.assertEqual(self.editor.ranges(), [(0, 3)])
            self.assertEqual(self.clipboard.data, b"keep")
        self.assertTrue(self.window.isVisible())

    def test_typing_navigation_and_selection(self):
        self.document(b"")
        QTest.keyClicks(self.editor, "abC")
        self.key(Key.Key_Tab)
        self.key(Key.Key_Return)
        QTest.keyClicks(self.editor, "de")
        self.key(Key.Key_Left)
        self.key(Key.Key_Left, Mod.ShiftModifier)
        self.assertEqual(self.editor.contents(), b"abC\t\nde")
        self.assertEqual(self.editor.ranges(), [(5, 6)])
        self.key(Key.Key_Delete)
        self.assertEqual(self.editor.contents(), b"abC\t\ne")
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abC\te")

    def test_delete_selected_button_does_not_touch_clipboard(self):
        self.document(b"one two three", [(0, 4), (7, 13)])
        self.clipboard.data = b"keep"
        self.window.buttons["delete_selected"].click()
        self.assertEqual(self.editor.contents(), b"two")
        self.assertEqual(self.clipboard.data, b"keep")
        self.assertEqual(self.editor.ranges(), [])
        self.assertFalse(self.window.buttons["delete_selected"].isEnabled())

    def test_delete_without_selection_is_noop(self):
        self.document(b"abc")
        self.editor.set_ranges([(1, 1)])
        self.clipboard.data = b"keep"
        self.assertFalse(self.action("delete_selected"))
        self.key(Key.Key_Delete)
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.clipboard.data, b"keep")
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 1)

    def test_backspace_button_works_with_shortcuts_disabled(self):
        self.document("å中🙂 xy".encode(), [(0, 2), (5, 9)])
        self.clipboard.data = b"keep"
        self.window.shortcut_toggle.click()
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), "å中🙂 xy".encode())
        button = self.window.buttons["backspace"]
        self.assertTrue(button.isEnabled())
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), "å中 xy".encode())
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        self.assertEqual(self.clipboard.data, b"keep")
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), "å xy".encode())
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), b" xy")
        self.assertEqual(self.editor.ranges(), [])
        self.assertFalse(self.action("backspace"))
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), b" xy")
        self.assertFalse(self.editor.shortcuts_enabled)

    def test_backspace_button_repeat_when_shortcuts_disabled(self):
        self.document(b"abcdefgh", [(0, 2), (4, 8)])
        self.window.shortcut_toggle.click()
        button = self.window.buttons["backspace"]
        self.assertTrue(button.autoRepeat())
        button.setAutoRepeatDelay(30)
        button.setAutoRepeatInterval(30)
        QTest.mousePress(button, Qt.MouseButton.LeftButton)
        QTest.qWait(115)
        QTest.mouseRelease(button, Qt.MouseButton.LeftButton)
        self.assertLessEqual(self.editor.length(), 6)
        self.assertTrue(self.editor.contents().startswith(b"ab"))
        self.assertEqual(self.editor.ranges()[0], (0, 2))

    def test_backspace_keyboard_repeat_when_shortcuts_enabled(self):
        self.document(b"abcdefgh", [(0, 2), (4, 7)])
        event = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, Key.Key_Backspace,
                               Mod.NoModifier, "", True)
        self.app.sendEvent(self.editor, event)
        self.assertEqual(self.editor.contents(), b"abcdefh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 6)])

    def test_backspace_preserves_other_selected_characters(self):
        self.document(b"abcdefgh", [(0, 2), (4, 7)])
        self.clipboard.data = b"keep"
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcdefh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 6)])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcdeh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 5)])
        self.assertEqual(self.clipboard.data, b"keep")

    def test_backspace_reverse_selection_preserves_direction_and_main(self):
        self.document(b"abcdefgh")
        send = self.editor.SendScintilla
        send(S.SCI_SETSELECTION, 2, 0)
        send(S.SCI_ADDSELECTION, 4, 7)
        send(S.SCI_SETMAINSELECTION, 1)
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcefgh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (3, 6)])
        self.assertEqual(send(S.SCI_GETMAINSELECTION), 1)
        self.assertEqual(send(S.SCI_GETSELECTIONNCARET, 1), 3)
        self.assertEqual(send(S.SCI_GETSELECTIONNANCHOR, 1), 6)

    def test_backspace_at_empty_main_caret_preserves_other_range(self):
        self.document(b"abcdefgh", [(0, 2), (6, 6)])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcdegh")
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 5)

    def test_backspace_unicode_removes_one_complete_codepoint(self):
        data = "å中🙂 xy".encode()
        self.document(data, [(0, 2), (5, 9)])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), "å中 xy".encode())
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), "å xy".encode())
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b" xy")
        self.assertEqual(self.editor.ranges(), [])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b" xy")

    def test_backspace_at_document_start_is_noop(self):
        self.document(b"abc", [(1, 3), (0, 0)])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.editor.ranges(), [(1, 3)])
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 0)

    def test_backspace_exhaustive_selection_preservation(self):
        data = b"abcdefgh"
        send = self.editor.SendScintilla
        for mask in range(256):
            ranges = merge_ranges((i, i + 1) for i in range(8) if mask & (1 << i))
            for main in range(max(1, len(ranges))):
                self.document(data, ranges)
                send(S.SCI_SETMAINSELECTION, main)
                end = send(S.SCI_GETCURRENTPOS)
                deleted = end - 1 if end else None
                self.key(Key.Key_Backspace)
                expected = (data[:deleted] + data[deleted + 1:]
                            if deleted is not None else data)
                expected_selected = merge_ranges(
                    (i - int(deleted is not None and i > deleted),
                     i + 1 - int(deleted is not None and i > deleted))
                    for i in range(8)
                    if mask & (1 << i) and i != deleted
                )
                self.assertEqual(self.editor.contents(), expected, (mask, main))
                self.assertEqual(self.editor.ranges(), expected_selected, (mask, main))

    def test_delete_forward_button_preserves_selected_text_and_clipboard(self):
        self.document(b"abcdefgh", [(0, 2), (4, 6)])
        self.clipboard.data = b"keep"
        self.window.shortcut_toggle.click()
        button = self.window.buttons["delete_forward"]
        self.assertTrue(button.isEnabled())
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), b"abcdefh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 6)])
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 6)
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), b"abcdef")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 6)])
        self.assertFalse(self.action("delete_forward"))
        self.assertEqual(self.clipboard.data, b"keep")
        self.assertFalse(self.editor.shortcuts_enabled)

    def test_delete_forward_reverse_selection_preserves_direction(self):
        self.document(b"abcdefgh")
        send = self.editor.SendScintilla
        send(S.SCI_SETSELECTION, 2, 0)
        send(S.SCI_ADDSELECTION, 4, 7)
        send(S.SCI_SETMAINSELECTION, 1)
        self.assertTrue(self.action("delete_forward"))
        self.assertEqual(self.editor.contents(), b"abcdfgh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 6)])
        self.assertEqual(send(S.SCI_GETMAINSELECTION), 1)
        self.assertEqual(send(S.SCI_GETSELECTIONNCARET, 1), 4)
        self.assertEqual(send(S.SCI_GETSELECTIONNANCHOR, 1), 6)

    def test_delete_forward_unicode_at_empty_main_caret(self):
        self.document("å中🙂 xy".encode(), [(0, 2), (2, 2)])
        self.assertTrue(self.action("delete_forward"))
        self.assertEqual(self.editor.contents(), "å🙂 xy".encode())
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        self.assertTrue(self.action("delete_forward"))
        self.assertEqual(self.editor.contents(), "å xy".encode())
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 2)

    def test_delete_forward_empty_and_end_noop(self):
        self.document(b"")
        self.assertFalse(self.action("delete_forward"))
        self.document(b"abc", [(0, 3)])
        self.assertFalse(self.action("delete_forward"))
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.editor.ranges(), [(0, 3)])

    def test_delete_forward_repeat_with_shortcuts_off(self):
        self.document(b"abcdefgh", [(0, 2), (4, 5)])
        self.window.shortcut_toggle.click()
        button = self.window.buttons["delete_forward"]
        self.assertTrue(button.autoRepeat())
        button.setAutoRepeatDelay(30)
        button.setAutoRepeatInterval(30)
        QTest.mousePress(button, Qt.MouseButton.LeftButton)
        QTest.qWait(115)
        QTest.mouseRelease(button, Qt.MouseButton.LeftButton)
        self.assertLessEqual(self.editor.length(), 6)
        self.assertTrue(self.editor.contents().startswith(b"abcde"))
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 5)])

    def test_delete_forward_exhaustive_selection_preservation(self):
        data = b"abcdefgh"
        send = self.editor.SendScintilla
        for mask in range(256):
            ranges = merge_ranges((i, i + 1) for i in range(8) if mask & (1 << i))
            for main in range(max(1, len(ranges))):
                self.document(data, ranges)
                send(S.SCI_SETMAINSELECTION, main)
                pos = send(S.SCI_GETCURRENTPOS)
                deleted = pos if pos < len(data) else None
                self.action("delete_forward")
                expected = (data[:deleted] + data[deleted + 1:]
                            if deleted is not None else data)
                expected_selected = merge_ranges(
                    (i - int(deleted is not None and i > deleted),
                     i + 1 - int(deleted is not None and i > deleted))
                    for i in range(8)
                    if mask & (1 << i) and i != deleted
                )
                self.assertEqual(self.editor.contents(), expected, (mask, main))
                self.assertEqual(self.editor.ranges(), expected_selected, (mask, main))

    def test_native_multiple_selection_typing(self):
        self.document(b"one two three", [(0, 3), (8, 13)])
        QTest.keyClicks(self.editor, "X")
        self.assertEqual(self.editor.contents(), b"X two X")

    def test_altgr_and_unicode_input(self):
        self.document(b"")
        for key, mods, value in ((Key.Key_2, Mod.ControlModifier | Mod.AltModifier, "@"),
                                 (Key.Key_E, Mod.ControlModifier | Mod.AltModifier, "€"),
                                 (Key.Key_unknown, Mod.NoModifier, "å🙂")):
            event = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, key, mods, value)
            self.app.sendEvent(self.editor, event)
        self.assertEqual(self.editor.contents(), "@€å🙂".encode())

    def test_input_method_commit(self):
        self.document(b"")
        event = QtGui.QInputMethodEvent()
        event.setCommitString("å🙂中")
        self.app.sendEvent(self.editor, event)
        self.assertEqual(self.editor.contents(), "å🙂中".encode())

    def test_actual_clipboard_swap_integration(self):
        clipboard = Clipboard()
        self.window.clipboard = clipboard
        self.document("  å middle 中  ".encode())
        self.editor.set_ranges([(2, 4), (12, 15)])
        self.assertTrue(clipboard.write("🙂".encode()))
        self.assertTrue(self.action("swap_clipboard"))
        self.assertEqual(self.editor.contents(), "🙂".encode())
        self.assertEqual(clipboard.read(), "å middle 中".encode())
        self.editor.set_ranges([(0, 4)])
        self.assertTrue(self.action("swap_selected"))
        self.assertEqual(self.editor.contents(), "å middle 中".encode())
        self.assertEqual(clipboard.read(), "🙂".encode())

    def test_text_tools_disabled_without_selection(self):
        self.document(b"abc")
        self.assertFalse(self.window.buttons["cut"].isEnabled())
        self.assertFalse(self.window.buttons["copy"].isEnabled())
        self.assertFalse(self.window.buttons["swap_selected"].isEnabled())
        self.key(Key.Key_A, Mod.ControlModifier)
        for action in ("cut", "copy", "delete_selected", "swap_selected"):
            self.assertTrue(self.window.buttons[action].isEnabled())
        self.key(Key.Key_Left)
        for action in ("cut", "copy", "delete_selected", "swap_selected"):
            self.assertFalse(self.window.buttons[action].isEnabled())

    def test_auto_repeat_does_not_swap_repeatedly(self):
        self.document(b"abc")
        self.clipboard.data = b"X"
        event = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, Key.Key_X,
                               Mod.ControlModifier | Mod.ShiftModifier, "", True)
        self.app.sendEvent(self.editor, event)
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.clipboard.data, b"X")

    def test_middle_button_and_drop_do_not_paste(self):
        self.document(b"abc")
        self.clipboard.data = b"new"
        QTest.mouseClick(self.editor.viewport(), Qt.MouseButton.MiddleButton)
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertFalse(self.editor.acceptDrops())
        self.assertFalse(self.editor.viewport().acceptDrops())
        self.assertFalse(self.window.acceptDrops())

    def test_undo_not_collected_and_context_menu_disabled(self):
        self.document(b"abc")
        self.assertFalse(self.editor.SendScintilla(S.SCI_GETUNDOCOLLECTION))
        self.assertFalse(self.editor.SendScintilla(S.SCI_CANUNDO))
        self.assertEqual(self.editor.contextMenuPolicy(),
                         Qt.ContextMenuPolicy.PreventContextMenu)

    def test_fresh_window_starts_empty(self):
        self.document(b"not persistent")
        second = Scratchpad(self.clipboard)
        try:
            self.assertEqual(second.editor.contents(), b"")
        finally:
            second.close()
            second.deleteLater()

    def test_actual_qt_clipboard_roundtrip(self):
        clipboard = Clipboard()
        self.assertTrue(clipboard.write("å中🙂".encode()))
        self.assertEqual(clipboard.read(), "å中🙂".encode())
        self.assertTrue(clipboard.write(b""))
        self.assertEqual(clipboard.read(), b"")
        mime = QtCore.QMimeData()
        mime.setData("application/octet-stream", b"binary")
        clipboard.qt.setMimeData(mime)
        self.assertIsNone(clipboard.read())


if __name__ == "__main__":
    unittest.main()
