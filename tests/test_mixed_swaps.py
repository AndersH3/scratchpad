# Native mixed-swap regressions and Deal contracts for observed toolbar clicks.
"""Check Swap Selected followed by Swap Clipboard on real Qt widgets."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from itertools import pairwise
from typing import TypedDict

import deal as runtime_deal
from deal.introspection import Ensure

import scratchpad_contracts as deal
from scratchpad import Qt, QtWidgets, Scratchpad, clipboard_transfer
from scratchpad_core import Range, normalize
from tests.test_contracts import introspection_api, validate_result
from tests.test_swap_contracts import SwapState
from tests.widget_fixture import MOUSE_CLICK, WidgetTestCase


@dataclass(frozen=True)
class MixedSwap:
    """Observed before/after states across the two different swap buttons."""

    before: SwapState
    ranges: tuple[Range, ...]
    first: SwapState
    second: SwapState


class _MixedArgs(TypedDict):
    """Namespace for the observed mixed-button postconditions."""

    result: MixedSwap


_MIXED: tuple[Callable[[_MixedArgs], bool], ...] = (
    # The sequence requires a nonempty selection and textual clipboard.
    lambda _: bool(_["result"].ranges) and _["result"].before[1] is not None,
    # Swap Selected replaces only selected intervals, inserting the old
    # clipboard once and preserving the order of all unselected bytes.
    lambda _: (
        (old := _["result"].before[1]) is not None
        and bool(ranges := _["result"].ranges)
        and _["result"].first[0] == (
            _["result"].before[0][:ranges[0][0]]
            + normalize(old)
            + b"".join(
                _["result"].before[0][left[1]:right[0]]
                for left, right in pairwise(ranges)
            )
            + _["result"].before[0][ranges[-1][1]:]
        )
    ),
    # The first clipboard receives exactly the normalized selected bytes.
    lambda _: (
        (payload := _["result"].first[1]) is not None
        and payload.replace(b"\r\n", b"\n") == normalize(b"".join(
            _["result"].before[0][a:b] for a, b in _["result"].ranges
        ))
    ),
    # The second swap must move the original selected bytes into the tab,
    # not merely leave the unselected remainder there.
    lambda _: _["result"].second[0] == normalize(b"".join(
        _["result"].before[0][a:b] for a, b in _["result"].ranges
    )),
    # The second clipboard receives the normalized intermediate document.
    lambda _: (
        (payload := _["result"].second[1]) is not None
        and payload.replace(b"\r\n", b"\n")
        == normalize(_["result"].first[0])
    ),
)


# The test has a meaningful selected-text exchange domain.
@deal.ensure(_MIXED[0], message="mixed swap begins with selection and text")
# Verify the actual first document, including the retained unselected bytes.
@deal.ensure(_MIXED[1], message="selected swap replaces selected ranges once")
# Verify the native clipboard after the first operation.
@deal.ensure(
    _MIXED[2], message="selected swap sends selected text to clipboard"
)
# Verify the actual document after the second operation.
@deal.ensure(_MIXED[3], message="whole swap restores selected text to tab")
# Verify the native clipboard after the second operation.
@deal.ensure(
    _MIXED[4], message="whole swap sends intermediate tab to clipboard"
)
# Observe two genuine toolbar clicks, processing pending GUI events before
# each observation so the intermediate state is not only predicted.
def observe_mixed_swap(
    window: Scratchpad, app: QtWidgets.QApplication
) -> MixedSwap:
    """Observe the selected-then-whole swap sequence on one active tab."""
    before = (window.editor.contents(), window.clipboard(None).payload)
    ranges = tuple(window.editor.ranges())
    MOUSE_CLICK(window.buttons["swap_selected"], Qt.MouseButton.LeftButton)
    app.processEvents()
    first = (window.editor.contents(), window.clipboard(None).payload)
    MOUSE_CLICK(window.buttons["swap_clipboard"], Qt.MouseButton.LeftButton)
    app.processEvents()
    second = (window.editor.contents(), window.clipboard(None).payload)
    return MixedSwap(before, ranges, first, second)


class MixedSwapTests(WidgetTestCase):
    """Exercise the mixed swap sequence using the actual native clipboard."""

    # Cover the reported asymmetric text, plus a nonempty incoming value,
    # disjoint selections and UTF-8 text, with shortcut mode on and off.
    def test_native_selected_then_whole(self) -> None:
        """Both mixed swap buttons exchange the expected document bytes."""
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
                    self.assertTrue(clipboard_transfer(
                        incoming if incoming else "clear"
                    ).verified)
                    self.document(document, ranges)
                    result = observe_mixed_swap(self.window, self.app)
                    self.assertEqual(result.before, (document, incoming))
                    self.assertEqual(result.first, (first, second))
                    self.assertEqual(result.second, (second, first))

    # Challenge every postcondition separately; the reported symptom must
    # fail the second document validator even if the first swap worked.
    def test_mixed_swap_contract_negative_witnesses(self) -> None:
        """Deal rejects a bad intermediate or final observed swap state."""
        good = MixedSwap(
            (b"testtset", b""), ((4, 8),),
            (b"test", b"tset"), (b"tset", b"test"),
        )
        checks = {
            contract.message: contract
            for contract in introspection_api.get_contracts(observe_mixed_swap)
            if isinstance(contract, Ensure)
        }
        witnesses = (
            ("mixed swap begins with selection and text",
             replace(good, ranges=())),
            ("selected swap replaces selected ranges once",
             replace(good, first=(b"wrong", b"tset"))),
            ("selected swap sends selected text to clipboard",
             replace(good, first=(b"test", b"test"))),
            ("whole swap restores selected text to tab",
             replace(good, second=(b"test", b"test"))),
            ("whole swap sends intermediate tab to clipboard",
             replace(good, second=(b"tset", b"wrong"))),
        )
        self.assertEqual(set(checks), {message for message, _ in witnesses})
        for message, invalid in witnesses:
            with self.subTest(message=message), self.assertRaises(
                runtime_deal.PostContractError
            ):
                validate_result(
                    checks[message], (self.window, self.app), invalid
                )
