# Native GUI zoom tests and independent witnesses for zoom evidence.
"""Exercise per-tab text sizing without adding keyboard commands."""

from dataclasses import replace
from typing import cast

import deal
from deal.introspection import Ensure

from scratchpad import Editor, Key, Mod, Qt, S
from scratchpad_qt import NO_FOCUS
from scratchpad_zoom import MAX_ZOOM, MIN_ZOOM, change_zoom
from tests.test_contracts import introspection_api, validate_result
from tests.widget_fixture import MOUSE_CLICK, WidgetTestCase


class ZoomTests(WidgetTestCase):
    """Ensure text zoom is a view-only, active-tab mouse operation."""

    # Confirm visible size changes while text and selections survive.
    def test_zoom_mouse_buttons(self) -> None:
        """One click increases/decreases native rendered size, not text."""
        data = "åbc\n中def🙂".encode() + b"\x00"
        self.document(data, [(0, 2), (5, 8)])
        self.clipboard.data = b"untouched"
        send = self.editor.SendScintilla
        # Deliberately orient the first range backwards.
        _ = send(S.SCI_SETSELECTIONNANCHOR, 0, 2)
        _ = send(S.SCI_SETSELECTIONNCARET, 0, 0)
        _ = send(S.SCI_SETMAINSELECTION, 0)
        height = send(S.SCI_TEXTHEIGHT, 0)
        for action, label, hint, expected in (
            ("zoom_in", "+", "Increase", 1),
            ("zoom_out", "-", "Decrease", 0),
            ("zoom_out", "-", "Decrease", -1),
        ):
            with self.subTest(action=action, zoom=expected):
                button = self.window.buttons[action]
                self.assertEqual(button.text(), label)
                self.assertIn(hint, button.toolTip())
                self.assertIn(hint, button.accessibleName())
                self.assertEqual(button.focusPolicy(), NO_FOCUS)
                self.assertTrue(button.shortcut().isEmpty())
                self.assertTrue(button.isEnabled())
                MOUSE_CLICK(button, Qt.MouseButton.LeftButton)
                self.app.processEvents()
                self.assertEqual(send(S.SCI_GETZOOM), expected)
                actual_height = send(S.SCI_TEXTHEIGHT, 0)
                if expected == 1:
                    self.assertGreater(actual_height, height)
                elif expected == -1:
                    self.assertLess(actual_height, height)
                else:
                    self.assertEqual(actual_height, height)
                self.assertEqual(self.editor.contents(), data)
                self.assertEqual(send(S.SCI_GETSELECTIONNANCHOR, 0), 2)
                self.assertEqual(send(S.SCI_GETSELECTIONNCARET, 0), 0)
                self.assertEqual(send(S.SCI_GETMAINSELECTION), 0)
                self.assertEqual(self.editor.raw_ranges(), [(0, 2), (5, 8)])
                self.assertEqual(self.clipboard.data, b"untouched")
                self.assertTrue(self.editor.hasFocus())

    # Native view offsets are stored per page, not on the shared toolbar.
    def test_zoom_is_independent_per_tab(self) -> None:
        """New tabs start unzoomed; switching and clearing retain offsets."""
        self.document(b"first")
        first = self.editor
        self.assertTrue(self.action("zoom_in"))
        self.assertTrue(self.action("zoom_in"))
        self.assertTrue(self.action("create_tab"))
        second = self.editor
        self.document(b"second")
        self.assertEqual(second.SendScintilla(S.SCI_GETZOOM), 0)
        self.assertTrue(self.action("zoom_out"))
        self.assertEqual(first.SendScintilla(S.SCI_GETZOOM), 2)
        self.assertEqual(second.SendScintilla(S.SCI_GETZOOM), -1)
        self.window.tabs.setCurrentIndex(0)
        self.assertIs(self.editor, first)
        self.assertTrue(self.action("zoom_in"))
        self.assertEqual(first.SendScintilla(S.SCI_GETZOOM), 3)
        self.assertEqual(second.SendScintilla(S.SCI_GETZOOM), -1)
        self.assertEqual(first.contents(), b"first")
        self.assertEqual(second.contents(), b"second")
        self.assertTrue(self.action("clear_tab"))
        self.assertEqual(first.SendScintilla(S.SCI_GETZOOM), 3)
        self.assertEqual(second.contents(), b"second")
        self.assertTrue(self.action("delete_tab"))
        self.assertIs(self.editor, second)
        self.assertEqual(second.SendScintilla(S.SCI_GETZOOM), -1)

    # Ordinary punctuation is typing, never a shortcut for the new controls.
    def test_zoom_button_policy_in_both_shortcut_modes(self) -> None:
        """Mouse zoom remains available; Ctrl plus/minus is still blocked."""
        send = self.editor.SendScintilla
        for enabled in (True, False):
            with self.subTest(enabled=enabled):
                self.window.set_shortcuts_enabled(enabled)
                self.window.buttons["zoom_in"].click()
                self.assertEqual(send(S.SCI_GETZOOM), 1)
                self.key(Key.Key_Plus, Mod.ControlModifier)
                self.key(Key.Key_Minus, Mod.ControlModifier)
                self.assertEqual(send(S.SCI_GETZOOM), 1)
                self.key(Key.Key_Plus)
                self.key(Key.Key_Minus)
                self.assertEqual(send(S.SCI_GETZOOM), 1)
                self.window.buttons["zoom_out"].click()
                self.assertEqual(send(S.SCI_GETZOOM), 0)
        self.assertEqual(self.editor.contents(), b"+-+-")

    # The library saturates at its own bounds without an application loop.
    def test_zoom_stops_at_native_bounds(self) -> None:
        """Clicking at a limit reports no change and remains reversible."""
        send = self.editor.SendScintilla
        _ = send(S.SCI_SETZOOM, MAX_ZOOM - 1)
        self.assertTrue(self.action("zoom_in"))
        self.assertFalse(self.action("zoom_in"))
        self.assertEqual(send(S.SCI_GETZOOM), MAX_ZOOM)
        self.assertTrue(self.action("zoom_out"))
        _ = send(S.SCI_SETZOOM, MIN_ZOOM + 1)
        self.assertTrue(self.action("zoom_out"))
        self.assertFalse(self.action("zoom_out"))
        self.assertEqual(send(S.SCI_GETZOOM), MIN_ZOOM)
        self.assertTrue(self.action("zoom_in"))
        self.assertEqual(send(S.SCI_GETZOOM), MIN_ZOOM + 1)

    # Reject an arbitrary truthy direction instead of silently magnifying.
    def test_zoom_direction_contract(self) -> None:
        """Require an actual Boolean before a native zoom operation."""
        with self.assertRaisesRegex(deal.PreContractError, "Boolean"):
            _ = change_zoom(self.editor, cast(bool, cast(object, 1)))
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETZOOM), 0)

    # Challenge each new postcondition with an independently wrong receipt.
    def test_zoom_receipt_negative_witnesses(self) -> None:
        """All twelve output predicates reject false results."""
        self.document(b"abcd", [(1, 2), (3, 4)])
        receipt = change_zoom(self.editor, True)
        document, view = receipt.document, receipt.view
        witnesses = (
            ("zoom offset read back", replace(receipt, after=0)),
            ("zoom moves one step or stops", replace(receipt, before=-1)),
            ("zoom retains document identity", replace(
                receipt, document=replace(document, pointer=0)
            )),
            ("zoom preserves byte length", replace(
                receipt, document=replace(document, length=5)
            )),
            ("zoom preserves modified state", replace(
                receipt, document=replace(
                    document, modified=1 - document.modified
                )
            )),
            ("zoom preserves encoding", replace(
                receipt, document=replace(document, code_page=0)
            )),
            ("zoom preserves read-only state", replace(
                receipt, document=replace(document, read_only=1)
            )),
            ("zoom preserves undo policy", replace(
                receipt, document=replace(document, undo_collection=1)
            )),
            ("zoom preserves oriented ranges", replace(
                receipt, view=replace(view, selections=((2, 1),))
            )),
            ("zoom preserves main selection", replace(
                receipt, view=replace(
                    view, main_selection=1 - view.main_selection
                )
            )),
            ("zoom preserves selection mode", replace(
                receipt, view=replace(view, selection_mode=S.SC_SEL_RECTANGLE)
            )),
            ("zoom preserves base font size", replace(
                receipt, view=replace(view, base_size=view.base_size + 1)
            )),
        )
        checks = {
            check.message: check
            for check in introspection_api.get_contracts(change_zoom)
            if isinstance(check, Ensure)
        }
        _ = checks.pop("zoom reset returns zero")
        self.assertEqual(set(checks), {message for message, _ in witnesses})
        for message, invalid in witnesses:
            with self.subTest(message=message):
                validate_result(checks[message], (self.editor, True), receipt)
                with self.assertRaises(deal.PostContractError):
                    validate_result(
                        checks[message], (self.editor, True), invalid
                    )

    # A reset returns just the active page to its unchanged base font.
    def test_reset_zoom_preserves_tabs_text_and_selection(self) -> None:
        """Reset both positive and negative offsets with the mouse."""
        data = "åbc中".encode() + b"\x00"
        self.document(data, [(0, 2), (3, 4)])
        first = self.editor
        self.assertTrue(self.action("zoom_in"))
        self.assertTrue(self.action("create_tab"))
        second = self.editor
        self.document(b"second")
        self.assertTrue(self.action("zoom_out"))
        self.window.tabs.setCurrentIndex(0)
        self.clipboard.data = b"untouched"
        button = self.window.buttons["zoom_reset"]
        self.assertEqual(button.text(), "0")
        self.assertIn("Reset", button.accessibleName())
        self.assertIn("Reset", button.toolTip())
        self.assertEqual(button.focusPolicy(), NO_FOCUS)
        self.assertTrue(button.shortcut().isEmpty())
        for offset in (MAX_ZOOM, MIN_ZOOM):
            with self.subTest(offset=offset):
                _ = first.SendScintilla(S.SCI_SETZOOM, offset)
                MOUSE_CLICK(button, Qt.MouseButton.LeftButton)
                self.app.processEvents()
                self.assertEqual(first.SendScintilla(S.SCI_GETZOOM), 0)
                self.assertEqual(second.SendScintilla(S.SCI_GETZOOM), -1)
                self.assertEqual(first.contents(), data)
                self.assertEqual(first.raw_ranges(), [(0, 2), (3, 4)])
                self.assertEqual(self.clipboard.data, b"untouched")
                self.assertTrue(first.hasFocus())
        self.assertFalse(self.action("zoom_reset"))

    # The mouse button remains available even when all shortcuts are off.
    def test_reset_is_mouse_only_in_both_shortcut_modes(self) -> None:
        """Typing zero never resets zoom; a mouse click always can."""
        send = self.editor.SendScintilla
        for enabled in (True, False):
            self.window.set_shortcuts_enabled(enabled)
            self.assertTrue(self.action("zoom_in"))
            self.key(Key.Key_0, Mod.ControlModifier)
            self.key(Key.Key_0)
            self.assertEqual(send(S.SCI_GETZOOM), 1)
            self.window.buttons["zoom_reset"].click()
            self.assertEqual(send(S.SCI_GETZOOM), 0)
        self.assertEqual(self.editor.contents(), b"00")

    # Independently exercise reset-mode validation and the new postcondition.
    def test_reset_contract_negative_witnesses(self) -> None:
        """Reject a non-Boolean mode and a nonzero reset receipt."""
        with self.assertRaisesRegex(deal.PreContractError, "reset mode"):
            _ = change_zoom(self.editor, False, cast(bool, cast(object, 1)))
        _ = change_zoom(self.editor, True)
        receipt = change_zoom(self.editor, False, True)
        check = next(
            item for item in introspection_api.get_contracts(change_zoom)
            if isinstance(item, Ensure)
            and item.message == "zoom reset returns zero"
        )
        args = (self.editor, False, True)
        validate_result(check, args, receipt)
        with self.assertRaises(deal.PostContractError):
            validate_result(check, args, replace(receipt, after=1))

    # Directly challenge the newly attached constructor default invariant.
    def test_default_zoom_contract(self) -> None:
        """Initial native zoom must be zero, not the last visible tab's."""
        check = next(
            contract
            for contract in introspection_api.get_contracts(Editor.__init__)
            if isinstance(contract, Ensure)
            and contract.message == "new tab is unzoomed"
        )
        args = (self.editor, self.window.perform, self.window.tabs)
        validate_result(check, args, None)
        self.assertTrue(self.action("zoom_in"))
        with self.assertRaises(deal.PostContractError):
            validate_result(check, args, None)
