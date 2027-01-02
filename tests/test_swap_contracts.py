# Whole-tab and mixed-swap native regressions and negative witnesses.
"""Verify native swap sequences and their independent evidence contracts."""

from collections.abc import Callable
from dataclasses import replace
from typing import TypedDict, cast
from unittest.mock import patch

import deal as runtime_deal
from deal.introspection import Ensure, Pre

import scratchpad_contracts as deal
from scratchpad import Scratchpad, clipboard_transfer
from scratchpad_clipboard import ClipboardResult
from scratchpad_core import normalize
from scratchpad_swap_evidence import SwapReceipt
from scratchpad_transactions import swap
from tests.swap_context import (
    CONTEXT_CORRUPTIONS,
    MixedSwap,
    RoundTrip,
    capture_swap_context,
    observe_mixed_swap,
    observe_round_trip,
)
from tests.test_contracts import introspection_api, validate_result
from tests.widget_fixture import WidgetTestCase


class _WitnessArgs(TypedDict):
    """Completed negative controls of either swap regression."""

    self: "SwapContractTests | MixedSwapTests"


_WITNESS_CHECKS: tuple[Callable[[_WitnessArgs], bool], ...] = (
    # The original negative witness for both swaps complete successfully ran.
    lambda _: (
        _["self"].rejected_witnesses.count("both swaps complete successfully")
        == 1
    ),
    # The original negative witness for first swap restores clipboard to tab
    # ran.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "first swap restores clipboard to tab"
        )
        == 1
    ),
    # The original negative witness for first swap sends tab to clipboard ran.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "first swap sends tab to clipboard"
        )
        == 1
    ),
    # The original negative witness for second swap restores original tab ran.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "second swap restores original tab"
        )
        == 1
    ),
    # The original negative witness for second swap restores original clipboard
    # ran.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "second swap restores original clipboard"
        )
        == 1
    ),
)


_CONTEXT_WITNESSES: tuple[Callable[[_WitnessArgs], bool], ...] = (
    # Both intermediate and final corruptions of ordered live editor identities
    # failed.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "preserve ordered live editor identities"
        )
        == 2
    ),
    # Both intermediate and final corruptions of active tab index failed.
    lambda _: (
        _["self"].rejected_witnesses.count("preserve active tab index") == 2
    ),
    # Both intermediate and final corruptions of tab titles failed.
    lambda _: _["self"].rejected_witnesses.count("preserve tab titles") == 2,
    # Both intermediate and final corruptions of inactive document bytes
    # failed.
    lambda _: (
        _["self"].rejected_witnesses.count("preserve inactive document bytes")
        == 2
    ),
    # Both intermediate and final corruptions of inactive selection intervals
    # failed.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "preserve inactive selection intervals"
        )
        == 2
    ),
    # Both intermediate and final corruptions of per-tab native zoom failed.
    lambda _: (
        _["self"].rejected_witnesses.count("preserve per-tab native zoom")
        == 2
    ),
    # Both intermediate and final corruptions of toolbar shortcut mode failed.
    lambda _: (
        _["self"].rejected_witnesses.count("preserve toolbar shortcut mode")
        == 2
    ),
    # Both intermediate and final corruptions of per-editor shortcut mode
    # failed.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "preserve per-editor shortcut mode"
        )
        == 2
    ),
    # Both intermediate and final corruptions of native window stacking flag
    # failed.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "preserve native window stacking flag"
        )
        == 2
    ),
    # Both intermediate and final corruptions of per-editor undo collection
    # failed.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "preserve per-editor undo collection"
        )
        == 2
    ),
)


class _SnapshotWitnessArgs(TypedDict):
    """Completed native snapshot controls of the round-trip test."""

    self: "SwapContractTests"


