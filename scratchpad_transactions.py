# Clipboard transactions on the active native editor.

"""Keep clipboard I/O and selection mutation separate from toolbar policy."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple, TypedDict, cast

import scratchpad_contracts as deal
import scratchpad_native_contracts as native
import scratchpad_window_contracts as window_contracts
import scratchpad_window_invariants as wi
from scratchpad_clipboard import verified_text_write
from scratchpad_core import Range, normalize, selection_bytes, union_ranges
from scratchpad_editor import Editor
from scratchpad_qt import S
from scratchpad_swap_evidence import (
    COPY_EVIDENCE,
    PASTE_EVIDENCE,
    SWAP_EVIDENCE,
    CopyReceipt,
    CutEvidence,
    PasteReceipt,
    SwapReceipt,
    SwapSelectionEvidence,
)

if TYPE_CHECKING:
    from scratchpad_types import TransactionWindow

SELECTION_REQUIRED = frozenset(
    {"cut", "copy", "delete_selected", "swap_selected"}
)


# Origin belongs to the scratchpad tabs.
@deal.pre(wi.ORIGIN[0], message="origin belongs to the scratchpad tabs")
# Origin is the active page at dispatch.
@deal.pre(wi.ORIGIN[1], message="origin is the active page at dispatch")
# Clipboard transaction has a transfer operation.
@deal.pre(
    wi.ORIGIN[2], message="clipboard transaction has a transfer operation"
)
# Origin document uses UTF-8 byte coordinates.
@deal.pre(wi.ORIGIN[3], message="origin document uses UTF-8 byte coordinates")
# Origin native undo collection is disabled.
@deal.pre(wi.ORIGIN[4], message="origin native undo collection is disabled")
# Successful editing route preserves origin.
@deal.ensure(
    wi.SELECTION[1], message="successful editing route preserves origin"
)
# Successful editing route collapses selection.
@deal.ensure(
    wi.SELECTION[2], message="successful editing route collapses selection"
)
# Successful editing route retains one caret.
@deal.ensure(
    wi.SELECTION[3], message="successful editing route retains one caret"
)
# Explicit Boolean command outcome.
@deal.ensure(
    native.OUTCOME_POST[0], message="explicit Boolean command outcome"
)
# Selection command name is textual.
@deal.pre(
    window_contracts.WINDOW_SELECTION_PREDICATES[0],
    message="selection command name is textual",
)
# Only its native owner thread may inspect the editor.
@deal.pre(
    native.ORIGIN_PRE[1],
    message="originating editor belongs to the current Qt thread",
)
# Avoid stale native pages during clipboard command orchestration.
@deal.pre(
    native.ORIGIN_PRE[0], message="originating native editor is alive"
)
# Prevent accesses from the wrong Qt thread.
@deal.pre(
    native.WIDGET_PRE[1],
    message="native widget belongs to the calling Qt thread",
)
# Reject a destroyed SIP wrapper before other native method calls.
@deal.pre(native.WIDGET_PRE[0], message="native widget is still alive")
# Native widget calls require a GUI application.
@deal.pre(native.APP_PRE[0], message="Qt application exists")
# Route range-based commands through the originating editor snapshot.
def perform_selection_action(
    self: TransactionWindow, editor: Editor, action: str
) -> bool:
    """Apply a selection command or paste in the originating editor."""
    ranges = editor.ranges()
    if action in SELECTION_REQUIRED and not ranges:
        return False
    if action == "delete_selected":
        editor.replace_ranges(ranges, b"")
        return True
    if action in ("cut", "copy"):
        return _copy_selection(
            self, editor, ranges, cut=action == "cut"
        ) is not None
    if action == "paste":
        return _paste(self, editor, ranges) is not None
    if action == "swap_selected":
        return swap(
            self, editor, ranges, selection_bytes(editor.contents(), ranges),
            selected=True,
        ) is not None
    raise ValueError("Unknown scratchpad action: " + action)


# Origin belongs to the scratchpad tabs.
@deal.pre(wi.ORIGIN[0], message="origin belongs to the scratchpad tabs")
# Origin is the active page at dispatch.
@deal.pre(wi.ORIGIN[1], message="origin is the active page at dispatch")
# Clipboard transaction has a transfer operation.
@deal.pre(
    wi.ORIGIN[2], message="clipboard transaction has a transfer operation"
)
# Origin document uses UTF-8 byte coordinates.
@deal.pre(wi.ORIGIN[3], message="origin document uses UTF-8 byte coordinates")
# Origin native undo collection is disabled.
@deal.pre(wi.ORIGIN[4], message="origin native undo collection is disabled")
# Replacement intervals are sorted and disjoint.
@deal.pre(
    wi.RANGED[0], message="replacement intervals are sorted and disjoint"
)
# Cut intervals retain selected bytes.
@deal.pre(wi.CUT[3], message="cut intervals retain selected bytes")
# Successful cut remains on originating tab.
@deal.ensure(wi.CUT[0], message="successful cut remains on originating tab")
# Successful cut retains one native caret.
@deal.ensure(wi.CUT[1], message="successful cut retains one native caret")
# Successful cut collapses selection.
@deal.ensure(wi.CUT[2], message="successful cut collapses selection")
# Confirm the observed cut caret at the first deleted byte.
@deal.ensure(COPY_EVIDENCE[8], message="cut caret at first selected byte")
# Preserve every unselected native byte in a successful cut.
@deal.ensure(COPY_EVIDENCE[7], message="cut preserves unselected bytes")
# The original selected union must be the source of the clipboard write.
@deal.ensure(COPY_EVIDENCE[6], message="cut source matches selected bytes")
# Only destructive cut requires complete before/after document evidence.
@deal.ensure(COPY_EVIDENCE[5], message="cut evidence matches command")
# Clipboard contents equal the normalized source.
@deal.ensure(COPY_EVIDENCE[4], message="copy writes normalized source")
# Selected spans contribute their exact native byte counts.
@deal.ensure(COPY_EVIDENCE[3], message="copy source covers selected extent")
# Do not accept evidence of a non-text clipboard.
@deal.ensure(COPY_EVIDENCE[2], message="copy clipboard retains text")
# Success requires a verified clipboard transfer.
@deal.ensure(COPY_EVIDENCE[1], message="copy clipboard write verified")
# A successful transfer carries evidence; failure returns None.
@deal.ensure(COPY_EVIDENCE[0], message="copy receipt or explicit failure")
# Cut is an explicit Boolean flag.
@deal.pre(
    window_contracts.WINDOW_COPY_PREDICATES[2],
    message="cut is an explicit Boolean flag",
)
# Selection stays within the originating document.
@deal.pre(
    window_contracts.WINDOW_COPY_PREDICATES[1],
    message="selection stays within the originating document",
)
# Copy and cut receive a nonempty selected union.
@deal.pre(
    window_contracts.WINDOW_COPY_PREDICATES[0],
    message="copy and cut receive a nonempty selected union",
)
# Only its native owner thread may inspect the editor.
@deal.pre(
    native.ORIGIN_PRE[1],
    message="originating editor belongs to the current Qt thread",
)
# Avoid stale native pages during clipboard command orchestration.
@deal.pre(
    native.ORIGIN_PRE[0], message="originating native editor is alive"
)
# Prevent accesses from the wrong Qt thread.
@deal.pre(
    native.WIDGET_PRE[1],
    message="native widget belongs to the calling Qt thread",
)
# Reject a destroyed SIP wrapper before other native method calls.
@deal.pre(native.WIDGET_PRE[0], message="native widget is still alive")
# Native widget calls require a GUI application.
@deal.pre(native.APP_PRE[0], message="Qt application exists")
# Verify the clipboard write before removing text and check the original
# tab.
def _copy_selection(
    self: TransactionWindow, editor: Editor, ranges: list[Range], cut: bool
) -> CopyReceipt | None:
    """Verify selected bytes and protect the original cut target."""
    # Copy needs only selected native spans, whereas cut must snapshot the
    # complete document to detect stale offsets after a same-tab edit.
    before = editor.contents() if cut else None
    source = (
        selection_bytes(before, ranges) if before is not None
        else b"".join(editor.contents(span) for span in ranges)
    )
    outgoing = normalize(source)
    written = self.clipboard(outgoing)
    if not verified_text_write(outgoing, written):
        return None
    evidence = None
    if before is not None:
        # A clipboard backend may process events during a write. A change
        # of tab, document or selected union invalidates the original cut.
        if (
            self.tabs.currentWidget() is not editor
            or editor.contents() != before
            or editor.ranges() != ranges
        ):
            return None
        editor.replace_ranges(ranges, b"")
        evidence = CutEvidence(
            before, editor.contents(),
            editor.SendScintilla(S.SCI_GETCURRENTPOS),
        )
    return CopyReceipt(source, written, evidence)


# Origin belongs to the scratchpad tabs.
@deal.pre(wi.ORIGIN[0], message="origin belongs to the scratchpad tabs")
# Origin is the active page at dispatch.
@deal.pre(wi.ORIGIN[1], message="origin is the active page at dispatch")
# Clipboard transaction has a transfer operation.
@deal.pre(
    wi.ORIGIN[2], message="clipboard transaction has a transfer operation"
)
# Origin document uses UTF-8 byte coordinates.
@deal.pre(wi.ORIGIN[3], message="origin document uses UTF-8 byte coordinates")
# Origin native undo collection is disabled.
@deal.pre(wi.ORIGIN[4], message="origin native undo collection is disabled")
# Origin document is writable for replacement.
@deal.pre(wi.ORIGIN[5], message="origin document is writable for replacement")
# Replacement intervals are sorted and disjoint.
@deal.pre(
    wi.RANGED[0], message="replacement intervals are sorted and disjoint"
)
# Successful mutation still targets originating page.
@deal.ensure(
    wi.MUTATION[0],
    message="successful mutation still targets originating page",
)
# Successful mutation leaves one native selection.
@deal.ensure(
    wi.MUTATION[1], message="successful mutation leaves one native selection"
)
# Successful mutation leaves a collapsed caret.
@deal.ensure(
    wi.MUTATION[2], message="successful mutation leaves a collapsed caret"
)
# Successful mutation caret is within document.
@deal.ensure(
    wi.MUTATION[3], message="successful mutation caret is within document"
)
# Successful mutation keeps native undo disabled.
@deal.ensure(
    wi.MUTATION[4], message="successful mutation keeps native undo disabled"
)
# Successful paste caret follows the one inserted normalized payload.
@deal.ensure(PASTE_EVIDENCE[5], message="paste caret follows inserted bytes")
# Insertion without a selection must use the original caret.
@deal.ensure(PASTE_EVIDENCE[4], message="paste inserts at original caret")
# Selected paste replaces only original selected intervals.
@deal.ensure(PASTE_EVIDENCE[3], message="paste preserves unselected bytes")
# Original caret is a valid source offset.
@deal.ensure(PASTE_EVIDENCE[2], message="paste original caret is in document")
# Normalization-empty clipboard data may not delete selected text.
@deal.ensure(PASTE_EVIDENCE[1], message="paste requires nonempty text")
# A successful paste has actual native evidence; failure returns None.
@deal.ensure(PASTE_EVIDENCE[0], message="paste receipt or explicit failure")
# Replacement endpoints stay within the originating document.
@deal.pre(
    window_contracts.WINDOW_PASTE_PREDICATES[1],
    message="replacement endpoints stay within the originating document",
)
# Clipboard operation receives reusable ranges.
@deal.pre(
    window_contracts.WINDOW_PASTE_PREDICATES[0],
    message="clipboard operation receives reusable ranges",
)
# Only its native owner thread may inspect the editor.
@deal.pre(
    native.ORIGIN_PRE[1],
    message="originating editor belongs to the current Qt thread",
)
# Avoid stale native pages during clipboard command orchestration.
@deal.pre(
    native.ORIGIN_PRE[0], message="originating native editor is alive"
)
# Prevent accesses from the wrong Qt thread.
@deal.pre(
    native.WIDGET_PRE[1],
    message="native widget belongs to the calling Qt thread",
)
# Reject a destroyed SIP wrapper before other native method calls.
@deal.pre(native.WIDGET_PRE[0], message="native widget is still alive")
# Native widget calls require a GUI application.
@deal.pre(native.APP_PRE[0], message="Qt application exists")
# Reject nontext or normalized-empty clipboard data before replacing
# ranges.
def _paste(
    self: TransactionWindow, editor: Editor, ranges: Sequence[Range]
) -> PasteReceipt | None:
    """Apply one verified native paste unless its original target changed."""
    before = editor.contents()
    caret = editor.SendScintilla(S.SCI_GETCURRENTPOS)
    incoming = self.clipboard(None).payload
    if incoming is None or not (data := normalize(incoming)):
        return None
    # Native clipboard reads may process GUI events. Even on the same tab,
    # don't replace stale selected intervals or insert at a moved caret.
    if (
        self.tabs.currentWidget() is not editor
        or editor.contents() != before
        or tuple(editor.ranges()) != tuple(ranges)
        or editor.SendScintilla(S.SCI_GETCURRENTPOS) != caret
    ):
        return None
    editor.replace_ranges(ranges, data)
    return PasteReceipt(
        before, incoming, editor.contents(), caret,
        editor.SendScintilla(S.SCI_GETCURRENTPOS),
    )


class SwapTarget(NamedTuple):
    """Document, intervals and optional selected union at a swap boundary."""

    document: bytes
    target: tuple[Range, ...]
    selection: tuple[Range, ...] | None


class _SwapTargetCheck(TypedDict):
    """Expected and observed target around one potentially reentrant call."""

    self: TransactionWindow
    editor: Editor
    ranges: Sequence[Range]
    expected: SwapTarget
    result: SwapTarget | None


_SWAP_TARGET_CHECKS: tuple[Callable[[_SwapTargetCheck], bool], ...] = (
    # Source evidence is an immutable record, not a live selection list.
    lambda _: isinstance(cast(object, _["expected"]), SwapTarget),
    # The original document uses the byte-oriented API.
    lambda _: isinstance(cast(object, _["expected"].document), bytes),
    # The original range snapshot cannot change during the transfer.
    lambda _: isinstance(cast(object, _["expected"].target), tuple),
    # Even whole-tab scope has a replacement interval.
    lambda _: bool(_["expected"].target),
    # The snapshot's endpoints are within the original document.
    lambda _: all(
        0 <= a <= b <= len(_["expected"].document)
        for a, b in _["expected"].target
    ),
    # Distinct intervals cannot overlap.
    lambda _: all(
        left[1] <= right[0]
        for left, right in pairwise(_["expected"].target)
    ),
    # Selected scope records precisely the initial target; whole scope
    # deliberately has no selection observation.
    lambda _: (
        _["expected"].selection is None
        or _["expected"].selection == _["expected"].target
    ),
    # The mutable caller's ranges are reusable, not a one-shot iterator.
    lambda _: isinstance(cast(object, _["ranges"]), Sequence),
    # A successful check returns actual evidence, never only a status.
    lambda _: (
        _["result"] is None
        or isinstance(cast(object, _["result"]), SwapTarget)
    ),
    # A successful check still refers to the originating active tab.
    lambda _: (
        _["result"] is None or _["self"].tabs.currentWidget() is _["editor"]
    ),
    # Document bytes agree with the original snapshot.
    lambda _: (
        _["result"] is None
        or _["result"].document == _["expected"].document
    ),
    # The caller's ranges did not change.
    lambda _: (
        _["result"] is None or _["result"].target == _["expected"].target
    ),
    # Selection remains unchanged for selected scope.
    lambda _: (
        _["result"] is None
        or _["result"].selection == _["expected"].selection
    ),
)


# Observe native state, without mutating the editor or clipboard.
@deal.has("io", "global")
# Preserve the original selected union, or absence of selected scope.
@deal.ensure(
    _SWAP_TARGET_CHECKS[12], message="swap observed selection unchanged"
)
# The mutable input intervals must still match the captured target.
@deal.ensure(_SWAP_TARGET_CHECKS[11], message="swap observed ranges unchanged")
# The source bytes may not have changed.
@deal.ensure(
    _SWAP_TARGET_CHECKS[10], message="swap observed document unchanged"
)
# The observed page must still be active.
@deal.ensure(_SWAP_TARGET_CHECKS[9], message="swap observed active origin")
# Return a checked immutable observation or explicit failure.
@deal.ensure(
    _SWAP_TARGET_CHECKS[8], message="swap target observation or failure"
)
# Permit a reusable caller sequence whose values may have changed.
@deal.pre(_SWAP_TARGET_CHECKS[7], message="swap ranges remain reusable")
# Only selected scope requires matching initial native intervals.
@deal.pre(_SWAP_TARGET_CHECKS[6], message="swap snapshot scope matches target")
# Reject overlapping intervals in the immutable snapshot.
@deal.pre(_SWAP_TARGET_CHECKS[5], message="swap snapshot intervals disjoint")
# Snapshot intervals must remain within its document.
@deal.pre(
    _SWAP_TARGET_CHECKS[4], message="swap snapshot endpoints in document"
)
# A replacement interval is mandatory.
@deal.pre(_SWAP_TARGET_CHECKS[3], message="swap snapshot target nonempty")
# A snapshot must hold fixed intervals.
@deal.pre(_SWAP_TARGET_CHECKS[2], message="swap snapshot target immutable")
# The snapshot contains the original bytes.
@deal.pre(_SWAP_TARGET_CHECKS[1], message="swap snapshot document bytes")
# Require the complete immutable snapshot.
@deal.pre(_SWAP_TARGET_CHECKS[0], message="swap target snapshot record")
# Native inspection must run on the application thread.
@deal.pre(
    native.APP_PRE[1], message="swap observation on Qt application thread"
)
# Native inspection requires a running application.
@deal.pre(native.APP_PRE[0], message="swap observation has Qt application")
# Check the active tab before touching the potentially stale editor.
def observe_swap_target(
    self: TransactionWindow, editor: Editor, ranges: Sequence[Range],
    expected: SwapTarget,
) -> SwapTarget | None:
    """Reject any stale target before returning its fresh native evidence."""
    if self.tabs.currentWidget() is not editor:
        return None
    document = editor.contents()
    if document != expected.document:
        return None
    target = tuple(ranges)
    if target != expected.target:
        return None
    selection = (
        tuple(editor.ranges()) if expected.selection is not None else None
    )
    if selection != expected.selection:
        return None
    return SwapTarget(document, target, selection)


# Origin belongs to the scratchpad tabs.
@deal.pre(wi.ORIGIN[0], message="origin belongs to the scratchpad tabs")
# Origin is the active page at dispatch.
@deal.pre(wi.ORIGIN[1], message="origin is the active page at dispatch")
# Clipboard transaction has a transfer operation.
@deal.pre(
    wi.ORIGIN[2], message="clipboard transaction has a transfer operation"
)
# Origin document uses UTF-8 byte coordinates.
@deal.pre(wi.ORIGIN[3], message="origin document uses UTF-8 byte coordinates")
# Origin native undo collection is disabled.
@deal.pre(wi.ORIGIN[4], message="origin native undo collection is disabled")
# Origin document is writable for replacement.
@deal.pre(wi.ORIGIN[5], message="origin document is writable for replacement")
# Replacement intervals are sorted and disjoint.
@deal.pre(
    wi.RANGED[0], message="replacement intervals are sorted and disjoint"
)
# Successful mutation still targets originating page.
@deal.ensure(
    wi.MUTATION[0],
    message="successful mutation still targets originating page",
)
# Successful mutation leaves one native selection.
@deal.ensure(
    wi.MUTATION[1], message="successful mutation leaves one native selection"
)
# Successful mutation leaves a collapsed caret.
@deal.ensure(
    wi.MUTATION[2], message="successful mutation leaves a collapsed caret"
)
# Successful mutation caret is within document.
@deal.ensure(
    wi.MUTATION[3], message="successful mutation caret is within document"
)
# Successful mutation keeps native undo disabled.
@deal.ensure(
    wi.MUTATION[4], message="successful mutation keeps native undo disabled"
)
# The native caret follows the one normalized incoming insertion.
@deal.ensure(SWAP_EVIDENCE[12], message="swap caret follows inserted bytes")
# Only valid textual clipboard bytes may enter the document.
@deal.ensure(SWAP_EVIDENCE[11], message="swap incoming text is valid UTF-8")
# Selected scope retains the original union after writing.
@deal.ensure(SWAP_EVIDENCE[10], message="swap selection survives write")
# Selected scope retains the original union after reading.
@deal.ensure(SWAP_EVIDENCE[9], message="swap selection survives read")
# The receipt records the actual selected input, not fabricated offsets.
@deal.ensure(SWAP_EVIDENCE[8], message="swap selection starts at target")
# Whole-tab swaps do not depend on native selected intervals.
@deal.ensure(SWAP_EVIDENCE[7], message="swap receipt matches scope")
# A successful swap returns evidence; failure has no receipt.
@deal.ensure(SWAP_EVIDENCE[1], message="swap receipt or explicit failure")
# Successful writes are verified before the document is replaced.
@deal.ensure(SWAP_EVIDENCE[2], message="swap clipboard write verified")
# A text exchange cannot succeed with a nontext write observation.
@deal.ensure(SWAP_EVIDENCE[3], message="swap clipboard retains text")
# The requested outgoing bytes must belong to the original selection.
@deal.ensure(
    SWAP_EVIDENCE[4], message="swap outgoing matches original selection"
)
# After a successful exchange clipboard text equals the old normalized text.
@deal.ensure(
    SWAP_EVIDENCE[5], message="swap restores outgoing text to clipboard"
)
# Confirm exact document bytes, not only the new length or caret.
@deal.ensure(
    SWAP_EVIDENCE[6], message="swap replaces with incoming text once"
)
# A selected swap uses the currently selected union.
@deal.pre(
    window_contracts.WINDOW_SWAP_PREDICATES[5],
    message="selected swap targets current selection",
)
# Selection-only scope excludes empty caret intervals.
@deal.pre(
    window_contracts.WINDOW_SWAP_PREDICATES[4],
    message="selected swap contains selected bytes",
)
# Scope is explicit even when the selection covers an entire tab.
@deal.pre(
    window_contracts.WINDOW_SWAP_PREDICATES[3],
    message="swap scope is explicit Boolean",
)
# A valid whole or selected swap has a replacement interval.
@deal.pre(SWAP_EVIDENCE[0], message="swap has an explicit replacement range")
# Outgoing swap payload is bytes.
@deal.pre(
    window_contracts.WINDOW_SWAP_PREDICATES[2],
    message="outgoing swap payload is bytes",
)
# Replacement endpoints stay within the originating document.
@deal.pre(
    window_contracts.WINDOW_SWAP_PREDICATES[1],
    message="replacement endpoints stay within the originating document",
)
# Clipboard operation receives reusable ranges.
@deal.pre(
    window_contracts.WINDOW_SWAP_PREDICATES[0],
    message="clipboard operation receives reusable ranges",
)
# Only its native owner thread may inspect the editor.
@deal.pre(
    native.ORIGIN_PRE[1],
    message="originating editor belongs to the current Qt thread",
)
# Avoid stale native pages during clipboard command orchestration.
@deal.pre(
    native.ORIGIN_PRE[0], message="originating native editor is alive"
)
# Prevent accesses from the wrong Qt thread.
@deal.pre(
    native.WIDGET_PRE[1],
    message="native widget belongs to the calling Qt thread",
)
# Reject a destroyed SIP wrapper before other native method calls.
@deal.pre(native.WIDGET_PRE[0], message="native widget is still alive")
# Native widget calls require a GUI application.
@deal.pre(native.APP_PRE[0], message="Qt application exists")
# Preserve transaction ordering and verify the page before committing the
# replacement.
def swap(
    self: TransactionWindow,
    editor: Editor,
    ranges: Sequence[Range],
    outgoing: bytes,
    selected: bool = False,
) -> SwapReceipt | None:
    """Exchange text unless the original tab or selected target changed."""
    target = tuple(ranges)
    document_before = editor.contents()
    before = tuple(editor.ranges()) if selected else None
    if (
        outgoing != selection_bytes(
            document_before, union_ranges(target, False)
        )
        or before not in (None, target)
    ):
        return None
    expected = SwapTarget(document_before, target, before)
    incoming = self.clipboard(None).payload
    if (
        not isinstance(incoming, bytes)
        or incoming.decode("utf-8", "replace").encode("utf-8") != incoming
    ):
        return None
    after_read = observe_swap_target(self, editor, ranges, expected)
    if after_read is None:
        return None
    normalized = normalize(outgoing)
    written = self.clipboard(normalized)
    if not verified_text_write(normalized, written):
        return None
    after_write = observe_swap_target(self, editor, ranges, expected)
    if after_write is None:
        return None
    editor.replace_ranges(target, normalize(incoming))
    return SwapReceipt(
        document_before, incoming, editor.contents(), written,
        SwapSelectionEvidence(
            before, cast(tuple[Range, ...], after_read.selection),
            cast(tuple[Range, ...], after_write.selection),
        ) if before is not None else None,
        editor.SendScintilla(S.SCI_GETCURRENTPOS),
    )
