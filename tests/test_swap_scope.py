# Selected-versus-whole swap scope, reentrant targets and native receipts.
"""Prove the selected union survives each checked transfer boundary."""

from dataclasses import replace
from typing import cast
from unittest.mock import patch

import deal
from deal.introspection import Ensure

from scratchpad_clipboard import ClipboardResult
from scratchpad_swap_evidence import SwapReceipt, SwapSelectionEvidence
from scratchpad_transactions import SwapTarget, observe_swap_target, swap
from tests.test_contracts import introspection_api, validate_result
from tests.widget_fixture import WidgetTestCase


class SwapScopeTests(WidgetTestCase):
    """Check both scopes without altering the prior swap-sequence witnesses."""

    # Inspect the actual selected and whole-tab evidence on native widgets.
    def test_native_scope_receipts(self) -> None:
        """A selected receipt contains three observations and a final caret."""
        document = "åx中y🙂".encode() + b"\x00"
        ranges = [(2, 3), (6, 7)]
        self.document(document, ranges)
        self.clipboard.data = b" Z "
        receipt = swap(self.window, self.editor, ranges, b"xy", True)
        self.assertIsInstance(receipt, SwapReceipt)
        if receipt is None:
            self.fail("Selected swap did not produce evidence")
        snapshot = tuple(ranges)
        self.assertEqual(
            receipt.selection,
            SwapSelectionEvidence(snapshot, snapshot, snapshot),
        )
        self.assertEqual(receipt.caret_after, 3)
        after = "åZ中🙂".encode() + b"\x00"
        self.assertEqual(receipt.document_after, after)
        self.assertEqual(self.editor.contents(), after)

        # A full-tab swap intentionally ignores even a nonempty selection.
        self.editor.set_ranges([(0, 2)])
        result = swap(self.window, self.editor, [(0, len(after))], after)
        self.assertIsInstance(result, SwapReceipt)
        if result is None:
            self.fail("Whole swap did not produce evidence")
        self.assertIsNone(result.selection)
        self.assertEqual(result.caret_after, 2)
        self.assertEqual(self.editor.contents(), b"xy")

    # The intermediate observation must compare against immutable evidence,
    # not accidentally compare the mutable caller's range list to itself.
    def test_swap_target_observation(self) -> None:
        """Reject changed intervals, selection or document independently."""
        ranges = [(1, 2)]
        self.document(b"abcde", ranges)
        expected = SwapTarget(b"abcde", tuple(ranges), tuple(ranges))
        self.assertEqual(
            observe_swap_target(self.window, self.editor, ranges, expected),
            expected,
        )
        ranges[:] = [(2, 3)]
        self.assertIsNone(
            observe_swap_target(self.window, self.editor, ranges, expected)
        )
        ranges[:] = [(1, 2)]
        self.editor.set_ranges([(3, 4)])
        self.assertIsNone(
            observe_swap_target(self.window, self.editor, ranges, expected)
        )
        self.document(b"axcde", ranges)
        self.assertIsNone(
            observe_swap_target(self.window, self.editor, ranges, expected)
        )

    # The scope flag must be Boolean and selected ranges must be live.
    def test_scope_preconditions(self) -> None:
        """Reject invalid scope, empty ranges and stale targets."""
        self.document(b"abcde", [(1, 2)])
        args = (self.window, self.editor)
        with self.assertRaisesRegex(deal.PreContractError, "explicit Boolean"):
            _ = swap(*args, [(1, 2)], b"b", cast(bool, cast(object, 1)))
        with self.assertRaisesRegex(
            deal.PreContractError, "contains selected bytes"
        ):
            _ = swap(*args, [(1, 1)], b"", True)
        with self.assertRaisesRegex(
            deal.PreContractError, "current selection"
        ):
            _ = swap(*args, [(3, 4)], b"d", True)

    # Challenge each selected-scope postcondition independently.
    def test_scope_negative_witnesses(self) -> None:
        """Reject fabricated scope, snapshots, input text and caret."""
        ranges = ((1, 2), (3, 4))
        evidence = SwapSelectionEvidence(ranges, ranges, ranges)
        good = SwapReceipt(
            b"abcde",
            b"X",
            b"aXce",
            ClipboardResult(True, True, b"bd", True, False),
            evidence,
            2,
        )
        witnesses = (
            ("swap receipt matches scope", replace(good, selection=None)),
            (
                "swap selection starts at target",
                replace(good, selection=replace(evidence, before=((0, 2),))),
            ),
            (
                "swap selection survives read",
                replace(
                    good, selection=replace(evidence, after_read=((0, 2),))
                ),
            ),
            (
                "swap selection survives write",
                replace(
                    good, selection=replace(evidence, after_write=((0, 2),))
                ),
            ),
            (
                "swap incoming text is valid UTF-8",
                replace(good, clipboard_before=b"\xff"),
            ),
            (
                "swap caret follows inserted bytes",
                replace(good, caret_after=3),
            ),
        )
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(swap)
            if isinstance(item, Ensure)
        }
        for message, invalid in witnesses:
            with (
                self.subTest(message=message),
                self.assertRaises(deal.PostContractError),
            ):
                validate_result(
                    checks[message],
                    (self.window, self.editor, ranges, b"bd", True),
                    invalid,
                )

    # A reentrant transfer can move a selection without changing source text.
    def test_selected_and_whole_scope_reentrant_selection(self) -> None:
        """Abort selected swaps on moved ranges; whole swaps still work."""
        native_read = self.clipboard.read
        native_write = self.clipboard.write

        # Read the same clipboard bytes but move the native selected union.
        def move_read() -> bytes | None:
            """Model native clipboard read reentrancy."""
            result = native_read()
            self.editor.set_ranges([(3, 4)])
            return result

        # Write the outgoing bytes while moving the selected union.
        def move_write(data: bytes) -> bool:
            """Model native clipboard ownership reentrancy."""
            result = native_write(data)
            self.editor.set_ranges([(3, 4)])
            return result

        for initial in ([(1, 2)], [(0, 5)]):
            for action in ("swap_selected", "swap_clipboard"):
                for phase, callback in (
                    ("read", move_read),
                    ("write", move_write),
                ):
                    with self.subTest(
                        initial=initial, action=action, phase=phase
                    ):
                        self.document(b"abcde", initial)
                        self.clipboard.data = b"X"
                        with patch.object(
                            self.clipboard, phase, side_effect=callback
                        ):
                            ok = self.action(action)
                        if action == "swap_clipboard":
                            self.assertTrue(ok)
                            self.assertEqual(self.editor.contents(), b"X")
                            self.assertEqual(self.clipboard.data, b"abcde")
                        else:
                            self.assertFalse(ok)
                            self.assertEqual(self.editor.contents(), b"abcde")
                            self.assertEqual(self.editor.ranges(), [(3, 4)])
                            outgoing = (
                                b"b" if initial == [(1, 2)] else b"abcde"
                            )
                            self.assertEqual(
                                self.clipboard.data,
                                b"X" if phase == "read" else outgoing,
                            )

    # Never commit a swap on contradictory verified writes or nontext input.
    def test_swap_rejects_invalid_write_and_incoming_bytes(self) -> None:
        """Fail on invalid backend evidence before deleting bytes."""
        for action in ("swap_selected", "swap_clipboard"):
            for observed in (
                ClipboardResult(True, True, b"wrong", True, False),
                ClipboardResult(False, False, b"abcde", True, False),
            ):
                with self.subTest(action=action, observed=observed):
                    self.document(b"abcde", [(0, 5)])
                    read = ClipboardResult(True, True, b"X", None, False)
                    with patch.object(
                        self.window, "clipboard", side_effect=(read, observed)
                    ):
                        self.assertFalse(self.action(action))
                    self.assertEqual(self.editor.contents(), b"abcde")
            self.document(b"abcde", [(0, 5)])
            read = ClipboardResult(True, True, b"\xff", None, False)
            with patch.object(
                self.window, "clipboard", return_value=read
            ) as backend:
                self.assertFalse(self.action(action))
                backend.assert_called_once_with(None)
            self.assertEqual(self.editor.contents(), b"abcde")