_SNAPSHOT_WITNESSES: tuple[Callable[[_SnapshotWitnessArgs], bool], ...] = (
    # The real ordered live editor identities validator accepted good and
    # rejected bad.
    lambda _: (
        "snapshot ordered live editor identities"
        in _["self"].snapshot_rejected
    ),
    # The real active tab index validator accepted good and rejected bad.
    lambda _: "snapshot active tab index" in _["self"].snapshot_rejected,
    # The real tab titles validator accepted good and rejected bad.
    lambda _: "snapshot tab titles" in _["self"].snapshot_rejected,
    # The real inactive document bytes validator accepted good and rejected
    # bad.
    lambda _: (
        "snapshot inactive document bytes" in _["self"].snapshot_rejected
    ),
    # The real inactive selection intervals validator accepted good and
    # rejected bad.
    lambda _: (
        "snapshot inactive selection intervals" in _["self"].snapshot_rejected
    ),
    # The real per-tab native zoom validator accepted good and rejected bad.
    lambda _: "snapshot per-tab native zoom" in _["self"].snapshot_rejected,
    # The real toolbar shortcut mode validator accepted good and rejected bad.
    lambda _: "snapshot toolbar shortcut mode" in _["self"].snapshot_rejected,
    # The real per-editor shortcut mode validator accepted good and rejected
    # bad.
    lambda _: (
        "snapshot per-editor shortcut mode" in _["self"].snapshot_rejected
    ),
    # The real native window stacking flag validator accepted good and rejected
    # bad.
    lambda _: (
        "snapshot native window stacking flag" in _["self"].snapshot_rejected
    ),
    # The real per-editor undo collection validator accepted good and rejected
    # bad.
    lambda _: (
        "snapshot per-editor undo collection" in _["self"].snapshot_rejected
    ),
    # Independently validate the real prerequisite: snapshot has a valid active
    # tab.
    lambda _: (
        "snapshot has a valid active tab" in _["self"].snapshot_accepted
    ),
    # Independently validate the real prerequisite: snapshot pages are live
    # editors.
    lambda _: (
        "snapshot pages are live editors" in _["self"].snapshot_accepted
    ),
    # Independently validate the real prerequisite: snapshot on window owner
    # thread.
    lambda _: (
        "snapshot on window owner thread" in _["self"].snapshot_accepted
    ),
    # Independently validate the real prerequisite: snapshot window is alive.
    lambda _: "snapshot window is alive" in _["self"].snapshot_accepted,
    # Independently validate the real prerequisite: snapshot requires
    # application.
    lambda _: "snapshot requires application" in _["self"].snapshot_accepted,
)


