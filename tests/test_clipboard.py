# Regression tests of clipboard exchanges, normalization and selection bytes.

"""Clipboard, normalization and multi-selection regressions."""

from typing import cast
from unittest.mock import patch

from scratchpad import (
    Key,
    Mod,
    QtCore,
    QtGui,
    QtWidgets,
    S,
    clipboard_transfer,
    complement,
    merge_ranges,
    normalize,
)
from scratchpad_clipboard import (
    ClipboardRequest,
    ClipboardResult,
    observe_clipboard,
)
from scratchpad_keys import ModifierFlags
from tests.widget_fixture import (
    WidgetTestCase,
)


class ClipboardTests(WidgetTestCase):
    """Exercise the real Scintilla editor for this feature group."""

    # Exercise byte whitespace and line-ending cases before clipboard transfer.
    def test_normalization(self) -> None:
        """Verify normalization."""
        self.assertEqual(
            normalize(b" \r\n\t first \t\rsecond \n\t "), b"first\nsecond"
        )
        self.assertEqual(normalize(b" \t\n "), b"")
        self.assertEqual(normalize(b"  a\n  b  "), b"a\n  b")
        self.assertEqual(normalize(" å 🙂 ".encode()), "å 🙂".encode())
        self.assertEqual(
            merge_ranges([(5, 1), (3, 7), (7, 9), (0, 0)]), [(1, 9)]
        )

    # Compare inverse selection coverage with the actual native widget for
    # small documents.
    def test_exhaustive_complement_real_scintilla(self) -> None:
        """Verify exhaustive complement real scintilla."""
        self.document(b"abcdefgh")
        for mask in range(256):
            ranges = merge_ranges(
                (i, i + 1) for i in range(8) if mask & (1 << i)
            )
            self.editor.set_ranges(ranges)
            self.assertEqual(self.editor.ranges(), ranges)
            self.assertTrue(self.action("invert_selection"))
            self.assertEqual(self.editor.ranges(), complement(ranges, 8), mask)
            self.assertTrue(self.action("invert_selection"))
            self.assertEqual(self.editor.ranges(), ranges, mask)
            self.assertEqual(self.editor.contents(), b"abcdefgh")

    # Check ordering and removal of disjoint selections with one clipboard
    # payload.
    def test_copy_and_cut_disconnected(self) -> None:
        """Verify copy and cut disconnected."""
        self.document(b"one two three", [(0, 4), (7, 13)])
        self.assertTrue(self.action("copy"))
        self.assertEqual(self.clipboard.data, b"one  three")
        self.assertEqual(self.editor.contents(), b"one two three")
        self.assertTrue(self.action("cut"))
        self.assertEqual(self.editor.contents(), b"two")
        self.assertEqual(self.editor.ranges(), [])

    # Exercise multi-selection replacement with UTF-8 data rather than
    # character offsets.
    def test_multirange_paste_and_unicode(self) -> None:
        """Verify multirange paste and unicode."""
        data = "å中🙂 Z".encode()
        self.document(data, [(0, 2), (5, 9)])
        self.clipboard.data = " ö\r\n ".encode()
        self.assertTrue(self.action("paste"))
        self.assertEqual(self.editor.contents(), "ö中 Z".encode())
        self.assertEqual(self.editor.SendScintilla(S.SCI_GETCURRENTPOS), 2)

    # Protect existing selections against whitespace-only clipboard input.
    def test_paste_blank_does_not_erase(self) -> None:
        """Verify paste blank does not erase."""
        self.document(b"abc", [(0, 3)])
        self.clipboard.data = b" \t\r\n"
        self.assertFalse(self.action("paste"))
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.editor.ranges(), [(0, 3)])

    # Check that whole-document swap is independent of the current selected
    # ranges.
    def test_swap_whole_ignores_selection(self) -> None:
        """Verify swap whole ignores selection."""
        self.document(b"  one two  ", [(2, 5)])
        self.clipboard.data = b"\r\n new \t\r\n"
        self.assertTrue(self.action("swap_clipboard"))
        self.assertEqual(self.editor.contents(), b"new")
        self.assertEqual(self.clipboard.data, b"one two")
        self.assertEqual(self.editor.ranges(), [])
        self.assertTrue(self.action("swap_clipboard"))
        self.assertEqual(self.editor.contents(), b"one two")
        self.assertEqual(self.clipboard.data, b"new")

    # Verify empty document and clipboard states still permit a whole swap.
    def test_swap_with_empty_clipboard_and_document(self) -> None:
        """Verify swap with empty clipboard and document."""
        self.document(b"abc")
        self.clipboard.data = b""
        self.assertTrue(self.action("swap_clipboard"))
        self.assertEqual(self.editor.contents(), b"")
        self.assertEqual(self.clipboard.data, b"abc")
        self.assertTrue(self.action("swap_clipboard"))
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.clipboard.data, b"")

    # Check that a segmented selection is exchanged without losing intervening
    # bytes.
    def test_swap_selected_disconnected(self) -> None:
        """Verify swap selected disconnected."""
        self.document(b"one two three", [(0, 4), (7, 13)])
        self.clipboard.data = b" X "
        self.window.buttons["swap_selected"].click()
        self.assertEqual(self.editor.contents(), b"Xtwo")
        self.assertEqual(self.clipboard.data, b"one  three")
        self.assertEqual(self.editor.ranges(), [])
        self.assertFalse(self.window.buttons["swap_selected"].isEnabled())

    # Prevent selected swap from changing the document when nothing is
    # selected.
    def test_swap_selected_empty_selection(self) -> None:
        """Verify swap selected empty selection."""
        self.document(b"abc")
        self.clipboard.data = b"new"
        self.assertFalse(self.action("swap_selected"))
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.clipboard.data, b"new")

    # Ensure failed or unsupported clipboard transfers cannot perform
    # destructive edits.
    def test_nontext_and_failed_clipboard_protect_document(self) -> None:
        """Verify nontext and failed clipboard protect document."""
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

    # Exercise native embedded NUL handling alongside multibyte selection
    # boundaries.
    def test_nul_and_unicode_byte_boundaries(self) -> None:
        """Verify nul and unicode byte boundaries."""
        data = "å🙂".encode() + b"\x00" + "中".encode()
        self.document(data, [(2, 6), (7, 10)])
        self.assertTrue(self.action("copy"))
        self.assertEqual(self.clipboard.data, "🙂中".encode())
        self.assertTrue(self.action("invert_selection"))
        self.assertEqual(self.editor.ranges(), [(0, 2), (6, 7)])
        self.assertTrue(self.action("copy"))
        self.assertEqual(self.clipboard.data, "å".encode() + b"\x00")
        self.clipboard.data = b"A\x00B"
        self.assertTrue(self.action("swap_clipboard"))
        self.assertEqual(self.editor.contents(), b"A\x00B")
        self.assertEqual(self.clipboard.data, data)

    # Perform the swap using Qt's real clipboard instead of the simulated
    # backend.
    def test_actual_clipboard_swap_integration(self) -> None:
        """Verify actual clipboard swap integration."""
        self.window.clipboard = clipboard_transfer
        self.document("  å middle 中  ".encode())
        self.editor.set_ranges([(2, 4), (12, 15)])
        self.assertTrue(clipboard_transfer("🙂".encode()).verified)
        self.assertTrue(self.action("swap_clipboard"))
        self.assertEqual(self.editor.contents(), "🙂".encode())
        self.assertEqual(
            clipboard_transfer().payload, "å middle 中".encode()
        )
        self.editor.set_ranges([(0, 4)])
        self.assertTrue(self.action("swap_selected"))
        self.assertEqual(self.editor.contents(), "å middle 中".encode())
        self.assertEqual(clipboard_transfer().payload, "🙂".encode())

    # Ensure a held swap shortcut cannot immediately undo its own exchange.
    def test_auto_repeat_does_not_swap_repeatedly(self) -> None:
        """Verify auto repeat does not swap repeatedly."""
        self.document(b"abc")
        self.clipboard.data = b"X"
        event = QtGui.QKeyEvent(
            QtCore.QEvent.Type.KeyPress,
            Key.Key_X,
            cast(ModifierFlags, Mod.ControlModifier | Mod.ShiftModifier),
            "",
            True,
        )
        _ = self.app.sendEvent(self.editor, event)
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertEqual(self.clipboard.data, b"X")

    # Check real clipboard encoding and nontext behavior through the adapter.
    def test_actual_qt_clipboard_roundtrip(self) -> None:
        """Verify actual qt clipboard roundtrip."""
        self.assertTrue(clipboard_transfer("å中🙂".encode()).verified)
        self.assertEqual(clipboard_transfer().payload, "å中🙂".encode())
        # Verify multiline Unicode through the selected native clipboard.
        data = "å\n中\n🙂".encode()
        self.assertTrue(clipboard_transfer(data).verified)
        self.assertEqual(normalize(clipboard_transfer().payload or b""), data)
        self.assertTrue(clipboard_transfer(b"").verified)
        self.assertEqual(clipboard_transfer().payload, b"")
        mime = QtCore.QMimeData()
        mime.setData("application/octet-stream", b"binary")
        qt = QtWidgets.QApplication.clipboard()
        self.assertIsNotNone(qt)
        if qt is None:
            self.fail("Native clipboard not available")
        qt.setMimeData(mime)
        self.assertIsNone(clipboard_transfer().payload)

    # Challenge newline-only Windows clipboard equivalence and ensure that
    # unsuccessful or altered clipboard writes still report failure.
    def test_windows_clipboard_write_verification(self) -> None:
        """Allow CRLF transport but never loss, trimming or nontext data."""
        payload = "å\n中 ".encode()
        for platform, returned, expected in (
            ("windows", "å\r\n中 ".encode(), True),
            ("offscreen", "å\r\n中 ".encode(), False),
            ("windows", payload, True),
            ("windows", "å\r\n中".encode(), False),
            ("windows", "å\r\n".encode(), False),
            ("windows", None, False),
        ):
            mime = QtCore.QMimeData()
            if returned is None:
                mime.setData("application/octet-stream", b"binary")
            else:
                mime.setText(returned.decode("utf-8"))
            with (
                self.subTest(platform=platform, returned=returned),
                patch.object(
                    QtGui.QGuiApplication, "platformName",
                    return_value=platform,
                ),
                patch.object(
                    QtGui.QClipboard, "mimeData", return_value=mime
                ) as observed,
            ):
                self.assertEqual(
                    clipboard_transfer(payload).verified, expected
                )
                observed.assert_called_once_with()

    # A missing native MIME object and an empty MIME object represent a
    # genuinely empty clipboard, not an absent text-only transfer.
    def test_empty_mime_observation(self) -> None:
        """Distinguish reading, clearing and writing empty bytes."""
        for mime in (None, QtCore.QMimeData()):
            self.assertEqual(
                observe_clipboard(None, mime),
                ClipboardResult(False, False, b"", None, False),
            )
            for request in ("clear", b""):
                self.assertEqual(
                    observe_clipboard(cast(ClipboardRequest, request), mime),
                    ClipboardResult(False, False, b"", True, False),
                )

    # Inspect exactly one MIME snapshot, and never set text for inspection.
    def test_single_clipboard_observation(self) -> None:
        """Reads are nonmutating; a write consults MIME only once."""
        mime = QtCore.QMimeData()
        mime.setText("text")
        with (
            patch.object(QtGui.QClipboard, "mimeData", return_value=mime)
            as observe,
            patch.object(QtGui.QClipboard, "setText") as write,
        ):
            read = clipboard_transfer()
            self.assertEqual(read.payload, b"text")
            self.assertIsNone(read.verified)
            observe.assert_called_once_with()
            write.assert_not_called()
            observe.reset_mock()
            result = clipboard_transfer(b"text")
            self.assertTrue(result.verified)
            self.assertTrue(result.has_formats)
            self.assertTrue(result.has_text)
            observe.assert_called_once_with()
            write.assert_called_once_with("text")

    # Clear clipboard is mouse-operated and independent of the active tab.
    def test_clear_clipboard_button_and_failed_clear(self) -> None:
        """Clear even with shortcuts off; never mutate selected text."""
        self.document(b"keep", [(1, 3)])
        self.clipboard.data = b"secret"
        self.window.shortcut_toggle.click()
        self.window.buttons["clear_clipboard"].click()
        self.assertEqual(self.clipboard.data, b"")
        self.assertEqual(self.editor.contents(), b"keep")
        self.assertEqual(self.editor.ranges(), [(1, 3)])
        self.clipboard.data = b"retain"
        self.clipboard.fail_write = True
        self.assertFalse(self.action("clear_clipboard"))
        self.assertEqual(self.clipboard.data, b"retain")
        self.assertEqual(self.editor.contents(), b"keep")

    # The real native clear removes every MIME format, not merely text.
    def test_clear_native_clipboard_removes_binary_formats(self) -> None:
        """Clear a clipboard with text plus a separate binary format."""
        qt = QtWidgets.QApplication.clipboard()
        if qt is None:
            self.fail("No native clipboard")
        mime = QtCore.QMimeData()
        mime.setText("secret")
        mime.setData("application/octet-stream", b"binary")
        qt.setMimeData(mime)
        self.window.clipboard = clipboard_transfer
        self.document(b"keep", [(0, 2)])
        self.window.buttons["clear_clipboard"].click()
        observed = clipboard_transfer()
        self.assertFalse(observed.has_formats)
        self.assertEqual(observed.payload, b"")
        self.assertEqual(self.editor.contents(), b"keep")
        self.assertEqual(self.editor.ranges(), [(0, 2)])

    # A MIME snapshot with empty text plus other formats is not a clear.
    def test_clear_verifies_absence_of_mime_formats(self) -> None:
        """Do not claim success if the native clear left any MIME data."""
        mime = QtCore.QMimeData()
        mime.setText("")
        mime.setData("application/octet-stream", b"binary")
        with (
            patch.object(QtGui.QClipboard, "clear") as clear,
            patch.object(QtGui.QClipboard, "mimeData", return_value=mime)
            as observe,
        ):
            result = clipboard_transfer("clear")
            self.assertFalse(result.verified)
            self.assertTrue(result.has_formats)
            clear.assert_called_once_with()
            observe.assert_called_once_with()


