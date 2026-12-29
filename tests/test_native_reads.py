# Real Scintilla range reads, byte-contract witnesses and clipboard reentrancy.
"""Check bounded native reads without altering document or selection state."""

from typing import cast
from unittest.mock import patch

import deal
from deal.introspection import Ensure

from scratchpad import Editor, S
from scratchpad_clipboard import ClipboardRequest, ClipboardResult
from scratchpad_core import Range
from tests.test_contracts import introspection_api, validate_result
from tests.widget_fixture import WidgetTestCase


class NativeReadTests(WidgetTestCase):
    """Exercise the native byte-range overload and contract boundaries."""

    # Compare every half-open slice, including split UTF-8 sequences,
    # CR/LF, NUL bytes, the empty document and endpoints at EOF.
    def test_all_native_byte_spans(self) -> None:
        """Native ranges preserve bytes and do not change selection state."""
        for data in (b"", b"ab\x00\r\ncd\x00", "å中🙂\n".encode()):
            self.document(data)
            if len(data) >= 2:
                self.editor.set_ranges([(0, 1), (1, len(data))])
            selected = self.editor.raw_ranges()
            main = self.editor.SendScintilla(S.SCI_GETMAINSELECTION)
            modified = self.editor.SendScintilla(S.SCI_GETMODIFY)
            for start in range(len(data) + 1):
                for end in range(start, len(data) + 1):
                    with self.subTest(data=data, span=(start, end)):
                        self.assertEqual(
                            self.editor.contents((start, end)), data[start:end]
                        )
            self.assertEqual(self.editor.contents(), data)
            self.assertEqual(self.editor.raw_ranges(), selected)
            self.assertEqual(
                self.editor.SendScintilla(S.SCI_GETMAINSELECTION), main
            )
            self.assertEqual(
                self.editor.SendScintilla(S.SCI_GETMODIFY), modified
            )

    # Each newly attached precondition has an independently rejected input.
    def test_native_byte_span_preconditions(self) -> None:
        """Reject invalid byte offsets before invoking the native reader."""
        self.document(b"abc")
        cases: tuple[tuple[object, str], ...] = (
            ([0, 1], "read range is a tuple or None"),
            ((1,), "read range has two endpoints"),
            ((True, 1), "read start is an integer"),
            ((0, 1.5), "read end is an integer"),
            ((-1, 1), "read start is nonnegative"),
            ((0, 4), "read end is within native document"),
            ((2, 1), "read range is forward or empty"),
        )
        for wrong, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(
                deal.PreContractError, message
            ):
                _ = self.editor.contents(cast(Range, wrong))
        self.assertEqual(self.editor.contents(), b"abc")

    # Challenge the revised postconditions with actual native offsets.
    def test_native_byte_span_postconditions(self) -> None:
        """Reject fabricated lengths, byte boundaries and line endings."""
        self.document(b"ab\ncde")
        contracts = {
            item.message: item
            for item in introspection_api.get_contracts(Editor.contents)
            if isinstance(item, Ensure)
        }
        args = (self.editor, (1, 4))
        for message, incorrect in (
            ("snapshot preserves the complete native byte length", b"bc"),
            ("first byte matches the native document", b"x\nc"),
            ("last byte matches the native document", b"b\nx"),
            ("document snapshot includes each native line ending", b"bxc"),
            ("document snapshot is immutable bytes", bytearray(b"b\nc")),
        ):
            with self.subTest(message=message), self.assertRaises(
                deal.PostContractError
            ):
                validate_result(contracts[message], args, incorrect)

    # Verify that ordinary copy reads only selected byte intervals.
    def test_copy_reads_only_selected_spans(self) -> None:
        """Copy disconnected ranges without allocating a whole-tab snapshot."""
        self.document(b"abcde", [(1, 2), (3, 4)])
        with patch.object(
            self.editor, "contents", wraps=self.editor.contents
        ) as read:
            self.assertTrue(self.action("copy"))
            self.assertEqual(
                [call.args for call in read.call_args_list],
                [((1, 2),), ((3, 4),)],
            )
        self.assertEqual(self.clipboard.data, b"bd")
        self.assertEqual(self.editor.contents(), b"abcde")

    # A reentrant clipboard write can modify the same active native page.
    def test_cut_does_not_delete_stale_same_tab_ranges(self) -> None:
        """Keep the intervening document rather than delete stale offsets."""
        self.document(b"abcde", [(1, 4)])

        # Simulate the clipboard backend processing a same-tab edit mid-write.
        def reentrant(data: ClipboardRequest = None) -> ClipboardResult:
            """Record the cut payload and change the document before return."""
            result = self.clipboard.transfer(data)
            self.document(b"NEW")
            return result

        self.window.clipboard = reentrant
        self.assertFalse(self.action("cut"))
        self.assertEqual(self.clipboard.data, b"bcd")
        self.assertEqual(self.editor.contents(), b"NEW")