class SwapContractTests(WidgetTestCase):
    """Run the explicit round-trip contracts against native Qt widgets."""

    rejected_witnesses: tuple[str, ...] = ()
    snapshot_rejected: frozenset[str] = frozenset()
    snapshot_accepted: frozenset[str] = frozenset()

    # Preserve the user's exact two-click case, reverse empty direction,
    # normalization, Unicode and NUL data, with shortcuts on and off.
    def test_native_round_trip_contracts(self) -> None:
        """Validate real swaps from both empty and nonempty initial states."""
        self.document(b"spectator", [(1, 4)])
        self.assertTrue(self.action("zoom_in"))
        self.assertTrue(self.action("create_tab"))
        self.assertTrue(self.action("zoom_out"))
        self.assertTrue(self.action("always_on_top"))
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
                    document=document,
                    clipboard=clipboard,
                    shortcuts=shortcuts,
                ):
                    self.document(document)
                    self.window.shortcut_toggle.setChecked(shortcuts)
                    self.assertTrue(
                        clipboard_transfer(
                            clipboard if clipboard else "clear"
                        ).verified
                    )
                    result = observe_round_trip(self.window)
                    self.assertEqual(result.before[0], document)
                    self.assertIsNotNone(result.before[1])
                    self.assertEqual(
                        normalize(result.before[1] or b""),
                        normalize(clipboard),
                    )
                    self.assertEqual(result.second[0], normalize(document))

    # Require completed negative control: both swaps complete successfully.
    @deal.ensure(
        _WITNESS_CHECKS[0], message="reject both swaps complete successfully"
    )
    # Require completed negative control: first swap restores clipboard to tab.
    @deal.ensure(
        _WITNESS_CHECKS[1],
        message="reject first swap restores clipboard to tab",
    )
    # Require completed negative control: first swap sends tab to clipboard.
    @deal.ensure(
        _WITNESS_CHECKS[2], message="reject first swap sends tab to clipboard"
    )
    # Require completed negative control: second swap restores original tab.
    @deal.ensure(
        _WITNESS_CHECKS[3], message="reject second swap restores original tab"
    )
    # Require completed negative control: second swap restores original
    # clipboard.
    @deal.ensure(
        _WITNESS_CHECKS[4],
        message="reject second swap restores original clipboard",
    )
    # Require completed negative control: preserve ordered live editor
    # identities.
    @deal.ensure(
        _CONTEXT_WITNESSES[0],
        message="reject preserve ordered live editor identities",
    )
    # Require completed negative control: preserve active tab index.
    @deal.ensure(
        _CONTEXT_WITNESSES[1], message="reject preserve active tab index"
    )
    # Require completed negative control: preserve tab titles.
    @deal.ensure(_CONTEXT_WITNESSES[2], message="reject preserve tab titles")
    # Require completed negative control: preserve inactive document bytes.
    @deal.ensure(
        _CONTEXT_WITNESSES[3],
        message="reject preserve inactive document bytes",
    )
    # Require completed negative control: preserve inactive selection
    # intervals.
    @deal.ensure(
        _CONTEXT_WITNESSES[4],
        message="reject preserve inactive selection intervals",
    )
    # Require completed negative control: preserve per-tab native zoom.
    @deal.ensure(
        _CONTEXT_WITNESSES[5], message="reject preserve per-tab native zoom"
    )
    # Require completed negative control: preserve toolbar shortcut mode.
    @deal.ensure(
        _CONTEXT_WITNESSES[6], message="reject preserve toolbar shortcut mode"
    )
    # Require completed negative control: preserve per-editor shortcut mode.
    @deal.ensure(
        _CONTEXT_WITNESSES[7],
        message="reject preserve per-editor shortcut mode",
    )
    # Require completed negative control: preserve native window stacking flag.
    @deal.ensure(
        _CONTEXT_WITNESSES[8],
        message="reject preserve native window stacking flag",
    )
    # Require completed negative control: preserve per-editor undo collection.
    @deal.ensure(
        _CONTEXT_WITNESSES[9],
        message="reject preserve per-editor undo collection",
    )
    # Falsify every explicit pair contract independently, including the
    # reported second-click loss and loss of the original clipboard.
    def test_round_trip_contract_negative_witnesses(self) -> None:
        """Use Deal's actual validators to reject false observations."""
        self.rejected_witnesses = ()
        context = capture_swap_context(self.window)
        good = RoundTrip(
            (b"test", b""),
            (b"", b"test"),
            (b"test", b""),
            (True, True),
            contexts=(context, context, context),
        )
        checks = {
            contract.message: contract
            for contract in introspection_api.get_contracts(
                observe_round_trip
            )
            if isinstance(contract, Ensure)
        }
        witnesses = (
            (
                "both swaps complete successfully",
                replace(good, succeeded=(True, False)),
            ),
            (
                "first swap restores clipboard to tab",
                replace(good, first=(b"wrong", b"test")),
            ),
            (
                "first swap sends tab to clipboard",
                replace(good, first=(b"", b"wrong")),
            ),
            (
                "second swap restores original tab",
                replace(good, second=(b"", b"")),
            ),
            (
                "second swap restores original clipboard",
                replace(good, second=(b"test", b"wrong")),
            ),
        )
        witnesses += tuple(
            (f"preserve {label}", replace(good, contexts=states))
            for label, corrupt in CONTEXT_CORRUPTIONS
            for states in (
                (context, corrupt(context), context),
                (context, context, corrupt(context)),
            )
        )
        self.assertEqual(set(checks), {message for message, _ in witnesses})
        for message, invalid in witnesses:
            with self.subTest(message=message):
                with self.assertRaises(runtime_deal.PostContractError):
                    validate_result(checks[message], (self.window,), invalid)
                self.rejected_witnesses += (message,)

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

    # Require completed observation check: snapshot ordered live editor
    # identities.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[0],
        message="verify snapshot ordered live editor identities",
    )
    # Require completed observation check: snapshot active tab index.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[1],
        message="verify snapshot active tab index",
    )
    # Require completed observation check: snapshot tab titles.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[2],
        message="verify snapshot tab titles",
    )
    # Require completed observation check: snapshot inactive document bytes.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[3],
        message="verify snapshot inactive document bytes",
    )
    # Require completed observation check: snapshot inactive selection
    # intervals.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[4],
        message="verify snapshot inactive selection intervals",
    )
    # Require completed observation check: snapshot per-tab native zoom.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[5],
        message="verify snapshot per-tab native zoom",
    )
    # Require completed observation check: snapshot toolbar shortcut mode.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[6],
        message="verify snapshot toolbar shortcut mode",
    )
    # Require completed observation check: snapshot per-editor shortcut mode.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[7],
        message="verify snapshot per-editor shortcut mode",
    )
    # Require completed observation check: snapshot native window stacking
    # flag.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[8],
        message="verify snapshot native window stacking flag",
    )
    # Require completed observation check: snapshot per-editor undo collection.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[9],
        message="verify snapshot per-editor undo collection",
    )
    # Require completed observation check: snapshot has a valid active tab.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[10],
        message="verify snapshot has a valid active tab",
    )
    # Require completed observation check: snapshot pages are live editors.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[11],
        message="verify snapshot pages are live editors",
    )
    # Require completed observation check: snapshot on window owner thread.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[12],
        message="verify snapshot on window owner thread",
    )
    # Require completed observation check: snapshot window is alive.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[13],
        message="verify snapshot window is alive",
    )
    # Require completed observation check: snapshot requires application.
    @deal.ensure(
        _SNAPSHOT_WITNESSES[14],
        message="verify snapshot requires application",
    )
    # Verify snapshot validators against a real multi-page native window.
    def test_context_snapshot_negative_witnesses(self) -> None:
        """Reject a false observation of each independent native property."""
        self.snapshot_rejected = frozenset()
        self.snapshot_accepted = frozenset()
        self.document(b"spectator", [(1, 4)])
        self.assertTrue(self.action("create_tab"))
        context = capture_swap_context(self.window)
        snapshot_checks = {
            contract.message: contract
            for contract in introspection_api.get_contracts(
                capture_swap_context
            )
            if isinstance(contract, Ensure)
        }
        self.assertEqual(
            set(snapshot_checks),
            {f"snapshot {label}" for label, _ in CONTEXT_CORRUPTIONS},
        )
        for label, corrupt in CONTEXT_CORRUPTIONS:
            message = f"snapshot {label}"
            with self.subTest(snapshot=label):
                contract = snapshot_checks[message]
                validate_result(contract, (self.window,), context)
                with self.assertRaises(runtime_deal.PostContractError):
                    validate_result(
                        contract,
                        (self.window,),
                        corrupt(context),
                    )
                self.snapshot_rejected |= frozenset((message,))
        for contract in introspection_api.get_contracts(capture_swap_context):
            if isinstance(contract, Pre):
                # Bind the real upstream validator's untyped call signature.
                validate = cast(
                    Callable[[Scratchpad], None], contract.validate
                )
                validate(self.window)
                if contract.message is None:
                    self.fail("Snapshot precondition has no diagnostic label")
                self.snapshot_accepted |= frozenset((contract.message,))

    # Challenge each new production exchange postcondition using immutable
    # receipts, without executing a destructive incorrect implementation.
    def test_single_swap_receipt_negative_witnesses(self) -> None:
        """Reject incorrect write evidence and exact document contents."""
        good = SwapReceipt(
            b"test",
            b"",
            b"",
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
                replace(
                    good,
                    clipboard_after=ClipboardResult(
                        True, True, b"test", False, False
                    ),
                ),
            ),
            (
                "swap clipboard retains text",
                replace(
                    good,
                    clipboard_after=ClipboardResult(
                        True, False, None, True, False
                    ),
                ),
            ),
            (
                "swap outgoing matches original selection",
                replace(good, document_before=b"else"),
            ),
            (
                "swap restores outgoing text to clipboard",
                replace(
                    good,
                    clipboard_after=ClipboardResult(
                        True, True, b"else", True, False
                    ),
                ),
            ),
            (
                "swap replaces with incoming text once",
                replace(good, document_after=b"test"),
            ),
        )
        for message, invalid in witnesses:
            with (
                self.subTest(message=message),
                self.assertRaises(runtime_deal.PostContractError),
            ):
                validate_result(
                    checks[message],
                    (self.window, self.editor, [(0, 4)], b"test"),
                    invalid,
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
                with patch.object(
                    self.clipboard, phase, side_effect=callback
                ):
                    self.assertFalse(self.action("swap_clipboard"))
                self.assertEqual(self.editor.contents(), b"new text")
                self.assertEqual(
                    self.clipboard.data,
                    b"incoming" if phase == "read" else b"test",
                )


_MIXED_WITNESS_CHECKS: tuple[Callable[[_WitnessArgs], bool], ...] = (
    # The original negative witness for mixed swap begins with selection and
    # text ran.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "mixed swap begins with selection and text"
        )
        == 1
    ),
    # The original negative witness for selected swap replaces selected ranges
    # once ran.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "selected swap replaces selected ranges once"
        )
        == 1
    ),
    # The original negative witness for selected swap sends selected text to
    # clipboard ran.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "selected swap sends selected text to clipboard"
        )
        == 1
    ),
    # The original negative witness for whole swap restores selected text to
    # tab ran.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "whole swap restores selected text to tab"
        )
        == 1
    ),
    # The original negative witness for whole swap sends intermediate tab to
    # clipboard ran.
    lambda _: (
        _["self"].rejected_witnesses.count(
            "whole swap sends intermediate tab to clipboard"
        )
        == 1
    ),
)


