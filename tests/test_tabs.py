# Native tab lifecycle, independent state and reentrant clipboard tests.

"""Native tab lifecycle, editor isolation and window-wide keyboard policy."""

from typing import cast
from unittest.mock import patch

from scratchpad import (
    Event,
    Key,
    Mod,
    Qt,
    QtCore,
    QtWidgets,
    S,
    Scratchpad,
    sip,
)
from scratchpad_keys import ModifierFlags
from scratchpad_qt import NO_FOCUS, NO_MODIFIER
from tests.widget_fixture import (
    KEY_CLICK,
    KEY_CLICKS,
    MOUSE_CLICK,
    MOUSE_CLICK_AT,
    WidgetTestCase,
)


class TabTests(WidgetTestCase):
    """Exercise actual Qt tabs and independent QScintilla documents."""

    # Use a native mouse event on the tab bar to test the same page-switch path
    # as a user.
    def _click_tab(self, index: int) -> None:
        """Select a tab through its native mouse hit target."""
        tab_bar = self.window.tabs.tabBar()
        if tab_bar is None:
            self.fail("Qt tab bar is unavailable")
        MOUSE_CLICK_AT(
            tab_bar,
            Qt.MouseButton.LeftButton,
            NO_MODIFIER,
            tab_bar.tabRect(index).center(),
        )
        self.app.processEvents()
        self.assertEqual(self.window.tabs.currentIndex(), index)

    # Invoke the actual tab creation control rather than constructing an editor
    # directly.
    def _create_tab(self) -> None:
        """Press the actual Create Tab toolbar button."""
        MOUSE_CLICK(
            self.window.buttons["create_tab"], Qt.MouseButton.LeftButton
        )
        self.app.processEvents()

    # Invoke the actual deletion control to verify native ownership and button
    # state.
    def _delete_tab(self) -> None:
        """Press the actual Delete Tab toolbar button."""
        MOUSE_CLICK(
            self.window.buttons["delete_tab"], Qt.MouseButton.LeftButton
        )
        self.app.processEvents()

    # Verify the initial page and tab-command placement in the visible toolbar.
    def test_initial_tab_and_first_two_toolbar_buttons(self) -> None:
        """Start with one blank page and the tab buttons first in the row."""
        tabs = self.window.tabs
        create = self.window.buttons["create_tab"]
        delete = self.window.buttons["delete_tab"]
        cut = self.window.buttons["cut"]
        self.assertEqual(tabs.count(), 1)
        self.assertEqual(tabs.tabText(0), "Tab 1")
        self.assertEqual(self.editor.contents(), b"")
        self.assertTrue(create.isEnabled())
        self.assertFalse(delete.isEnabled())
        self.assertLess(create.x(), delete.x())
        self.assertLess(delete.x(), cut.x())
        self.assertEqual(create.y(), delete.y())
        self.assertEqual(delete.y(), cut.y())
        self.assertEqual(create.text(), "Create Tab")
        self.assertEqual(delete.text(), "Delete Tab")
        self.assertFalse(tabs.tabsClosable())
        self.assertFalse(tabs.isMovable())
        for button in (create, delete):
            self.assertEqual(button.focusPolicy(), NO_FOCUS)
            self.assertFalse(button.autoRepeat())

    # Clear only the active document; retain both tabs and the clipboard.
    def test_clear_tab_preserves_other_page_and_clipboard(self) -> None:
        """Clear Unicode and NUL bytes without closing or renaming a tab."""
        self.document(b"first", [(0, 2)])
        first = self.editor
        self._create_tab()
        self.document("å中🙂".encode() + b"\x00tail", [(0, 2)])
        second = self.editor
        self.clipboard.data = b"keep"
        self.window.shortcut_toggle.click()
        for _attempt in range(2):
            MOUSE_CLICK(
                self.window.buttons["clear_tab"], Qt.MouseButton.LeftButton
            )
            self.assertIs(self.editor, second)
            self.assertEqual(second.contents(), b"")
            self.assertEqual(second.raw_ranges(), [(0, 0)])
            self.assertFalse(second.SendScintilla(S.SCI_CANUNDO))
            self.assertEqual(self.window.tabs.count(), 2)
            self.assertEqual(self.window.tabs.tabText(1), "Tab 2")
            self.assertEqual(first.contents(), b"first")
            self.assertEqual(first.ranges(), [(0, 2)])
            self.assertEqual(self.clipboard.data, b"keep")
            self.assertFalse(second.shortcuts_enabled)

    # Native dialog runs its own event loop; schedule acceptance like a user.
    def test_rename_button_opens_native_dialog(self) -> None:
        """Rename through the real Qt dialog with shortcuts disabled."""
        self.document(b"keep", [(1, 3)])
        original = self.editor
        self.clipboard.data = b"clipboard"
        self.window.shortcut_toggle.click()
        dialogs: list[QtWidgets.QInputDialog] = []

        # Complete the real modal dialog instead of replacing it with a mock.
        def accept_dialog() -> None:
            """Enter a literal Unicode name and accept the dialog."""
            dialog = cast(object, self.app.activeModalWidget())
            if isinstance(dialog, QtWidgets.QInputDialog):
                dialogs.append(dialog)
                dialog.setTextValue("  Notes & å中  ")
                dialog.accept()

        QtCore.QTimer.singleShot(0, accept_dialog)
        MOUSE_CLICK(
            self.window.buttons["rename_tab"], Qt.MouseButton.LeftButton
        )
        self.assertEqual(len(dialogs), 1)
        self.assertEqual(self.window.tabs.tabText(0), "Notes && å中")
        self.assertIs(self.editor, original)
        self.assertEqual(original.contents(), b"keep")
        self.assertEqual(original.ranges(), [(1, 3)])
        self.assertEqual(self.clipboard.data, b"clipboard")
        self.assertFalse(original.shortcuts_enabled)

    # Invalid or canceled names must not change membership or titles.
    def test_rename_rejects_blank_duplicate_control_and_cancel(self) -> None:
        """Reject invalid proposed titles; cancellation does not warn."""
        self._create_tab()
        original = self.editor
        for title, accepted, warn in (
            ("  ", True, True), ("Tab 1", True, True),
            ("bad\nname", True, True), ("new", False, False),
        ):
            with (
                self.subTest(title=title, accepted=accepted),
                patch.object(
                    QtWidgets.QInputDialog, "getText",
                    return_value=(title, accepted),
                ),
                patch.object(QtWidgets.QMessageBox, "warning") as warning,
            ):
                self.assertFalse(self.action("rename_tab"))
                self.assertEqual(warning.called, warn)
                self.assertIs(self.editor, original)
                self.assertEqual(self.window.tabs.tabText(1), "Tab 2")
                self.assertEqual(self.window.tabs.tabText(0), "Tab 1")

    # A user-defined future default name must not collide at creation.
    def test_create_tab_skips_renamed_default_name(self) -> None:
        """Skip occupied generated names; preserve monotonic tab numbering."""
        with patch.object(
            QtWidgets.QInputDialog, "getText", return_value=("Tab 2", True)
        ):
            self.assertTrue(self.action("rename_tab"))
        self._create_tab()
        self.assertEqual(self.window.tabs.tabText(0), "Tab 2")
        self.assertEqual(self.window.tabs.tabText(1), "Tab 3")
        self._create_tab()
        self.assertEqual(self.window.tabs.tabText(2), "Tab 4")

    # A nested dialog callback must not redirect the rename to another tab.
    def test_rename_aborts_if_dialog_switches_origin(self) -> None:
        """Do not apply a stale title to any page after a tab switch."""
        self._create_tab()

        # Simulate a native event selecting another tab while the dialog runs.
        def switch_tab(*_args: object, **_kwargs: object) -> tuple[str, bool]:
            """Return a title after switching away from the original page."""
            self.window.tabs.setCurrentIndex(0)
            return "wrong tab", True

        with patch.object(
            QtWidgets.QInputDialog, "getText", side_effect=switch_tab
        ):
            self.assertFalse(self.action("rename_tab"))
        self.assertEqual(self.window.tabs.currentIndex(), 0)
        self.assertEqual(self.window.tabs.tabText(0), "Tab 1")
        self.assertEqual(self.window.tabs.tabText(1), "Tab 2")

    # Renaming to text containing '&' must not enable Alt-key tab activation.
    def test_renamed_ampersand_is_not_a_tab_mnemonic(self) -> None:
        """Qt displays an escaped ampersand literally, without a shortcut."""
        with patch.object(
            QtWidgets.QInputDialog, "getText", return_value=("&Notes", True)
        ):
            self.assertTrue(self.action("rename_tab"))
        self.assertEqual(self.window.tabs.tabText(0), "&&Notes")
        # Reopening the dialog shows the literal name, not Qt's escape.
        with patch.object(
            QtWidgets.QInputDialog, "getText", return_value=("", False)
        ) as prompt:
            self.assertFalse(self.action("rename_tab"))
            self.assertEqual(prompt.call_args.kwargs["text"], "&Notes")
        self._create_tab()
        for _enabled in range(2):
            self.key(Key.Key_N, Mod.AltModifier)
            self.assertEqual(self.window.tabs.currentIndex(), 1)
            self.window.shortcut_toggle.click()

    # Switch among actual pages and check each native selection and document
    # snapshot.
    def test_create_and_switch_preserve_independent_native_state(self) -> None:
        """Each page retains its text, directed selections and main caret."""
        self.document(b"abcdef", [(1, 3), (4, 5)])
        first = self.editor
        send = first.SendScintilla
        # Reverse the first selection and make it the main selection.
        _ = send(S.SCI_SETSELECTIONNANCHOR, 0, 3)
        _ = send(S.SCI_SETSELECTIONNCARET, 0, 1)
        _ = send(S.SCI_SETMAINSELECTION, 0)
        self.clipboard.data = b"keep"
        self._create_tab()
        second = self.editor
        self.assertIsNot(first, second)
        self.assertEqual(self.window.tabs.count(), 2)
        self.assertEqual(self.window.tabs.tabText(1), "Tab 2")
        self.assertEqual(second.contents(), b"")
        self.assertEqual(second.raw_ranges(), [(0, 0)])
        self.assertEqual(self.clipboard.data, b"keep")
        self.assertTrue(second.hasFocus())
        self.assertFalse(self.window.buttons["cut"].isEnabled())

        KEY_CLICKS(second, "xyz")
        self._click_tab(0)
        self.assertIs(self.editor, first)
        self.assertTrue(first.hasFocus())
        self.assertEqual(first.contents(), b"abcdef")
        self.assertEqual(first.ranges(), [(1, 3), (4, 5)])
        self.assertEqual(send(S.SCI_GETSELECTIONNANCHOR, 0), 3)
        self.assertEqual(send(S.SCI_GETSELECTIONNCARET, 0), 1)
        self.assertEqual(send(S.SCI_GETMAINSELECTION), 0)
        self.assertTrue(self.window.buttons["cut"].isEnabled())
        self._click_tab(1)
        self.assertEqual(self.editor.contents(), b"xyz")
        self.assertFalse(self.window.buttons["cut"].isEnabled())

    # Exercise native removal plus deferred deletion without disposing
    # unrelated pages.
    def test_delete_tab_discards_only_active_page_and_frees_it(self) -> None:
        """Remove a middle tab, activate its right neighbor, and free it."""
        self.document(b"first")
        first = self.editor
        self._create_tab()
        self.document(b"discard")
        removed = self.editor
        self._create_tab()
        self.document(b"third", [(0, 1)])
        third = self.editor
        self.clipboard.data = b"unchanged"
        self._click_tab(1)
        self._delete_tab()
        self.assertEqual(self.window.tabs.count(), 2)
        self.assertIs(self.editor, third)
        self.assertTrue(third.hasFocus())
        self.assertEqual(self.window.tabs.tabText(1), "Tab 3")
        self.assertEqual(third.contents(), b"third")
        self.assertEqual(third.ranges(), [(0, 1)])
        self.assertEqual(first.contents(), b"first")
        self.assertEqual(self.clipboard.data, b"unchanged")
        QtCore.QCoreApplication.sendPostedEvents(None, Event.DeferredDelete)
        self.assertTrue(sip.isdeleted(removed))
        self._create_tab()
        self.assertEqual(self.window.tabs.tabText(2), "Tab 4")
        self.assertEqual(self.editor.contents(), b"")

    # Verify the only remaining native page cannot be discarded by the toolbar
    # or dispatcher.
    def test_delete_last_tab_is_rejected_without_data_loss(self) -> None:
        """Do not discard the final page or close the window."""
        self.document(b"keep this", [(0, 4)])
        original = self.editor
        self.assertFalse(self.window.perform("delete_tab"))
        self._delete_tab()
        self.assertIs(self.editor, original)
        self.assertEqual(self.editor.contents(), b"keep this")
        self.assertEqual(self.editor.ranges(), [(0, 4)])
        self._create_tab()
        self._delete_tab()
        self.assertIs(self.editor, original)
        self.assertEqual(self.window.tabs.count(), 1)
        self.assertFalse(self.window.buttons["delete_tab"].isEnabled())

    # Check global clipboard access leaves inactive native documents unchanged.
    def test_clipboard_commands_apply_only_to_current_tab(self) -> None:
        """Share the clipboard, never the document or selection state."""
        self.document(b"alpha", [(0, 5)])
        first = self.editor
        self._create_tab()
        self.document(b"beta", [(0, 4)])
        second = self.editor
        self.assertTrue(self.action("copy"))
        self.assertEqual(self.clipboard.data, b"beta")
        self.assertEqual(first.contents(), b"alpha")
        self._click_tab(0)
        self.assertTrue(self.action("swap_selected"))
        self.assertEqual(first.contents(), b"beta")
        self.assertEqual(self.clipboard.data, b"alpha")
        self.assertEqual(second.contents(), b"beta")
        self._click_tab(1)
        self.assertTrue(self.action("swap_clipboard"))
        self.assertEqual(second.contents(), b"alpha")
        self.assertEqual(self.clipboard.data, b"beta")
        self.assertEqual(first.contents(), b"beta")
        self.editor.set_ranges([(1, 3)])
        self.assertTrue(self.action("cut"))
        self.assertEqual(second.contents(), b"aha")
        self.assertEqual(self.clipboard.data, b"lp")
        self.assertEqual(first.contents(), b"beta")

    # Inject a tab switch during clipboard writes to protect the wrong document
    # from removal.
    def test_clipboard_write_tab_switch_never_redirects_edits(self) -> None:
        """Abort cut and both swaps rather than edit a different tab."""
        self.document(b"first", [(1, 4)])
        first = self.editor
        self._create_tab()
        self.document(b"second", [(0, 3)])
        second = self.editor
        native_write = self.clipboard.write

        # Model a reentrant clipboard backend that activates a different page
        # mid-command.
        def write_and_switch(data: bytes) -> bool:
            """Simulate a clipboard write that changes the active tab."""
            result = native_write(data)
            self.window.tabs.setCurrentIndex(1)
            return result

        for command in ("cut", "swap_selected", "swap_clipboard"):
            with self.subTest(command=command):
                self._click_tab(0)
                self.clipboard.data = b"incoming"
                with patch.object(
                    self.clipboard, "write", side_effect=write_and_switch
                ):
                    self.assertFalse(self.action(command))
                self.assertIs(self.editor, second)
                self.assertEqual(first.contents(), b"first")
                self.assertEqual(second.contents(), b"second")
                expected = b"first" if command == "swap_clipboard" else b"irs"
                self.assertEqual(self.clipboard.data, expected)

    # Inject a page change during clipboard reads before paste or swap can
    # commit.
    def test_clipboard_read_tab_switch_never_redirects_edits(self) -> None:
        """Abort paste and swaps if clipboard read changes the active tab."""
        self.document(b"first", [(1, 4)])
        first = self.editor
        self._create_tab()
        self.document(b"second", [(0, 3)])
        second = self.editor

        # Model a clipboard read that changes the active tab before returning
        # data.
        def read_and_switch() -> bytes:
            """Simulate a clipboard read that changes the active tab."""
            self.window.tabs.setCurrentIndex(1)
            return b"incoming"

        for command in ("paste", "swap_selected", "swap_clipboard"):
            with self.subTest(command=command):
                self._click_tab(0)
                self.clipboard.data = b"keep"
                with patch.object(
                    self.clipboard, "read", side_effect=read_and_switch
                ):
                    self.assertFalse(self.action(command))
                self.assertIs(self.editor, second)
                self.assertEqual(first.contents(), b"first")
                self.assertEqual(second.contents(), b"second")
                self.assertEqual(self.clipboard.data, b"keep")

    # Verify the single toggle applies to existing and subsequently created
    # native pages.
    def test_shortcut_toggle_is_window_wide_including_new_tabs(self) -> None:
        """Both old and new pages respect one shortcut toggle."""
        self.document(b"abc", [(2, 2)])
        first = self.editor
        self.window.shortcut_toggle.click()
        self._create_tab()
        self.document(b"xyz", [(2, 2)])
        second = self.editor
        self.assertFalse(first.shortcuts_enabled)
        self.assertFalse(second.shortcuts_enabled)
        self.key(Key.Key_Left)
        self.key(Key.Key_Backspace)
        self.assertEqual(second.contents(), b"xyz")
        self.assertEqual(second.raw_ranges(), [(2, 2)])
        self._click_tab(0)
        self.key(Key.Key_Left)
        self.assertEqual(first.raw_ranges(), [(2, 2)])
        self.window.arrow_buttons["left"].click()
        self.assertEqual(first.raw_ranges(), [(1, 1)])
        self.window.shortcut_toggle.click()
        self.assertTrue(first.shortcuts_enabled)
        self.assertTrue(second.shortcuts_enabled)
        self._click_tab(1)
        self.key(Key.Key_Backspace)
        self.assertEqual(second.contents(), b"xz")
        self.assertEqual(first.contents(), b"abc")

    # Challenge Qt's built-in tab keyboard paths rather than only testing the
    # toolbar.
    def test_native_tab_shortcuts_do_not_bypass_allowlist(self) -> None:
        """Ctrl+Tab, Ctrl+T/W and Alt+digit must not manage tabs."""
        self._create_tab()
        self.document(b"abc", [(1, 1)])
        active = self.editor
        ctrl_shift = cast(
            ModifierFlags, Mod.ControlModifier | Mod.ShiftModifier
        )
        for enabled in (True, False):
            self.window.set_shortcuts_enabled(enabled)
            for key, mods in (
                (Key.Key_T, Mod.ControlModifier),
                (Key.Key_W, Mod.ControlModifier),
                (Key.Key_Tab, Mod.ControlModifier),
                (Key.Key_Tab, ctrl_shift),
                (Key.Key_1, Mod.AltModifier),
            ):
                with self.subTest(enabled=enabled, key=key, mods=mods):
                    self.key(key, mods)
                    self.assertEqual(self.window.tabs.count(), 2)
                    self.assertIs(self.editor, active)
                    self.assertEqual(active.contents(), b"abc")
                    self.assertEqual(active.raw_ranges(), [(1, 1)])
            self.assertTrue(self.window.isVisible())
        self.key(Key.Key_Tab)
        self.assertEqual(active.contents(), b"a\tbc")

    # Deliver input and state updates from an inactive page to test stale-event
    # isolation.
    def test_stale_keyboard_and_update_signals_cannot_affect_active_tab(
        self,
    ) -> None:
        """Reject a misdelivered key and use the current page for buttons."""
        self.document(b"first", [(0, 5)])
        first = self.editor
        self._create_tab()
        self.document(b"second", [(0, 0)])
        second = self.editor
        self.clipboard.data = b"keep"
        KEY_CLICK(first, Key.Key_X, Mod.ControlModifier)
        KEY_CLICKS(first, "q")
        self.app.processEvents()
        self.assertEqual(first.contents(), b"first")
        self.assertEqual(second.contents(), b"second")
        self.assertEqual(self.clipboard.data, b"keep")
        first.SCN_UPDATEUI.emit(0)
        self.assertFalse(self.window.buttons["cut"].isEnabled())
        self._click_tab(0)
        self.assertTrue(self.window.buttons["cut"].isEnabled())

    # Confirm closing a scratchpad cannot persist its pages or toggle setting.
    def test_new_window_does_not_restore_tabs_or_shortcut_state(self) -> None:
        """All tabs and the shortcut setting remain memory-only."""
        self.document(b"one")
        self._create_tab()
        self.document(b"two")
        self.window.shortcut_toggle.click()
        fresh = Scratchpad(self.clipboard.transfer)
        try:
            self.assertEqual(fresh.tabs.count(), 1)
            self.assertEqual(fresh.editor.contents(), b"")
            self.assertTrue(fresh.editor.shortcuts_enabled)
        finally:
            _ = fresh.close()
            fresh.deleteLater()
