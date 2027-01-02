# Toolbar layout, physical keys, shortcut toggling and command tests.

"""Toolbar, keyboard routing and shortcut toggle regressions."""

from typing import cast
from unittest.mock import patch

from scratchpad import (
    ACTIONS,
    Key,
    Mod,
    Qt,
    QtCore,
    QtGui,
    QtWidgets,
    S,
    Scratchpad,
)
from scratchpad_core import Range
from scratchpad_keys import ModifierFlags, enum_value
from scratchpad_qt import NO_FOCUS, NO_MODIFIER
from tests.widget_fixture import (
    KEY_CLICKS,
    MOUSE_CLICK,
    QTest,
    WidgetTestCase,
)


class ScratchpadControlsTests(WidgetTestCase):
    """Exercise the real Scintilla editor for this feature group."""

    # Check that synthetic Qt events use the same binding selected by the
    # application.
    def test_qt_test_uses_application_binding(self) -> None:
        """Verify qt test uses application binding."""
        self.assertEqual(QTest.__module__.split(".")[0], QtCore.__package__)

    # Compare the expected toolbar layout and button inventory with the actual
    # widget.
    def test_exactly_twenty_four_buttons(self) -> None:
        """Verify the new commands precede the existing editing tools."""
        self.assertEqual(
            list(self.window.buttons),
            [
                "create_tab", "delete_tab", "clear_tab", "rename_tab",
                "clear_clipboard", *(action[0] for action in ACTIONS),
                "zoom_in", "zoom_out", "zoom_reset", "always_on_top",
            ]
        )
        self.assertEqual(
            len(self.window.findChildren(QtWidgets.QPushButton)), 24
        )
        self.assertEqual(
            sum(key is not None for _, _, key, _, _ in ACTIONS), 9
        )
        self.assertEqual(
            self.window.buttons["backspace"].text(), "Delete Backwards"
        )
        self.assertEqual(
            self.window.buttons["delete_forward"].text(), "Delete Forward"
        )
        self.assertEqual(self.window.windowTitle(), "Scratchpad")
        self.assertEqual(self.window.findChildren(QtWidgets.QMenuBar), [])
        self.assertFalse(self.window.buttons["swap_selected"].isEnabled())
        self.assertTrue(self.window.shortcut_toggle.isEnabled())
        self.assertTrue(self.window.shortcut_toggle.isChecked())
        self.assertEqual(self.window.shortcut_toggle.text(), "Shortcuts: On")

    # Verify mouse navigation controls cannot steal the native editor's
    # keyboard focus.
    def test_arrow_buttons_available_and_focusless(self) -> None:
        """Verify arrow buttons available and focusless."""
        self.assertEqual(
            list(self.window.arrow_buttons), ["left", "up", "down", "right"]
        )
        for direction, button in self.window.arrow_buttons.items():
            self.assertTrue(button.isEnabled())
            self.assertTrue(button.autoRepeat())
            self.assertEqual(button.focusPolicy(), NO_FOCUS)
            self.assertIn(direction, button.accessibleName())
        self.window.shortcut_toggle.click()
        for button in self.window.arrow_buttons.values():
            self.assertTrue(button.isEnabled())

    # Exercise mouse-operated arrows independently from the physical shortcut
    # toggle.
    def test_arrows_when_shortcuts_off(self) -> None:
        """Verify arrows when shortcuts off."""
        # Equal-width lines provide unambiguous native vertical movement.
        self.document(b"abc\ndef\nghi", [(5, 5)])
        self.window.shortcut_toggle.click()
        self.clipboard.data = b"untouched"
        for direction, position in (
            ("left", 4),
            ("right", 5),
            ("up", 1),
            ("down", 5),
            ("down", 9),
        ):
            with self.subTest(direction=direction):
                MOUSE_CLICK(
                    self.window.arrow_buttons[direction],
                    Qt.MouseButton.LeftButton,
                )
                self.app.processEvents()
                self.assertEqual(
                    self.editor.SendScintilla(S.SCI_GETCURRENTPOS), position
                )
                self.assertTrue(self.editor.hasFocus())
                self.assertEqual(self.editor.contents(), b"abc\ndef\nghi")
                self.assertEqual(self.clipboard.data, b"untouched")
                self.assertFalse(self.editor.shortcuts_enabled)

    # Compare mouse movement with native allowed key movement from identical
    # selection states.
    def test_arrow_buttons_match_native_keys_with_selections(self) -> None:
        """Verify arrow buttons match native keys with selections."""
        data = "å中🙂\nabc\ndef".encode()
        for direction, key in (
            ("left", Key.Key_Left),
            ("right", Key.Key_Right),
            ("up", Key.Key_Up),
            ("down", Key.Key_Down),
        ):
            for ranges in (
                [(0, 2), (9, 12)],
                [(2, 2)],
                [(0, 0)],
                [(len(data), len(data))],
            ):
                with self.subTest(direction=direction, ranges=ranges):
                    self.window.shortcut_toggle.setChecked(True)
                    self.document(data, ranges)
                    self.key(key)
                    expected = (
                        self.editor.raw_ranges(),
                        self.editor.SendScintilla(S.SCI_GETCURRENTPOS),
                    )
                    self.document(data, ranges)
                    self.window.shortcut_toggle.setChecked(False)
                    self.window.arrow_buttons[direction].click()
                    self.app.processEvents()
                    self.assertEqual(
                        (
                            self.editor.raw_ranges(),
                            self.editor.SendScintilla(S.SCI_GETCURRENTPOS),
                        ),
                        expected,
                    )
                    self.assertEqual(self.editor.contents(), data)

    # Exercise blocked physical events across multiple modifier and caret
    # configurations.
    def test_physical_arrows_blocked_with_shortcuts_off(self) -> None:
        """Verify physical arrows blocked with shortcuts off."""
        data = "åbc\ndef\nghi".encode()
        self.window.shortcut_toggle.click()
        self.clipboard.data = b"untouched"
        send = self.editor.SendScintilla

        # Snapshot document, clipboard, main caret and directed selections to
        # detect any mutation.
        def state():
            return (
                self.editor.contents(),
                self.clipboard.data,
                send(S.SCI_GETCURRENTPOS),
                send(S.SCI_GETMAINSELECTION),
                tuple(
                    (
                        send(S.SCI_GETSELECTIONNANCHOR, i),
                        send(S.SCI_GETSELECTIONNCARET, i),
                    )
                    for i in range(send(S.SCI_GETSELECTIONS))
                ),
            )

        for ranges in ([(5, 5)], [(0, 2), (5, 7)]):
            self.document(data, ranges)
            expected = state()
            for key in (Key.Key_Left, Key.Key_Right, Key.Key_Up, Key.Key_Down):
                for mods in (
                    NO_MODIFIER,
                    Mod.ShiftModifier,
                    Mod.KeypadModifier,
                    cast(
                        ModifierFlags, Mod.ShiftModifier | Mod.KeypadModifier
                    ),
                    Mod.ControlModifier,
                ):
                    with self.subTest(key=key, mods=mods, ranges=ranges):
                        self.key(key, mods)
                        self.assertEqual(state(), expected)
                        event = QtGui.QKeyEvent(
                            QtCore.QEvent.Type.KeyPress, key, mods, "", True
                        )
                        _ = self.app.sendEvent(self.editor, event)
                        self.app.processEvents()
                        self.assertEqual(state(), expected)

        # Re-enabling restores ordinary arrows, Shift-selection and repeat.
        self.window.shortcut_toggle.click()
        for key, position in (
            (Key.Key_Left, 4),
            (Key.Key_Right, 6),
            (Key.Key_Up, 1),
            (Key.Key_Down, 9),
        ):
            self.document(b"abc\ndef\nghi", [(5, 5)])
            _ = send(S.SCI_CHOOSECARETX)
            self.key(key)
            self.assertEqual(send(S.SCI_GETCURRENTPOS), position)
            self.document(b"abc\ndef\nghi", [(5, 5)])
            _ = send(S.SCI_CHOOSECARETX)
            self.key(key, Mod.ShiftModifier)
            self.assertEqual(
                self.editor.ranges(), [(min(5, position), max(5, position))]
            )
            self.document(b"abc\ndef\nghi", [(5, 5)])
            _ = send(S.SCI_CHOOSECARETX)
            event = QtGui.QKeyEvent(
                QtCore.QEvent.Type.KeyPress, key, NO_MODIFIER, "", True
            )
            _ = self.app.sendEvent(self.editor, event)
            self.assertEqual(send(S.SCI_GETCURRENTPOS), position)

    # Deliver physical keypad aliases and ordinary digit events to distinguish
    # their behavior.
    def test_keypad_native_aliases_blocked_without_disabling_regular_digits(
        self,
    ) -> None:
        """Verify keypad native aliases blocked without disabling regular
        digits.
        """
        self.document(b"abc\ndef\nghi", [(5, 5)])
        self.clipboard.data = b"untouched"
        self.window.shortcut_toggle.click()
        send = self.editor.SendScintilla

        # Construct extended native metadata for a synthetic Qt event and
        # deliver it to the editor.
        def post(
            fields: tuple[int, ModifierFlags, int, int, str],
            *,
            repeat: bool = False,
        ) -> None:
            """Deliver a synthetic extended Qt key event with native codes."""
            key, mods, scan, sym, value = fields
            event = QtGui.QKeyEvent(
                QtCore.QEvent.Type.KeyPress,
                key,
                mods,
                scan,
                sym,
                0,
                value,
                repeat,
            )
            _ = self.app.sendEvent(self.editor, event)
            self.app.processEvents()

        # Simulate the actual extended QKeyEvent fields passed by XCB/Wayland
        # while running real editor widgets using the offscreen backend.
        with patch.object(
            QtGui.QGuiApplication, "platformName", return_value="wayland"
        ):
            for digit, arrow, digit_sym, arrow_sym, scan in (
                (2, Key.Key_Down, 0xFFB2, 0xFF99, 88),
                (4, Key.Key_Left, 0xFFB4, 0xFF96, 83),
                (6, Key.Key_Right, 0xFFB6, 0xFF98, 85),
                (8, Key.Key_Up, 0xFFB8, 0xFF97, 80),
            ):
                key = Key(ord(str(digit)))
                for repeat in (False, True):
                    for args in (
                        (key, Mod.KeypadModifier, 0, 0, str(digit)),
                        (key, NO_MODIFIER, scan, digit_sym, str(digit)),
                        (key, NO_MODIFIER, scan, 0, str(digit)),
                        (Key.Key_unknown, NO_MODIFIER, scan, arrow_sym, ""),
                        (arrow, Mod.KeypadModifier, scan, arrow_sym, ""),
                        (arrow, Mod.ShiftModifier, scan, arrow_sym, ""),
                    ):
                        with self.subTest(
                            digit=digit, args=args, repeat=repeat
                        ):
                            post(args, repeat=repeat)
                            self.assertEqual(
                                self.editor.contents(), b"abc\ndef\nghi"
                            )
                            self.assertEqual(send(S.SCI_GETCURRENTPOS), 5)
                            self.assertEqual(
                                self.editor.raw_ranges(), [(5, 5)]
                            )
                            self.assertEqual(self.clipboard.data, b"untouched")
            # Distinguish keypad navigation from normal dedicated Home.
            post((Key.Key_Home, NO_MODIFIER, 79, 0xFF95, ""))
            self.assertEqual(send(S.SCI_GETCURRENTPOS), 5)
            post((Key.Key_Home, NO_MODIFIER, 110, 0xFF50, ""))
            self.assertEqual(send(S.SCI_GETCURRENTPOS), 4)
            # Top-row digits continue to type even when shortcuts are off.
            for digit in (2, 4, 6, 8):
                post(
                    (
                        Key(ord(str(digit))),
                        NO_MODIFIER,
                        digit + 9,
                        ord(str(digit)),
                        str(digit),
                    ),
                )
            self.assertEqual(self.editor.contents(), b"abc\n2468def\nghi")
            # Restore keypad input in enabled mode.
            self.window.shortcut_toggle.click()
            post((Key.Key_2, Mod.KeypadModifier, 88, 0xFFB2, "2"))
            self.assertEqual(self.editor.contents(), b"abc\n24682def\nghi")
            post((Key.Key_Left, Mod.KeypadModifier, 83, 0xFF96, ""))
            self.assertEqual(send(S.SCI_GETCURRENTPOS), 8)

    # Challenge Win32 native keypad values independently of Qt's modifier
    # flag, and verify that these same integers have no effect elsewhere.
    def test_windows_keypad_virtual_keys(self) -> None:
        """Block Windows keypad aliases without blocking top-row digits."""
        self.document(b"abc", [(1, 1)])
        self.clipboard.data = b"untouched"
        self.window.shortcut_toggle.click()
        for digit, virtual in ((2, 0x62), (4, 0x64), (6, 0x66), (8, 0x68)):
            key = Key(ord(str(digit)))
            for mods in (NO_MODIFIER, Mod.KeypadModifier):
                for repeat in (False, True):
                    with (
                        self.subTest(digit=digit, mods=mods, repeat=repeat),
                        patch.object(
                            QtGui.QGuiApplication, "platformName",
                            return_value="windows",
                        ),
                    ):
                        event = QtGui.QKeyEvent(
                            QtCore.QEvent.Type.KeyPress, key, mods,
                            0, virtual, 0, str(digit), repeat,
                        )
                        _ = self.app.sendEvent(self.editor, event)
                        self.assertEqual(self.editor.contents(), b"abc")
                        self.assertEqual(self.editor.raw_ranges(), [(1, 1)])
                        self.assertEqual(self.clipboard.data, b"untouched")
            # A native Windows top-row virtual key is the ASCII digit.
            with patch.object(
                QtGui.QGuiApplication, "platformName", return_value="windows",
            ):
                event = QtGui.QKeyEvent(
                    QtCore.QEvent.Type.KeyPress, key, NO_MODIFIER,
                    0, ord(str(digit)), 0, str(digit),
                )
                _ = self.app.sendEvent(self.editor, event)
                self.assertEqual(
                    self.editor.contents(), f"a{digit}bc".encode()
                )
                self.document(b"abc", [(1, 1)])
        # Do not interpret Win32 virtual keys on the offscreen/Linux backend.
        with patch.object(
            QtGui.QGuiApplication, "platformName", return_value="offscreen",
        ):
            event = QtGui.QKeyEvent(
                QtCore.QEvent.Type.KeyPress, Key.Key_2, NO_MODIFIER,
                0, 0x62, 0, "2",
            )
            _ = self.app.sendEvent(self.editor, event)
        self.assertEqual(self.editor.contents(), b"a2bc")
        self.window.shortcut_toggle.click()
        with patch.object(
            QtGui.QGuiApplication, "platformName", return_value="windows",
        ):
            event = QtGui.QKeyEvent(
                QtCore.QEvent.Type.KeyPress, Key.Key_4, NO_MODIFIER,
                0, 0x64, 0, "4",
            )
            _ = self.app.sendEvent(self.editor, event)
        self.assertEqual(self.editor.contents(), b"a24bc")

    # Hold a GUI arrow button to verify movement repeat bypasses only the
    # keyboard toggle.
    def test_arrow_button_repeats_with_shortcuts_off(self) -> None:
        """Verify arrow button repeats with shortcuts off."""
        self.document(b"abcdefgh", [(8, 8)])
        self.window.shortcut_toggle.click()
        button = self.window.arrow_buttons["left"]
        self.hold_repeat_button(button)
        self.assertLessEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 6)
        self.assertEqual(self.editor.contents(), b"abcdefgh")

    # Exercise every allowed command binding through actual keyboard events.
    def test_all_nine_shortcuts(self) -> None:
        """Verify all nine shortcuts."""
        for name, _, key, mods, _ in ACTIONS:
            if key is None:
                continue
            self.assertIsNotNone(mods)
            if mods is None:
                raise AssertionError(
                    "A keyboard action requires modifier flags"
                )
            with self.subTest(name=name):
                self.document(b"abcdef", [(2, 4)])
                self.clipboard.data = b"X"
                self.key(key, mods)
                expected: dict[str, tuple[bytes, bytes, list[Range]]] = {
                    "cut": (b"abef", b"cd", []),
                    "copy": (b"abcdef", b"cd", [(2, 4)]),
                    "paste": (b"abXef", b"X", []),
                    "delete_selected": (b"abef", b"X", []),
                    "backspace": (b"abcef", b"X", [(2, 3)]),
                    "select_all": (b"abcdef", b"X", [(0, 6)]),
                    "invert_selection": (b"abcdef", b"X", [(0, 2), (4, 6)]),
                    "swap_clipboard": (b"X", b"abcdef", []),
                    "swap_selected": (b"abXef", b"cd", []),
                }
                self.assertEqual(
                    (
                        self.editor.contents(),
                        self.clipboard.data,
                        self.editor.ranges(),
                    ),
                    expected[name],
                )

    # Verify the disabled mode consumes all command bindings, including
    # repeated deletion.
    def test_toggle_blocks_every_command_shortcut_and_backspace(self) -> None:
        """Verify toggle blocks every command shortcut and backspace."""
        self.document(b"abcdef", [(2, 4)])
        self.clipboard.data = b"keep"
        MOUSE_CLICK(self.window.shortcut_toggle, Qt.MouseButton.LeftButton)
        self.app.processEvents()
        self.assertFalse(self.window.shortcut_toggle.isChecked())
        self.assertFalse(self.editor.shortcuts_enabled)
        self.assertEqual(self.window.shortcut_toggle.text(), "Shortcuts: Off")
        for name, _, key, mods, _ in ACTIONS:
            if key is None:
                continue
            self.assertIsNotNone(mods)
            if mods is None:
                raise AssertionError(
                    "A keyboard action requires modifier flags"
                )
            with self.subTest(shortcut=name):
                self.key(key, mods)
                self.assertEqual(self.editor.contents(), b"abcdef")
                self.assertEqual(self.clipboard.data, b"keep")
                self.assertEqual(self.editor.ranges(), [(2, 4)])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcdef")
        self.assertEqual(self.editor.ranges(), [(2, 4)])
        self.assertEqual(self.clipboard.data, b"keep")
        self.repeat_key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcdef")
        MOUSE_CLICK(self.window.shortcut_toggle, Qt.MouseButton.LeftButton)
        self.assertTrue(self.editor.shortcuts_enabled)
        self.assertEqual(self.window.shortcut_toggle.text(), "Shortcuts: On")
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcef")
        self.assertEqual(self.editor.ranges(), [(2, 3)])
        self.key(Key.Key_C, Mod.ControlModifier)
        self.assertEqual(self.clipboard.data, b"c")

    # Check mouse actions are still available while their keyboard equivalents
    # are disabled.
    def test_toggle_off_keeps_all_toolbar_commands_available(self) -> None:
        """Verify toggle off keeps all toolbar commands available."""
        self.window.shortcut_toggle.click()
        self.assertFalse(self.editor.shortcuts_enabled)
        expected: dict[str, tuple[bytes, bytes, list[Range]]] = {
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
                MOUSE_CLICK(
                    self.window.buttons[name], Qt.MouseButton.LeftButton
                )
                self.app.processEvents()
                self.assertEqual(
                    (
                        self.editor.contents(),
                        self.clipboard.data,
                        self.editor.ranges(),
                    ),
                    expected[name],
                )
                self.assertFalse(self.editor.shortcuts_enabled)

    # Verify basic typing and permitted navigation survive disabling command
    # shortcuts.
    def test_toggle_off_keeps_ordinary_typing_and_home_end(self) -> None:
        """Verify toggle off keeps ordinary typing and home end."""
        self.document(b"")
        self.window.shortcut_toggle.click()
        KEY_CLICKS(self.editor, "abc")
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

    # Check toggle state is per new window rather than stored across sessions.
    def test_new_window_defaults_to_shortcuts_enabled(self) -> None:
        """Verify new window defaults to shortcuts enabled."""
        self.window.shortcut_toggle.click()
        self.assertFalse(self.editor.shortcuts_enabled)
        other = Scratchpad(self.clipboard.transfer)
        try:
            self.assertTrue(other.editor.shortcuts_enabled)
            self.assertTrue(other.shortcut_toggle.isChecked())
        finally:
            _ = other.close()
            other.deleteLater()

    # Exercise unapproved keyboard commands and check their attempted edits are
    # blocked.
    def test_disallowed_shortcuts(self) -> None:
        """Verify disallowed shortcuts."""
        self.document(b"abc", [(0, 3)])
        self.clipboard.data = b"keep"
        allowed = {
            (key, enum_value(mods))
            for _, _, key, mods, _ in ACTIONS
            if key is not None and mods is not None
        }
        for mod in (
            Mod.ControlModifier,
            cast(ModifierFlags, Mod.ControlModifier | Mod.ShiftModifier),
        ):
            for key in range(ord("A"), ord("Z") + 1):
                if (key, enum_value(mod)) in allowed:
                    continue
                self.key(Key(key), mod)
                self.assertEqual(self.editor.contents(), b"abc")
                self.assertEqual(self.editor.ranges(), [(0, 3)])
                self.assertEqual(self.clipboard.data, b"keep")
        for key, mods in (
            (Key.Key_Insert, Mod.ShiftModifier),
            (Key.Key_Delete, Mod.ShiftModifier),
            (Key.Key_Delete, Mod.ControlModifier),
            (Key.Key_Delete, Mod.AltModifier),
            (Key.Key_Insert, Mod.ControlModifier),
            (Key.Key_F1, NO_MODIFIER),
            (Key.Key_F5, NO_MODIFIER),
            (Key.Key_Left, Mod.ControlModifier),
            (Key.Key_Return, Mod.ControlModifier),
            (Key.Key_Tab, Mod.ControlModifier),
            (Key.Key_Backtab, Mod.ShiftModifier),
            (Key.Key_Menu, NO_MODIFIER),
        ):
            self.key(key, mods)
            self.assertEqual(self.editor.contents(), b"abc")
            self.assertEqual(self.editor.ranges(), [(0, 3)])
            self.assertEqual(self.clipboard.data, b"keep")
        self.assertTrue(self.window.isVisible())
