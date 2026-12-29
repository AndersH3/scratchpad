# Contracted observation of two real whole-tab swaps and negative witnesses.
"""Verify the clipboard swap involution, including observed native effects."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import TypedDict
from unittest.mock import patch

import deal as runtime_deal
from deal.introspection import Ensure

import scratchpad_contracts as deal
from scratchpad import Scratchpad, clipboard_transfer
from scratchpad_clipboard import ClipboardResult
from scratchpad_core import normalize
from scratchpad_swap_evidence import SwapReceipt
from scratchpad_transactions import swap
from tests.test_contracts import introspection_api, validate_result
from tests.widget_fixture import WidgetTestCase

# Document bytes and observed clipboard text; None means nontext data.
SwapState = tuple[bytes, bytes | None]


@dataclass(frozen=True)
class RoundTrip:
    """Three observed states from two real command dispatches."""

    before: SwapState
    first: SwapState
    second: SwapState
    succeeded: tuple[bool, bool]


class _RoundTripArgs(TypedDict):
    """Result namespace supplied to the actual Deal validators."""

    result: RoundTrip


_ROUND_TRIP: tuple[Callable[[_RoundTripArgs], bool], ...] = (
    # Neither a rejected first nor a rejected second swap is a round trip.
    lambda _: _["result"].succeeded == (True, True),
    # First swap loads the original normalized clipboard into the tab.
    lambda _: (
        (original := _["result"].before[1]) is not None
        and _["result"].first[0] == normalize(original)
    ),
    # First swap sends the original tab text to the clipboard. Allow only
    # CRLF transport differences; do not trim unexpected output whitespace.
    lambda _: (
        (observed := _["result"].first[1]) is not None
        and observed.replace(b"\r\n", b"\n")
        == normalize(_["result"].before[0])
    ),
    # Second swap restores the original normalized tab text.
    lambda _: _["result"].second[0] == normalize(_["result"].before[0]),
    # Second swap restores the original normalized clipboard text.
    lambda _: (
        (original := _["result"].before[1]) is not None
        and (observed := _["result"].second[1]) is not None
        and observed.replace(b"\r\n", b"\n") == normalize(original)
    ),
)


# Both real commands must report successful execution.
@deal.ensure(_ROUND_TRIP[0], message="both swaps complete successfully")
# Observe the first direction from the original system clipboard.
@deal.ensure(_ROUND_TRIP[1], message="first swap restores clipboard to tab")
# Observe the other direction from the original document.
@deal.ensure(_ROUND_TRIP[2], message="first swap sends tab to clipboard")
# The second real command must restore the original document.
@deal.ensure(_ROUND_TRIP[3], message="second swap restores original tab")
# The second real command must restore the original clipboard.
@deal.ensure(_ROUND_TRIP[4], message="second swap restores original clipboard")
# Invoke the existing GUI command dispatcher twice, without manufacturing
# expected states or modifying the clipboard between operations.
def observe_round_trip(window: Scratchpad) -> RoundTrip:
    """Observe actual document and clipboard state across two swaps."""
    before = (window.editor.contents(), window.clipboard(None).payload)
    first_ok = window.perform("swap_clipboard")
    first = (window.editor.contents(), window.clipboard(None).payload)
    second_ok = window.perform("swap_clipboard")
    second = (window.editor.contents(), window.clipboard(None).payload)
    return RoundTrip(before, first, second, (first_ok, second_ok))


class SwapContractTests(WidgetTestCase):
    """Run the explicit round-trip contracts against native Qt widgets."""

    # Preserve the user's exact two-click case, reverse empty direction,
    # normalization, Unicode and NUL data, with shortcuts on and off.
    def test_native_round_trip_contracts(self) -> None:
        """Validate real swaps from both empty and nonempty initial states."""
        self.window.clipboard = clipboard_transfer
        for document, clipboard in (
            (b"test", b""),
            (b"", b"test"),
            (b"", b""),
            (b"old", b"new"),
            (b"  first\r\n second  ", b"\t next\rthird \n"),
            ("å中🙂".encode() + b"\x00", "é🙂".encode()),
        ):
            for shortcuts in (True, False):
                with self.subTest(
                    document=document, clipboard=clipboard, shortcuts=shortcuts
                ):
                    self.document(document)
                    self.window.shortcut_toggle.setChecked(shortcuts)
                    self.assertTrue(clipboard_transfer(
                        clipboard if clipboard else "clear"
                    ).verified)
                    result = observe_round_trip(self.window)
                    self.assertEqual(result.before[0], document)
                    self.assertIsNotNone(result.before[1])
                    self.assertEqual(
                        normalize(result.before[1] or b""),
                        normalize(clipboard),
                    )
                    self.assertEqual(result.second[0], normalize(document))

    # Falsify every explicit pair contract independently, including the
    # reported second-click loss and loss of the original clipboard.
    def test_round_trip_contract_negative_witnesses(self) -> None:
        """Use Deal's actual validators to reject false observations."""
        good = RoundTrip((b"test", b""), (b"", b"test"), (b"test", b""),
                         (True, True))
        checks = {
            contract.message: contract
            for contract in introspection_api.get_contracts(observe_round_trip)
            if isinstance(contract, Ensure)
        }
        witnesses = (
            ("both swaps complete successfully",
             replace(good, succeeded=(True, False))),
            ("first swap restores clipboard to tab",
             replace(good, first=(b"wrong", b"test"))),
            ("first swap sends tab to clipboard",
             replace(good, first=(b"", b"wrong"))),
            ("second swap restores original tab",
             replace(good, second=(b"", b""))),
            ("second swap restores original clipboard",
             replace(good, second=(b"test", b"wrong"))),
        )
        self.assertEqual(set(checks), {message for message, _ in witnesses})
        for message, invalid in witnesses:
            with self.subTest(message=message), self.assertRaises(
                runtime_deal.PostContractError
            ):
                validate_result(checks[message], (self.window,), invalid)

        # Deliberately simulate a lying dispatcher: the first call really
        # exchanges text, while the second claims success and does nothing.
        self.document(b"test")
        self.clipboard.data = b""
        perform = self.window.perform
        calls = 0

        # Run the genuine first command; do not perform the second one.
        def skip_second(action: str) -> bool:
            """Inject the reported symptom despite a claimed success."""
            nonlocal calls
            calls += 1
            return perform(action) if calls == 1 else True

        with (
            patch.object(self.window, "perform", side_effect=skip_second),
            self.assertRaisesRegex(
                runtime_deal.PostContractError, "second swap restores"
            ),
        ):
            _ = observe_round_trip(self.window)
        self.assertEqual(calls, 2)
        self.assertEqual(self.editor.contents(), b"")

    # Challenge each new production exchange postcondition using immutable
    # receipts, without executing a destructive incorrect implementation.
    def test_single_swap_receipt_negative_witnesses(self) -> None:
        """Reject incorrect write evidence and exact document contents."""
        good = SwapReceipt(
            b"test", b"", b"",
            ClipboardResult(True, True, b"test", True, False),
        )
        checks = {
            contract.message: contract
            for contract in introspection_api.get_contracts(swap)
            if isinstance(contract, Ensure)
        }
        witnesses = (
            ("swap receipt or explicit failure", True),
            (
                "swap clipboard write verified",
                replace(good, clipboard_after=ClipboardResult(
                    True, True, b"test", False, False
                )),
            ),
            (
                "swap clipboard retains text",
                replace(good, clipboard_after=ClipboardResult(
                    True, False, None, True, False
                )),
            ),
            (
                "swap outgoing matches original selection",
                replace(good, document_before=b"else"),
            ),
            (
                "swap restores outgoing text to clipboard",
                replace(good, clipboard_after=ClipboardResult(
                    True, True, b"else", True, False
                )),
            ),
            (
                "swap replaces with incoming text once",
                replace(good, document_after=b"test"),
            ),
        )
        for message, invalid in witnesses:
            with self.subTest(message=message), self.assertRaises(
                runtime_deal.PostContractError
            ):
                validate_result(
                    checks[message],
                    (self.window, self.editor, [(0, 4)], b"test"), invalid,
                )
        # An omitted selection interval is not a whole-document swap.
        with self.assertRaises(runtime_deal.PreContractError):
            _ = swap(self.window, self.editor, [], b"")

    # A nested native clipboard event may edit the same active document.
    # Do not apply the original range snapshot after either kind of change.
    def test_swap_rejects_reentrant_document_changes(self) -> None:
        """Preserve the edited tab if a clipboard callback changes bytes."""
        # Simulate a clipboard read that changes the live document.
        def read_during_edit() -> bytes:
            """Return text while introducing an intervening edit."""
            self.editor.replace_ranges([(0, 4)], b"new text")
            return b"incoming"

        # Simulate a successful write with an intervening edit.
        def write_during_edit(data: bytes) -> bool:
            """Keep the outgoing text but change the source page."""
            self.clipboard.data = data
            self.editor.replace_ranges([(0, 4)], b"new text")
            return True

        for phase in ("read", "write"):
            with self.subTest(phase=phase):
                self.document(b"test")
                self.clipboard.data = b"incoming"
                callback = (
                    read_during_edit if phase == "read" else write_during_edit
                )
                with patch.object(self.clipboard, phase, side_effect=callback):
                    self.assertFalse(self.action("swap_clipboard"))
                self.assertEqual(self.editor.contents(), b"new text")
                self.assertEqual(
                    self.clipboard.data,
                    b"incoming" if phase == "read" else b"test",
                )
