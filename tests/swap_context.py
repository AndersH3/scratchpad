# Observe independent native state that text swaps must not change.
"""Capture tab and editor context around both real swap sequences."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from itertools import pairwise
from typing import TypedDict, cast

import scratchpad_contracts as deal
import scratchpad_native_contracts as native
import scratchpad_window_invariants as wi
from scratchpad import Editor, Qt, QtWidgets, S, Scratchpad
from scratchpad_core import Range, normalize
from scratchpad_qt import STAY_ON_TOP
from tests.widget_fixture import MOUSE_CLICK


@dataclass(frozen=True)
class SwapTabs:
    """Actual membership and non-target text and selection snapshots."""

    pages: tuple[Editor, ...]
    index: int
    titles: tuple[str, ...]
    inactive_text: tuple[bytes, ...]
    inactive_ranges: tuple[tuple[Range, ...], ...]


@dataclass(frozen=True)
class SwapPolicy:
    """Actual per-page and window editing and display configuration."""

    zooms: tuple[int, ...]
    shortcut_toggle: bool
    editor_shortcuts: tuple[bool, ...]
    topmost: bool
    undo: tuple[int, ...]


@dataclass(frozen=True)
class SwapContext:
    """Native context excluding the intentionally modified tab text."""

    tabs: SwapTabs
    policy: SwapPolicy


class _ContextArgs(TypedDict):
    """Live window and immutable returned observation."""

    self: Scratchpad
    result: SwapContext


_CONTEXT_CHECKS: tuple[Callable[[_ContextArgs], bool], ...] = (
    # Record actual ordered live editor identities, not a prediction.
    lambda _: (
        _["result"].tabs.pages
        == tuple(
            _["self"].tabs.widget(i) for i in range(_["self"].tabs.count())
        )
    ),
    # Record actual active tab index, not a prediction.
    lambda _: _["result"].tabs.index == _["self"].tabs.currentIndex(),
    # Record actual tab titles, not a prediction.
    lambda _: (
        _["result"].tabs.titles
        == tuple(
            _["self"].tabs.tabText(i) for i in range(_["self"].tabs.count())
        )
    ),
    # Record actual inactive document bytes, not a prediction.
    lambda _: (
        _["result"].tabs.inactive_text
        == tuple(
            page.contents()
            for i, page in enumerate(_["result"].tabs.pages)
            if i != _["self"].tabs.currentIndex()
        )
    ),
    # Record actual inactive selection intervals, not a prediction.
    lambda _: (
        _["result"].tabs.inactive_ranges
        == tuple(
            tuple(page.raw_ranges())
            for i, page in enumerate(_["result"].tabs.pages)
            if i != _["self"].tabs.currentIndex()
        )
    ),
    # Record actual per-tab native zoom, not a prediction.
    lambda _: (
        _["result"].policy.zooms
        == tuple(
            page.SendScintilla(S.SCI_GETZOOM)
            for page in _["result"].tabs.pages
        )
    ),
    # Record actual toolbar shortcut mode, not a prediction.
    lambda _: (
        _["result"].policy.shortcut_toggle
        == _["self"].shortcut_toggle.isChecked()
    ),
    # Record actual per-editor shortcut mode, not a prediction.
    lambda _: (
        _["result"].policy.editor_shortcuts
        == tuple(page.shortcuts_enabled for page in _["result"].tabs.pages)
    ),
    # Record actual native window stacking flag, not a prediction.
    lambda _: (
        _["result"].policy.topmost
        == bool(_["self"].windowFlags() & STAY_ON_TOP)
    ),
    # Record actual per-editor undo collection, not a prediction.
    lambda _: (
        _["result"].policy.undo
        == tuple(
            page.SendScintilla(S.SCI_GETUNDOCOLLECTION)
            for page in _["result"].tabs.pages
        )
    ),
)


# Capture the actual ordered live editor identities.
@deal.ensure(
    _CONTEXT_CHECKS[0], message="snapshot ordered live editor identities"
)
# Capture the actual active tab index.
@deal.ensure(_CONTEXT_CHECKS[1], message="snapshot active tab index")
# Capture the actual tab titles.
@deal.ensure(_CONTEXT_CHECKS[2], message="snapshot tab titles")
# Capture the actual inactive document bytes.
@deal.ensure(_CONTEXT_CHECKS[3], message="snapshot inactive document bytes")
# Capture the actual inactive selection intervals.
@deal.ensure(
    _CONTEXT_CHECKS[4], message="snapshot inactive selection intervals"
)
# Capture the actual per-tab native zoom.
@deal.ensure(_CONTEXT_CHECKS[5], message="snapshot per-tab native zoom")
# Capture the actual toolbar shortcut mode.
@deal.ensure(_CONTEXT_CHECKS[6], message="snapshot toolbar shortcut mode")
# Capture the actual per-editor shortcut mode.
@deal.ensure(_CONTEXT_CHECKS[7], message="snapshot per-editor shortcut mode")
# Capture the actual native window stacking flag.
@deal.ensure(
    _CONTEXT_CHECKS[8], message="snapshot native window stacking flag"
)
# Capture the actual per-editor undo collection.
@deal.ensure(
    _CONTEXT_CHECKS[9], message="snapshot per-editor undo collection"
)
# A valid active tab must exist.
@deal.pre(wi.STATE[11], message="snapshot has a valid active tab")
# All native pages must still exist.
@deal.pre(wi.STATE[13], message="snapshot pages are live editors")
# Only the native owner thread may read the window.
@deal.pre(native.WIDGET_PRE[1], message="snapshot on window owner thread")
# Do not inspect a deleted SIP window.
@deal.pre(native.WIDGET_PRE[0], message="snapshot window is alive")
# A Qt application must exist before any native calls.
@deal.pre(native.APP_PRE[0], message="snapshot requires application")
# Observe immutable scalar/byte state plus references to the actual editors.
def capture_swap_context(self: Scratchpad) -> SwapContext:
    """Read live, non-target state without altering the window or clipboard."""
    pages = tuple(
        cast(Editor, self.tabs.widget(i)) for i in range(self.tabs.count())
    )
    index = self.tabs.currentIndex()
    return SwapContext(
        SwapTabs(
            pages,
            index,
            tuple(self.tabs.tabText(i) for i in range(self.tabs.count())),
            tuple(
                page.contents() for i, page in enumerate(pages) if i != index
            ),
            tuple(
                tuple(page.raw_ranges())
                for i, page in enumerate(pages)
                if i != index
            ),
        ),
        SwapPolicy(
            tuple(page.SendScintilla(S.SCI_GETZOOM) for page in pages),
            self.shortcut_toggle.isChecked(),
            tuple(page.shortcuts_enabled for page in pages),
            bool(self.windowFlags() & STAY_ON_TOP),
            tuple(
                page.SendScintilla(S.SCI_GETUNDOCOLLECTION) for page in pages
            ),
        ),
    )


# Each mutation independently falsifies just one recorded context dimension.
CONTEXT_CORRUPTIONS: tuple[
    tuple[str, Callable[[SwapContext], SwapContext]], ...
] = (
    (
        "ordered live editor identities",
        # Change only the pages field.
        lambda c: replace(
            c,
            tabs=replace(
                c.tabs,
                pages=c.tabs.pages[::-1] if len(c.tabs.pages) > 1 else (),
            ),
        ),
    ),
    (
        "active tab index",
        # Change only the index field.
        lambda c: replace(c, tabs=replace(c.tabs, index=-1)),
    ),
    (
        "tab titles",
        # Change only the titles field.
        lambda c: replace(
            c, tabs=replace(c.tabs, titles=("changed", *c.tabs.titles[1:]))
        ),
    ),
    (
        "inactive document bytes",
        # Change only the inactive_text field.
        lambda c: replace(
            c,
            tabs=replace(
                c.tabs, inactive_text=(b"changed", *c.tabs.inactive_text[1:])
            ),
        ),
    ),
    (
        "inactive selection intervals",
        # Change only the inactive_ranges field.
        lambda c: replace(
            c,
            tabs=replace(
                c.tabs,
                inactive_ranges=(((0, 0),), *c.tabs.inactive_ranges[1:]),
            ),
        ),
    ),
    (
        "per-tab native zoom",
        # Change only the zooms field.
        lambda c: replace(
            c,
            policy=replace(
                c.policy, zooms=(c.policy.zooms[0] + 1, *c.policy.zooms[1:])
            ),
        ),
    ),
    (
        "toolbar shortcut mode",
        # Change only the shortcut_toggle field.
        lambda c: replace(
            c,
            policy=replace(
                c.policy, shortcut_toggle=not c.policy.shortcut_toggle
            ),
        ),
    ),
    (
        "per-editor shortcut mode",
        # Change only the editor_shortcuts field.
        lambda c: replace(
            c,
            policy=replace(
                c.policy,
                editor_shortcuts=(
                    not c.policy.editor_shortcuts[0],
                    *c.policy.editor_shortcuts[1:],
                ),
            ),
        ),
    ),
    (
        "native window stacking flag",
        # Change only the topmost field.
        lambda c: replace(
            c, policy=replace(c.policy, topmost=not c.policy.topmost)
        ),
    ),
    (
        "per-editor undo collection",
        # Change only the undo field.
        lambda c: replace(
            c,
            policy=replace(
                c.policy, undo=(1 - c.policy.undo[0], *c.policy.undo[1:])
            ),
        ),
    ),
)


# Document bytes and observed clipboard text; None means nontext data.
SwapState = tuple[bytes, bytes | None]


@dataclass(frozen=True, kw_only=True)
class SwapSequence:
    """Native context from before, between and after both commands."""

    contexts: tuple[SwapContext, SwapContext, SwapContext]


class _SequenceArgs(TypedDict):
    """Shared observation receipt for both swap mechanisms."""

    result: SwapSequence


@dataclass(frozen=True)
class RoundTrip(SwapSequence):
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


_PRESERVATION: tuple[Callable[[_SequenceArgs], bool], ...] = (
    # Neither swap may change ordered live editor identities.
    lambda _: all(
        context.tabs.pages == _["result"].contexts[0].tabs.pages
        for context in _["result"].contexts[1:]
    ),
    # Neither swap may change active tab index.
    lambda _: all(
        context.tabs.index == _["result"].contexts[0].tabs.index
        for context in _["result"].contexts[1:]
    ),
    # Neither swap may change tab titles.
    lambda _: all(
        context.tabs.titles == _["result"].contexts[0].tabs.titles
        for context in _["result"].contexts[1:]
    ),
    # Neither swap may change inactive document bytes.
    lambda _: all(
        context.tabs.inactive_text
        == _["result"].contexts[0].tabs.inactive_text
        for context in _["result"].contexts[1:]
    ),
    # Neither swap may change inactive selection intervals.
    lambda _: all(
        context.tabs.inactive_ranges
        == _["result"].contexts[0].tabs.inactive_ranges
        for context in _["result"].contexts[1:]
    ),
    # Neither swap may change per-tab native zoom.
    lambda _: all(
        context.policy.zooms == _["result"].contexts[0].policy.zooms
        for context in _["result"].contexts[1:]
    ),
    # Neither swap may change toolbar shortcut mode.
    lambda _: all(
        context.policy.shortcut_toggle
        == _["result"].contexts[0].policy.shortcut_toggle
        for context in _["result"].contexts[1:]
    ),
    # Neither swap may change per-editor shortcut mode.
    lambda _: all(
        context.policy.editor_shortcuts
        == _["result"].contexts[0].policy.editor_shortcuts
        for context in _["result"].contexts[1:]
    ),
    # Neither swap may change native window stacking flag.
    lambda _: all(
        context.policy.topmost == _["result"].contexts[0].policy.topmost
        for context in _["result"].contexts[1:]
    ),
    # Neither swap may change per-editor undo collection.
    lambda _: all(
        context.policy.undo == _["result"].contexts[0].policy.undo
        for context in _["result"].contexts[1:]
    ),
)


# Both swaps preserve ordered live editor identities.
@deal.ensure(
    _PRESERVATION[0], message="preserve ordered live editor identities"
)
# Both swaps preserve active tab index.
@deal.ensure(_PRESERVATION[1], message="preserve active tab index")
# Both swaps preserve tab titles.
@deal.ensure(_PRESERVATION[2], message="preserve tab titles")
# Both swaps preserve inactive document bytes.
@deal.ensure(_PRESERVATION[3], message="preserve inactive document bytes")
# Both swaps preserve inactive selection intervals.
@deal.ensure(
    _PRESERVATION[4], message="preserve inactive selection intervals"
)
# Both swaps preserve per-tab native zoom.
@deal.ensure(_PRESERVATION[5], message="preserve per-tab native zoom")
# Both swaps preserve toolbar shortcut mode.
@deal.ensure(_PRESERVATION[6], message="preserve toolbar shortcut mode")
# Both swaps preserve per-editor shortcut mode.
@deal.ensure(_PRESERVATION[7], message="preserve per-editor shortcut mode")
# Both swaps preserve native window stacking flag.
@deal.ensure(_PRESERVATION[8], message="preserve native window stacking flag")
# Both swaps preserve per-editor undo collection.
@deal.ensure(_PRESERVATION[9], message="preserve per-editor undo collection")
# Both real commands must report successful execution.
@deal.ensure(_ROUND_TRIP[0], message="both swaps complete successfully")
# Observe the first direction from the original system clipboard.
@deal.ensure(_ROUND_TRIP[1], message="first swap restores clipboard to tab")
# Observe the other direction from the original document.
@deal.ensure(_ROUND_TRIP[2], message="first swap sends tab to clipboard")
# The second real command must restore the original document.
@deal.ensure(_ROUND_TRIP[3], message="second swap restores original tab")
# The second real command must restore the original clipboard.
@deal.ensure(
    _ROUND_TRIP[4], message="second swap restores original clipboard"
)
# Invoke the existing GUI command dispatcher twice, without manufacturing
# expected states or modifying the clipboard between operations.
def observe_round_trip(window: Scratchpad) -> RoundTrip:
    """Observe actual document and clipboard state across two swaps."""
    before_context = capture_swap_context(window)
    before = (window.editor.contents(), window.clipboard(None).payload)
    first_ok = window.perform("swap_clipboard")
    first_context = capture_swap_context(window)
    first = (window.editor.contents(), window.clipboard(None).payload)
    second_ok = window.perform("swap_clipboard")
    second_context = capture_swap_context(window)
    second = (window.editor.contents(), window.clipboard(None).payload)
    return RoundTrip(
        before,
        first,
        second,
        (first_ok, second_ok),
        contexts=(before_context, first_context, second_context),
    )


@dataclass(frozen=True)
class MixedSwap(SwapSequence):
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
        and _["result"].first[0]
        == (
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
        and payload.replace(b"\r\n", b"\n")
        == normalize(
            b"".join(
                _["result"].before[0][a:b] for a, b in _["result"].ranges
            )
        )
    ),
    # The second swap must move the original selected bytes into the tab,
    # not merely leave the unselected remainder there.
    lambda _: (
        _["result"].second[0]
        == normalize(
            b"".join(
                _["result"].before[0][a:b] for a, b in _["result"].ranges
            )
        )
    ),
    # The second clipboard receives the normalized intermediate document.
    lambda _: (
        (payload := _["result"].second[1]) is not None
        and payload.replace(b"\r\n", b"\n") == normalize(_["result"].first[0])
    ),
)


# Both swaps preserve ordered live editor identities.
@deal.ensure(
    _PRESERVATION[0], message="preserve ordered live editor identities"
)
# Both swaps preserve active tab index.
@deal.ensure(_PRESERVATION[1], message="preserve active tab index")
# Both swaps preserve tab titles.
@deal.ensure(_PRESERVATION[2], message="preserve tab titles")
# Both swaps preserve inactive document bytes.
@deal.ensure(_PRESERVATION[3], message="preserve inactive document bytes")
# Both swaps preserve inactive selection intervals.
@deal.ensure(
    _PRESERVATION[4], message="preserve inactive selection intervals"
)
# Both swaps preserve per-tab native zoom.
@deal.ensure(_PRESERVATION[5], message="preserve per-tab native zoom")
# Both swaps preserve toolbar shortcut mode.
@deal.ensure(_PRESERVATION[6], message="preserve toolbar shortcut mode")
# Both swaps preserve per-editor shortcut mode.
@deal.ensure(_PRESERVATION[7], message="preserve per-editor shortcut mode")
# Both swaps preserve native window stacking flag.
@deal.ensure(_PRESERVATION[8], message="preserve native window stacking flag")
# Both swaps preserve per-editor undo collection.
@deal.ensure(_PRESERVATION[9], message="preserve per-editor undo collection")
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
    before_context = capture_swap_context(window)
    before = (window.editor.contents(), window.clipboard(None).payload)
    ranges = tuple(window.editor.ranges())
    MOUSE_CLICK(window.buttons["swap_selected"], Qt.MouseButton.LeftButton)
    app.processEvents()
    first_context = capture_swap_context(window)
    first = (window.editor.contents(), window.clipboard(None).payload)
    MOUSE_CLICK(window.buttons["swap_clipboard"], Qt.MouseButton.LeftButton)
    app.processEvents()
    second_context = capture_swap_context(window)
    second = (window.editor.contents(), window.clipboard(None).payload)
    return MixedSwap(
        before,
        ranges,
        first,
        second,
        contexts=(before_context, first_context, second_context),
    )
