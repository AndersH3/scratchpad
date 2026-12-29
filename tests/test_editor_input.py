# Native text insertion, event filtering and input-method regressions.

"""Native input, editing isolation and memory-only regressions."""

from collections.abc import Callable
from typing import cast
from unittest.mock import patch

from scratchpad import (
    Key,
    Mod,
    Qt,
    QtCore,
    QtGui,
    S,
    Scratchpad,
)
from scratchpad_keys import ModifierFlags
from scratchpad_qt import NO_MODIFIER
from tests.widget_fixture import (
    KEY_CLICKS,
    MOUSE_CLICK,
    WidgetTestCase,
)


class EditorInputTests(WidgetTestCase):
    """Exercise the real Scintilla editor for this feature group."""

    # Drive the native editor with real key and selection events rather than
    # direct text writes.
    def test_typing_navigation_and_selection(self) -> None:
        """Verify typing navigation and selection."""
        self.document(b"")
        KEY_CLICKS(self.editor, "abC")
        self.key(Key.Key_Tab)
        self.key(Key.Key_Return)
        KEY_CLICKS(self.editor, "de")
        self.key(Key.Key_Left)
        self.key(Key.Key_Left, Mod.ShiftModifier)
        self.assertEqual(self.editor.contents(), b"abC\t\nde")
        self.assertEqual(self.editor.ranges(), [(5, 6)])
        self.key(Key.Key_Delete)
        self.assertEqual(self.editor.contents(), b"abC\t\ne")
        self.key(Key.Key_Backspace)
        self.assertEqual(self.editor.contents(), b"abC\te")

    # Inject an inconsistent planned extent and check native caret restoration
    # is withheld.
    def test_typing_length_mismatch_does_not_restore_carets(self) -> None:
        """A native length mismatch must leave native selections in place."""
        self.document(b"abc", [(1, 2)])
        # The widget still performs the actual replacement. Challenge the
        # invariant at the observation boundary, not the production planner.
        with (
            patch.object(self.editor, "length", side_effect=[3, 99]),
            patch.object(self.editor, "set_ranges") as restore,
            self.assertLogs("scratchpad", level="WARNING") as log,
        ):
            self.editor.type_text("xy")
            restore.assert_not_called()
        self.assertEqual(self.editor.contents(), b"axyc")
        self.assertIn("differs from planned 4", log.output[0])

    # Simulate a native insertion failure and verify subsequent replacements
    # are not attempted.
    def test_typing_native_replacement_failure_stops_edits(self) -> None:
        """Stop immediately if the native replacement reports failure."""
        self.document(b"abcde", [(0, 1), (3, 4)])
        native_send = cast(Callable[..., int], self.editor.SendScintilla)
        attempts: list[int] = []

        # Intercept only the targeted native replacement while delegating other
        # messages normally.
        def fail_replace(message: int, *args: object) -> int:
            """Inject failure only into the first native replacement."""
            if message == S.SCI_REPLACETARGET:
                attempts.append(message)
                return -1
            return native_send(message, *args)

        with (
            patch.object(
                self.editor, "SendScintilla", side_effect=fail_replace
            ),
            patch.object(self.editor, "set_ranges") as restore,
            self.assertLogs("scratchpad", level="WARNING") as log,
        ):
            self.editor.type_text("xy")
            restore.assert_not_called()
        self.assertEqual(attempts, [S.SCI_REPLACETARGET])
        self.assertEqual(self.editor.contents(), b"abcde")
        self.assertIn("inserted -1 bytes; expected 2", log.output[0])

    # Exercise simultaneous native selection replacement through the allowed
    # typing path.
    def test_native_multiple_selection_typing(self) -> None:
        """Verify native multiple selection typing."""
        self.document(b"one two three", [(0, 3), (8, 13)])
        KEY_CLICKS(self.editor, "X")
        self.assertEqual(self.editor.contents(), b"X two X")

    # Distinguish genuine international text entry from Ctrl+Alt command
    # gestures.
    def test_altgr_and_unicode_input(self) -> None:
        """Verify altgr and unicode input."""
        self.document(b"")
        for key, mods, value in (
            (
                Key.Key_2,
                cast(ModifierFlags, Mod.ControlModifier | Mod.AltModifier),
                "@",
            ),
            (
                Key.Key_E,
                cast(ModifierFlags, Mod.ControlModifier | Mod.AltModifier),
                "€",
            ),
            (Key.Key_unknown, NO_MODIFIER, "å🙂"),
        ):
            event = QtGui.QKeyEvent(
                QtCore.QEvent.Type.KeyPress, key, mods, value
            )
            _ = self.app.sendEvent(self.editor, event)
        self.assertEqual(self.editor.contents(), "@€å🙂".encode())

    # Deliver text through Qt's input-method path as well as ordinary key
    # events.
    def test_input_method_commit(self) -> None:
        """Verify input method commit."""
        self.document(b"")
        event = QtGui.QInputMethodEvent()
        event.setCommitString("å🙂中")
        _ = self.app.sendEvent(self.editor, event)
        self.assertEqual(self.editor.contents(), "å🙂中".encode())

    # Verify selection-only controls reflect the engine's actual selection
    # state.
    def test_text_tools_disabled_without_selection(self) -> None:
        """Verify text tools disabled without selection."""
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

    # Test that non-toolbar paste mechanisms cannot modify the scratchpad.
    def test_middle_button_and_drop_do_not_paste(self) -> None:
        """Verify middle button and drop do not paste."""
        self.document(b"abc")
        self.clipboard.data = b"new"
        viewport = self.editor.viewport()
        if viewport is None:
            self.fail("Scintilla viewport not available")
        MOUSE_CLICK(viewport, Qt.MouseButton.MiddleButton)
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertFalse(self.editor.acceptDrops())
        self.assertFalse(viewport.acceptDrops())
        self.assertFalse(self.window.acceptDrops())

    # Check native undo storage and context menu remain unavailable.
    def test_undo_not_collected_and_context_menu_disabled(self) -> None:
        """Verify undo not collected and context menu disabled."""
        self.document(b"abc")
        self.assertFalse(self.editor.SendScintilla(S.SCI_GETUNDOCOLLECTION))
        self.assertFalse(self.editor.SendScintilla(S.SCI_CANUNDO))
        self.assertEqual(
            self.editor.contextMenuPolicy(),
            Qt.ContextMenuPolicy.PreventContextMenu,
        )

    # Confirm a newly created window has no persisted document content.
    def test_fresh_window_starts_empty(self) -> None:
        """Verify fresh window starts empty."""
        self.document(b"not persistent")
        second = Scratchpad(self.clipboard.transfer)
        try:
            self.assertEqual(second.editor.contents(), b"")
        finally:
            _ = second.close()
            second.deleteLater()

    # Deliver forbidden events to both native targets to catch alternate widget
    # event paths.
    def test_restricted_events_filtered_on_editor_and_viewport(self) -> None:
        """Reject editing bypasses even if a forbidden event is delivered."""
        data = b"abc"
        self.document(data, [(1, 2)])
        self.clipboard.data = b"new"
        viewport = self.editor.viewport()
        if viewport is None:
            self.fail("Scintilla viewport not available")
        position = QtCore.QPoint(2, 2)
        mime = QtCore.QMimeData()
        mime.setText("external drag")
        for name, target in (("editor", self.editor), ("viewport", viewport)):
            with self.subTest(target=name):
                menu = QtGui.QContextMenuEvent(
                    QtGui.QContextMenuEvent.Reason.Mouse, position
                )
                self.assertTrue(self.app.sendEvent(target, menu))
                self.assertTrue(menu.isAccepted())
                for kind in (
                    QtCore.QEvent.Type.MouseButtonPress,
                    QtCore.QEvent.Type.MouseButtonRelease,
                    QtCore.QEvent.Type.MouseButtonDblClick,
                ):
                    mouse = QtGui.QMouseEvent(
                        kind,
                        QtCore.QPointF(position),
                        Qt.MouseButton.MiddleButton,
                        Qt.MouseButton.MiddleButton,
                        NO_MODIFIER,
                    )
                    self.assertTrue(self.app.sendEvent(target, mouse))
                    self.assertTrue(mouse.isAccepted())
                # Qt normally refuses drops before they reach a widget whose
                # acceptDrops flag is false. Exercise the defensive filter
                # directly for all three native delivery types as well.
                drag_events = (
                    QtGui.QDragEnterEvent(
                        position,
                        Qt.DropAction.CopyAction,
                        mime,
                        Qt.MouseButton.LeftButton,
                        NO_MODIFIER,
                    ),
                    QtGui.QDragMoveEvent(
                        position,
                        Qt.DropAction.CopyAction,
                        mime,
                        Qt.MouseButton.LeftButton,
                        NO_MODIFIER,
                    ),
                    QtGui.QDropEvent(
                        QtCore.QPointF(position),
                        Qt.DropAction.CopyAction,
                        mime,
                        Qt.MouseButton.LeftButton,
                        NO_MODIFIER,
                    ),
                )
                for drag in drag_events:
                    drag.accept()
                    self.assertTrue(self.editor.eventFilter(target, drag))
                    self.assertFalse(drag.isAccepted())
                self.assertEqual(self.editor.contents(), data)
                self.assertEqual(self.editor.ranges(), [(1, 2)])
                self.assertEqual(self.clipboard.data, b"new")