class MixedSwapTests(WidgetTestCase):
    """Exercise the mixed swap sequence using the actual native clipboard."""

    rejected_witnesses: tuple[str, ...] = ()

    # Cover the reported asymmetric text, plus a nonempty incoming value,
    # disjoint selections and UTF-8 text, with shortcut mode on and off.
    def test_native_selected_then_whole(self) -> None:
        """Both mixed swap buttons exchange the expected document bytes."""
        self.document(b"spectator", [(1, 4)])
        self.assertTrue(self.action("zoom_in"))
        self.assertTrue(self.action("create_tab"))
        self.assertTrue(self.action("zoom_out"))
        self.assertTrue(self.action("always_on_top"))
        self.window.clipboard = clipboard_transfer
        for document, ranges, incoming, first, second in (
            (b"testtset", [(4, 8)], b"", b"test", b"tset"),
            (b"testtset", [(4, 8)], b"XY", b"testXY", b"tset"),
            (b"ab12cd34ef", [(2, 4), (6, 8)], b"X", b"abXcdef", b"1234"),
            ("å中🙂".encode(), [(2, 5)], b"", "å🙂".encode(), "中".encode()),
        ):
            for shortcuts in (True, False):
                with self.subTest(document=document, shortcuts=shortcuts):
                    self.window.shortcut_toggle.setChecked(shortcuts)
                    # Clear or populate the actual clipboard before selecting.
                    self.assertTrue(
                        clipboard_transfer(
                            incoming if incoming else "clear"
                        ).verified
                    )
                    self.document(document, ranges)
                    result = observe_mixed_swap(self.window, self.app)
                    self.assertEqual(result.before, (document, incoming))
                    self.assertEqual(result.first, (first, second))
                    self.assertEqual(result.second, (second, first))

    # Require completed negative control: mixed swap begins with selection and
    # text.
    @deal.ensure(
        _MIXED_WITNESS_CHECKS[0],
        message="reject mixed swap begins with selection and text",
    )
    # Require completed negative control: selected swap replaces selected
    # ranges once.
    @deal.ensure(
        _MIXED_WITNESS_CHECKS[1],
        message="reject selected swap replaces selected ranges once",
    )
    # Require completed negative control: selected swap sends selected text to
    # clipboard.
    @deal.ensure(
        _MIXED_WITNESS_CHECKS[2],
        message="reject selected swap sends selected text to clipboard",
    )
    # Require completed negative control: whole swap restores selected text to
    # tab.
    @deal.ensure(
        _MIXED_WITNESS_CHECKS[3],
        message="reject whole swap restores selected text to tab",
    )
    # Require completed negative control: whole swap sends intermediate tab to
    # clipboard.
    @deal.ensure(
        _MIXED_WITNESS_CHECKS[4],
        message="reject whole swap sends intermediate tab to clipboard",
    )
    # Require completed negative control: preserve ordered live editor
    # identities.
    @deal.ensure(
        _CONTEXT_WITNESSES[0],
        message="reject preserve ordered live editor identities",
    )
    # Require completed negative control: preserve active tab index.
    @deal.ensure(
        _CONTEXT_WITNESSES[1], message="reject preserve active tab index"
    )
    # Require completed negative control: preserve tab titles.
    @deal.ensure(_CONTEXT_WITNESSES[2], message="reject preserve tab titles")
    # Require completed negative control: preserve inactive document bytes.
    @deal.ensure(
        _CONTEXT_WITNESSES[3],
        message="reject preserve inactive document bytes",
    )
    # Require completed negative control: preserve inactive selection
    # intervals.
    @deal.ensure(
        _CONTEXT_WITNESSES[4],
        message="reject preserve inactive selection intervals",
    )
    # Require completed negative control: preserve per-tab native zoom.
    @deal.ensure(
        _CONTEXT_WITNESSES[5], message="reject preserve per-tab native zoom"
    )
    # Require completed negative control: preserve toolbar shortcut mode.
    @deal.ensure(
        _CONTEXT_WITNESSES[6], message="reject preserve toolbar shortcut mode"
    )
    # Require completed negative control: preserve per-editor shortcut mode.
    @deal.ensure(
        _CONTEXT_WITNESSES[7],
        message="reject preserve per-editor shortcut mode",
    )
    # Require completed negative control: preserve native window stacking flag.
    @deal.ensure(
        _CONTEXT_WITNESSES[8],
        message="reject preserve native window stacking flag",
    )
    # Require completed negative control: preserve per-editor undo collection.
    @deal.ensure(
        _CONTEXT_WITNESSES[9],
        message="reject preserve per-editor undo collection",
    )
    # Challenge every postcondition separately; the reported symptom must
    # fail the second document validator even if the first swap worked.
    def test_mixed_swap_contract_negative_witnesses(self) -> None:
        """Deal rejects a bad intermediate or final observed swap state."""
        self.rejected_witnesses = ()
        context = capture_swap_context(self.window)
        good = MixedSwap(
            (b"testtset", b""),
            ((4, 8),),
            (b"test", b"tset"),
            (b"tset", b"test"),
            contexts=(context, context, context),
        )
        checks = {
            contract.message: contract
            for contract in introspection_api.get_contracts(
                observe_mixed_swap
            )
            if isinstance(contract, Ensure)
        }
        witnesses = (
            (
                "mixed swap begins with selection and text",
                replace(good, ranges=()),
            ),
            (
                "selected swap replaces selected ranges once",
                replace(good, first=(b"wrong", b"tset")),
            ),
            (
                "selected swap sends selected text to clipboard",
                replace(good, first=(b"test", b"test")),
            ),
            (
                "whole swap restores selected text to tab",
                replace(good, second=(b"test", b"test")),
            ),
            (
                "whole swap sends intermediate tab to clipboard",
                replace(good, second=(b"tset", b"wrong")),
            ),
        )
        witnesses += tuple(
            (f"preserve {label}", replace(good, contexts=states))
            for label, corrupt in CONTEXT_CORRUPTIONS
            for states in (
                (context, corrupt(context), context),
                (context, context, corrupt(context)),
            )
        )
        self.assertEqual(set(checks), {message for message, _ in witnesses})
        for message, invalid in witnesses:
            with self.subTest(message=message):
                with self.assertRaises(runtime_deal.PostContractError):
                    validate_result(
                        checks[message], (self.window, self.app), invalid
                    )
                self.rejected_witnesses += (message,)
