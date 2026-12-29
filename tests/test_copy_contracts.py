# Clipboard copy/cut receipt witnesses and native selection reentrancy tests.
"""Verify bounded copy reads, exact native cut bytes and safe failure."""

from dataclasses import replace
from unittest.mock import patch

import deal
from deal.introspection import Ensure

from scratchpad_clipboard import ClipboardResult
from scratchpad_swap_evidence import CopyReceipt, CutEvidence
from tests.test_contract_scope import runtime_callable
from tests.test_contracts import introspection_api, validate_result
from tests.widget_fixture import WidgetTestCase

# Use the existing resolver to examine actual private transaction contracts.
COPY = runtime_callable("scratchpad_transactions._copy_selection")


class CopyContractTests(WidgetTestCase):
    """Exercise copy and cut receipts from real native editor changes."""

    # Observe both operations on the same disconnected Unicode selection.
    def test_copy_and_cut_native_receipts(self) -> None:
        """Preserve bounded copy reads and check actual cut bytes and caret."""
        before = "åx中y🙂".encode() + b"\x00"
        ranges = [(2, 3), (6, 7)]
        self.document(before, ranges)
        with patch.object(
            self.editor, "contents", wraps=self.editor.contents
        ) as read:
            receipt = COPY(self.window, self.editor, ranges, False)
            self.assertEqual(
                [call.args for call in read.call_args_list],
                [((2, 3),), ((6, 7),)],
            )
        self.assertIsInstance(receipt, CopyReceipt)
        if not isinstance(receipt, CopyReceipt):
            self.fail("Copy did not return a receipt")
        self.assertEqual(receipt.source, b"xy")
        self.assertEqual(receipt.clipboard_after.payload, b"xy")
        self.assertIsNone(receipt.cut)
        self.assertEqual(self.editor.contents(), before)
        self.assertEqual(self.editor.ranges(), ranges)
        result = COPY(self.window, self.editor, ranges, True)
        self.assertIsInstance(result, CopyReceipt)
        if not isinstance(result, CopyReceipt):
            self.fail("Cut did not return a receipt")
        after = "å中🙂".encode() + b"\x00"
        self.assertEqual(result.cut, CutEvidence(before, after, 2))
        self.assertEqual(result.clipboard_after.payload, b"xy")
        self.assertEqual(self.editor.contents(), after)

    # Challenge each direct receipt contract using its own false observation.
    def test_copy_receipt_negative_witnesses(self) -> None:
        """Every new predicate rejects an independently fabricated outcome."""
        before = b"abcde"
        ranges = [(1, 2), (3, 4)]
        evidence = CutEvidence(before, b"ace", 1)
        written = ClipboardResult(True, True, b"bd", True, False)
        good = CopyReceipt(b"bd", written, evidence)
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(COPY)
            if isinstance(item, Ensure)
        }
        witnesses = (
            ("copy receipt or explicit failure", True),
            ("copy clipboard write verified",
             replace(good, clipboard_after=written._replace(verified=False))),
            ("copy clipboard retains text",
             replace(good, clipboard_after=written._replace(payload=None))),
            ("copy source covers selected extent", replace(good, source=b"b")),
            ("copy writes normalized source",
             replace(good, clipboard_after=written._replace(payload=b"xx"))),
            ("cut evidence matches command", replace(good, cut=None)),
            ("cut source matches selected bytes", replace(good, source=b"db")),
            ("cut preserves unselected bytes",
             replace(good, cut=replace(evidence, after=b"abc"))),
            ("cut caret at first selected byte",
             replace(good, cut=replace(evidence, caret_after=2))),
        )
        for message, invalid in witnesses:
            with self.subTest(message=message), self.assertRaises(
                deal.PostContractError
            ):
                validate_result(
                    checks[message], (self.window, self.editor, ranges, True),
                    invalid,
                )

    # Clipboard callbacks can move selections without changing the document.
    def test_cut_rejects_moved_selection(self) -> None:
        """Do not remove the old selection after the clipboard moves it."""
        self.document(b"abcde", [(1, 2)])
        native_write = self.clipboard.write

        # Model reentrant selection changes while writing the outgoing text.
        def moved(data: bytes) -> bool:
            """Preserve the write but change the currently selected span."""
            result = native_write(data)
            self.editor.set_ranges([(3, 4)])
            return result

        with patch.object(self.clipboard, "write", side_effect=moved):
            self.assertFalse(self.action("cut"))
        self.assertEqual(self.editor.contents(), b"abcde")
        self.assertEqual(self.editor.ranges(), [(3, 4)])
        self.assertEqual(self.clipboard.data, b"b")

    # Contradictory write observations may not authorize removal of text.
    def test_cut_rejects_falsely_verified_write(self) -> None:
        """Reject verified=True with missing or different observed text."""
        for payload in (None, b"not selected"):
            with self.subTest(payload=payload):
                self.document(b"abcde", [(1, 2)])
                observed = ClipboardResult(True, payload is not None, payload,
                                           True, False)
                with patch.object(self.window, "clipboard",
                                  return_value=observed):
                    self.assertFalse(self.action("cut"))
                self.assertEqual(self.editor.contents(), b"abcde")
                self.assertEqual(self.editor.ranges(), [(1, 2)])

    # Accept native Windows newline representation without accepting edits.
    def test_cut_accepts_windows_crlf_readback(self) -> None:
        """A verified LF/CRLF-only difference authorizes the original cut."""
        self.document(b"xa\nbz", [(1, 4)])
        observed = ClipboardResult(True, True, b"a\r\nb", True, True)
        with patch.object(
            self.window, "clipboard", return_value=observed
        ) as write:
            self.assertTrue(self.action("cut"))
            write.assert_called_once_with(b"a\nb")
        self.assertEqual(self.editor.contents(), b"xz")