class ClipboardRoundTripTests(WidgetTestCase):
    """Cover empty text exchanges separately from native clear."""

    # Exercise the exact reported empty-clipboard round trip through the
    # real native toolbar, even if a platform clear would not take effect.
    def test_swap_twice_with_empty_clipboard_no_native_clear(self) -> None:
        """Restore the tab without relinquishing clipboard ownership."""
        qt = QtWidgets.QApplication.clipboard()
        if qt is None:
            self.fail("No native clipboard")
        self.window.clipboard = clipboard_transfer
        for data in (b"test", "å中🙂".encode()):
            for shortcuts in (True, False):
                with self.subTest(data=data, shortcuts=shortcuts):
                    self.window.shortcut_toggle.setChecked(shortcuts)
                    self.assertEqual(self.editor.shortcuts_enabled, shortcuts)
                    qt.clear()
                    self.document(data)
                    # Model a clear request whose native result is delayed,
                    # while leaving Qt's real setText and mimeData intact.
                    with patch.object(QtGui.QClipboard, "clear") as clear:
                        self.window.buttons["swap_clipboard"].click()
                        self.app.processEvents()
                        self.assertEqual(self.editor.contents(), b"")
                        self.assertEqual(clipboard_transfer().payload, data)
                        self.window.buttons["swap_clipboard"].click()
                        self.app.processEvents()
                        self.assertEqual(self.editor.contents(), data)
                        self.assertEqual(clipboard_transfer().payload, b"")
                        clear.assert_not_called()

    # A normal empty write is text, not a request to remove every MIME format.
    def test_empty_text_write_preserves_transfer_semantics(self) -> None:
        """Accept an advertised empty text MIME snapshot after setText."""
        mime = QtCore.QMimeData()
        mime.setText("")
        with (
            patch.object(QtGui.QClipboard, "mimeData", return_value=mime),
            patch.object(QtGui.QClipboard, "setText") as write,
            patch.object(QtGui.QClipboard, "clear") as clear,
        ):
            self.assertTrue(clipboard_transfer(b"").verified)
            write.assert_called_once_with("")
            clear.assert_not_called()
