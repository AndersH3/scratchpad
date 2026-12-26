# Native character deletion, boundary and selection-preservation tests.

"""Native byte deletion and selection-preservation regressions."""

from scratchpad import (
    Key,
    Qt,
    S,
    merge_ranges,
)
from tests.widget_fixture import (
    MOUSE_CLICK,
    WidgetTestCase,
)


class DeletionTests(WidgetTestCase):
    """Exercise the real Scintilla editor for this feature group."""

    # Ensure removal of selected bytes does not implicitly cut them to the
    # clipboard.
    def test_delete_selected_button_does_not_touch_clipboard(self) -> None:
        """Verify delete selected button does not touch clipboard."""
        self.document(b"one two three", [(0, 4), (7, 13)])
        self.clipboard.data = b"keep"
        self.window.buttons["delete_selected"].click()
        self.assertEqual(self.editor.contents(), b"two")
        self.assertEqual(self.clipboard.data, b"keep")
        self.assertEqual(self.editor.ranges(), [])
        self.assertFalse(self.window.buttons["delete_selected"].isEnabled())

    # Check that the delete-selected action cannot erase an unselected
    # character.
    def test_delete_without_selection_is_noop(self) -> None:
        """Verify delete without selection is noop."""
        self.document(b"abc")
        self.editor.set_ranges([(1, 1)])
        self.clipboard.data = b"keep"
        self.assertFalse(self.action("delete_selected"))
        self.key(Key.Key_Delete)
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.clipboard.data, b"keep")
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 1)

    # Exercise the independent GUI backward-delete path while keyboard commands
    # are off.
    def test_backspace_button_works_with_shortcuts_disabled(self) -> None:
        """Verify backspace button works with shortcuts disabled."""
        self.document("å中🙂 xy".encode(), [(0, 2), (5, 9)])
        self.clipboard.data = b"keep"
        self.window.shortcut_toggle.click()
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), "å中🙂 xy".encode())
        button = self.window.buttons["backspace"]
        self.assertTrue(button.isEnabled())
        MOUSE_CLICK(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), "å中 xy".encode())
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        self.assertEqual(self.clipboard.data, b"keep")
        MOUSE_CLICK(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), "å xy".encode())
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        MOUSE_CLICK(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), b" xy")
        self.assertEqual(self.editor.ranges(), [])
        self.assertFalse(self.action("backspace"))
        MOUSE_CLICK(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), b" xy")
        self.assertFalse(self.editor.shortcuts_enabled)

    # Hold the mouse button and check repeated operations despite the keyboard
    # toggle.
    def test_backspace_button_repeat_when_shortcuts_disabled(self) -> None:
        """Verify backspace button repeat when shortcuts disabled."""
        self.document(b"abcdefgh", [(0, 2), (4, 8)])
        self.window.shortcut_toggle.click()
        button = self.window.buttons["backspace"]
        self.assertTrue(button.autoRepeat())
        self.hold_repeat_button(button)
        self.assertLessEqual(self.editor.length(), 6)
        self.assertTrue(self.editor.contents().startswith(b"ab"))
        self.assertEqual(self.editor.ranges()[0], (0, 2))

    # Deliver repeated native key events while verifying one character removal
    # per event.
    def test_backspace_keyboard_repeat_when_shortcuts_enabled(self) -> None:
        """Verify backspace keyboard repeat when shortcuts enabled."""
        self.document(b"abcdefgh", [(0, 2), (4, 7)])
        self.repeat_key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcdefh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 6)])

    # Remove a character at the main caret without deleting a disconnected
    # selection.
    def test_backspace_preserves_other_selected_characters(self) -> None:
        """Verify backspace preserves other selected characters."""
        self.document(b"abcdefgh", [(0, 2), (4, 7)])
        self.clipboard.data = b"keep"
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcdefh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 6)])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcdeh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 5)])
        self.assertEqual(self.clipboard.data, b"keep")

    # Verify translated selection endpoints and main index after backward
    # deletion.
    def test_backspace_reverse_selection_preserves_direction_and_main(
        self,
    ) -> None:
        """Verify backspace reverse selection preserves direction and main."""
        self.document(b"abcdefgh")
        send = self.editor.SendScintilla
        _ = send(S.SCI_SETSELECTION, 2, 0)
        _ = send(S.SCI_ADDSELECTION, 4, 7)
        _ = send(S.SCI_SETMAINSELECTION, 1)
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcefgh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (3, 6)])
        self.assertEqual(send(S.SCI_GETMAINSELECTION), 1)
        self.assertEqual(send(S.SCI_GETSELECTIONNCARET, 1), 3)
        self.assertEqual(send(S.SCI_GETSELECTIONNANCHOR, 1), 6)

    # Check an empty primary caret does not cause deletion of a different
    # selected interval.
    def test_backspace_at_empty_main_caret_preserves_other_range(self) -> None:
        """Verify backspace at empty main caret preserves other range."""
        self.document(b"abcdefgh", [(0, 2), (6, 6)])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abcdegh")
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 5)

    # Use multibyte text to verify removal follows native Unicode boundaries.
    def test_backspace_unicode_removes_one_complete_codepoint(self) -> None:
        """Verify backspace unicode removes one complete codepoint."""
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

    # Exercise the left document boundary without shifting remaining selection
    # state.
    def test_backspace_at_document_start_is_noop(self) -> None:
        """Verify backspace at document start is noop."""
        self.document(b"abc", [(1, 3), (0, 0)])
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.editor.ranges(), [(1, 3)])
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 0)

    # Enumerate small selections to check backwards deletion and native
    # endpoint translation.
    def test_backspace_exhaustive_selection_preservation(self) -> None:
        """Verify backspace exhaustive selection preservation."""
        data = b"abcdefgh"
        send = self.editor.SendScintilla
        for mask in range(256):
            ranges = merge_ranges(
                (i, i + 1) for i in range(8) if mask & (1 << i)
            )
            for main in range(max(1, len(ranges))):
                self.document(data, ranges)
                _ = send(S.SCI_SETMAINSELECTION, main)
                end = send(S.SCI_GETCURRENTPOS)
                deleted = end - 1 if end else None
                self.key(Key.Key_Backspace)
                expected = (
                    data[:deleted] + data[deleted + 1:]
                    if deleted is not None
                    else data
                )
                expected_selected = merge_ranges(
                    (
                        i - int(deleted is not None and i > deleted),
                        i + 1 - int(deleted is not None and i > deleted),
                    )
                    for i in range(8)
                    if mask & (1 << i) and i != deleted
                )
                self.assertEqual(
                    self.editor.contents(), expected, (mask, main)
                )
                self.assertEqual(
                    self.editor.ranges(), expected_selected, (mask, main)
                )

    # Check forward deletion acts on one adjacent character without cutting
    # selected data.
    def test_delete_forward_button_preserves_selected_text_and_clipboard(
        self,
    ) -> None:
        """Delete Forward preserves selected text and the clipboard."""
        self.document(b"abcdefgh", [(0, 2), (4, 6)])
        self.clipboard.data = b"keep"
        self.window.shortcut_toggle.click()
        button = self.window.buttons["delete_forward"]
        self.assertTrue(button.isEnabled())
        MOUSE_CLICK(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), b"abcdefh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 6)])
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 6)
        MOUSE_CLICK(button, Qt.MouseButton.LeftButton)
        self.assertEqual(self.editor.contents(), b"abcdef")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 6)])
        self.assertFalse(self.action("delete_forward"))
        self.assertEqual(self.clipboard.data, b"keep")
        self.assertFalse(self.editor.shortcuts_enabled)

    # Verify reverse selection orientation and main caret survive a forward
    # edit.
    def test_delete_forward_reverse_selection_preserves_direction(
        self,
    ) -> None:
        """Verify delete forward reverse selection preserves direction."""
        self.document(b"abcdefgh")
        send = self.editor.SendScintilla
        _ = send(S.SCI_SETSELECTION, 2, 0)
        _ = send(S.SCI_ADDSELECTION, 4, 7)
        _ = send(S.SCI_SETMAINSELECTION, 1)
        self.assertTrue(self.action("delete_forward"))
        self.assertEqual(self.editor.contents(), b"abcdfgh")
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 6)])
        self.assertEqual(send(S.SCI_GETMAINSELECTION), 1)
        self.assertEqual(send(S.SCI_GETSELECTIONNCARET, 1), 4)
        self.assertEqual(send(S.SCI_GETSELECTIONNANCHOR, 1), 6)

    # Exercise multibyte forward deletion at an unselected primary caret.
    def test_delete_forward_unicode_at_empty_main_caret(self) -> None:
        """Verify delete forward unicode at empty main caret."""
        self.document("å中🙂 xy".encode(), [(0, 2), (2, 2)])
        self.assertTrue(self.action("delete_forward"))
        self.assertEqual(self.editor.contents(), "å🙂 xy".encode())
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        self.assertTrue(self.action("delete_forward"))
        self.assertEqual(self.editor.contents(), "å xy".encode())
        self.assertEqual(self.editor.ranges(), [(0, 2)])
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 2)

    # Check both empty document and end-position cases cannot delete beyond
    # bounds.
    def test_delete_forward_empty_and_end_noop(self) -> None:
        """Verify delete forward empty and end noop."""
        self.document(b"")
        self.assertFalse(self.action("delete_forward"))
        self.document(b"abc", [(0, 3)])
        self.assertFalse(self.action("delete_forward"))
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.editor.ranges(), [(0, 3)])

    # Exercise held forward-delete button when all physical command shortcuts
    # are disabled.
    def test_delete_forward_repeat_with_shortcuts_off(self) -> None:
        """Verify delete forward repeat with shortcuts off."""
        self.document(b"abcdefgh", [(0, 2), (4, 5)])
        self.window.shortcut_toggle.click()
        button = self.window.buttons["delete_forward"]
        self.assertTrue(button.autoRepeat())
        self.hold_repeat_button(button)
        self.assertLessEqual(self.editor.length(), 6)
        self.assertTrue(self.editor.contents().startswith(b"abcde"))
        self.assertEqual(self.editor.ranges(), [(0, 2), (4, 5)])

    # Enumerate small selections to check forward deletion against an
    # independent expectation.
    def test_delete_forward_exhaustive_selection_preservation(self) -> None:
        """Verify delete forward exhaustive selection preservation."""
        data = b"abcdefgh"
        send = self.editor.SendScintilla
        for mask in range(256):
            ranges = merge_ranges(
                (i, i + 1) for i in range(8) if mask & (1 << i)
            )
            for main in range(max(1, len(ranges))):
                self.document(data, ranges)
                _ = send(S.SCI_SETMAINSELECTION, main)
                pos = send(S.SCI_GETCURRENTPOS)
                deleted = pos if pos < len(data) else None
                self.assertEqual(
                    self.action("delete_forward"), deleted is not None
                )
                expected = (
                    data[:deleted] + data[deleted + 1:]
                    if deleted is not None
                    else data
                )
                expected_selected = merge_ranges(
                    (
                        i - int(deleted is not None and i > deleted),
                        i + 1 - int(deleted is not None and i > deleted),
                    )
                    for i in range(8)
                    if mask & (1 << i) and i != deleted
                )
                self.assertEqual(
                    self.editor.contents(), expected, (mask, main)
                )
                self.assertEqual(
                    self.editor.ranges(), expected_selected, (mask, main)
                )
