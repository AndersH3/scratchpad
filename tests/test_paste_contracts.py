# Native paste receipts, byte-level Deal witnesses and reentrant read guards.
"""Exercise actual paste operations, preserving original document targets."""

from dataclasses import replace
from functools import partial
from unittest.mock import patch

import deal
from deal.introspection import Ensure

from scratchpad_core import Range
from scratchpad_swap_evidence import PasteReceipt
from tests.test_contract_scope import runtime_callable
from tests.test_contracts import introspection_api, validate_result
from tests.widget_fixture import WidgetTestCase

# Reuse the scope audit's resolver for the deliberately private edit helper.
PASTE = runtime_callable("scratchpad_transactions._paste")


class PasteContractTests(WidgetTestCase):
    """Verify the private paste receipt and unchanged public Boolean route."""

    # Check the actual observed native data for selected and caret-only edits.
    def test_paste_receipt_matches_native_bytes(self) -> None:
        """Preserve Unicode, NUL and intervening bytes; insert once."""
        document = "åx中y🙂".encode() + b"\x00"
        for ranges, selected, after, caret in (
            ([(2, 3), (6, 7)], [(2, 3), (6, 7)],
             "åZ中🙂".encode() + b"\x00", 3),
            ([(2, 2)], [], "åZx中y🙂".encode() + b"\x00", 3),
        ):
            with self.subTest(ranges=ranges):
                self.document(document, ranges)
                self.clipboard.data = b" Z "
                receipt = PASTE(self.window, self.editor, selected)
                self.assertIsNotNone(receipt)
                if not isinstance(receipt, PasteReceipt):
                    self.fail("Native paste did not succeed")
                self.assertEqual(receipt.document_before, document)
                self.assertEqual(receipt.clipboard_before, b" Z ")
                self.assertEqual(receipt.document_after, after)
                self.assertEqual(receipt.caret_after, caret)
                self.assertEqual(self.editor.contents(), after)
                self.assertEqual(self.clipboard.data, b" Z ")

    # Individually challenge each receipt predicate with an invalid result.
    def test_paste_receipt_negative_witnesses(self) -> None:
        """Reject false successful receipts independently of native edits."""
        good = PasteReceipt(b"abcde", b" X ", b"aXce", 4, 2)
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(PASTE)
            if isinstance(item, Ensure)
        }
        witnesses: tuple[tuple[str, list[Range], object], ...] = (
            ("paste receipt or explicit failure", [(1, 2)], True),
            ("paste requires nonempty text", [(1, 2)],
             replace(good, clipboard_before=b" ")),
            ("paste original caret is in document", [(1, 2)],
             replace(good, caret_before=6)),
            ("paste preserves unselected bytes", [(1, 2), (3, 4)],
             replace(good, document_after=b"aXe")),
            ("paste inserts at original caret", [],
             replace(good, document_after=b"Xabcde")),
            ("paste caret follows inserted bytes", [(1, 2), (3, 4)],
             replace(good, caret_after=3)),
        )
        for message, ranges, invalid in witnesses:
            with self.subTest(message=message), self.assertRaises(
                deal.PostContractError
            ):
                validate_result(
                    checks[message], (self.window, self.editor, ranges),
                    invalid,
                )

    # A clipboard backend may reenter the same active tab during its read.
    def test_paste_does_not_replace_stale_document(self) -> None:
        """Reject the old selection after an intervening document edit."""
        self.document(b"abcde", [(1, 4)])

        # Change the active document before returning incoming clipboard text.
        def read() -> bytes:
            """Represent a clipboard read that processes a native edit."""
            self.document(b"NEW")
            return b"paste"

        with patch.object(self.clipboard, "read", side_effect=read):
            self.assertFalse(self.action("paste"))
        self.assertEqual(self.editor.contents(), b"NEW")

    # A reentrant caret or selection change must not redirect insertion.
    def test_paste_does_not_replace_moved_target(self) -> None:
        """Leave the new caret or selected span alone and keep source bytes."""
        # Move only the selection, leaving the byte document unchanged.
        def read(target: list[Range]) -> bytes:
            """Return clipboard text after an intervening cursor move."""
            self.editor.set_ranges(target)
            return b"paste"

        for before, after in (([(1, 1)], [(4, 4)]),
                              ([(0, 2)], [(2, 4)])):
            with self.subTest(before=before, after=after):
                self.document(b"abcde", before)
                with patch.object(
                    self.clipboard, "read", side_effect=partial(read, after)
                ):
                    self.assertFalse(self.action("paste"))
                self.assertEqual(self.editor.contents(), b"abcde")
                self.assertEqual(self.editor.raw_ranges(), after)
