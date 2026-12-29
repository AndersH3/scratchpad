# Clipboard transactions on the active native editor.

"""Keep clipboard I/O and selection mutation separate from toolbar policy."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import scratchpad_contracts as deal
import scratchpad_native_contracts as native
import scratchpad_window_contracts as window_contracts
import scratchpad_window_invariants as wi
from scratchpad_core import Range, normalize, selection_bytes
from scratchpad_editor import Editor
from scratchpad_qt import S
from scratchpad_swap_evidence import (
    PASTE_EVIDENCE,
    SWAP_EVIDENCE,
    PasteReceipt,
    SwapReceipt,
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
    native.OUTCOME_POST["p_01"], message="explicit Boolean command outcome"
)
# Selection command name is textual.
@deal.pre(
    window_contracts.WINDOW_SELECTION_PREDICATES["p_01"],
    message="selection command name is textual",
)
# Only its native owner thread may inspect the editor.
@deal.pre(
    native.ORIGIN_PRE["p_02"],
    message="originating editor belongs to the current Qt thread",
)
# Avoid stale native pages during clipboard command orchestration.
@deal.pre(
    native.ORIGIN_PRE["p_01"], message="originating native editor is alive"
)
# Prevent accesses from the wrong Qt thread.
@deal.pre(
    native.WIDGET_PRE["p_02"],
    message="native widget belongs to the calling Qt thread",
)
# Reject a destroyed SIP wrapper before other native method calls.
@deal.pre(native.WIDGET_PRE["p_01"], message="native widget is still alive")
# Native widget calls require a GUI application.
@deal.pre(native.APP_PRE["p_01"], message="Qt application exists")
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
        return _copy_selection(self, editor, ranges, cut=action == "cut")
    if action == "paste":
        return _paste(self, editor, ranges) is not None
    if action == "swap_selected":
        return swap(
            self, editor, ranges, selection_bytes(editor.contents(), ranges)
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
# Explicit Boolean command outcome.
@deal.ensure(
    native.OUTCOME_POST["p_01"], message="explicit Boolean command outcome"
)
# Cut is an explicit Boolean flag.
@deal.pre(
    window_contracts.WINDOW_COPY_PREDICATES["p_03"],
    message="cut is an explicit Boolean flag",
)
# Selection stays within the originating document.
@deal.pre(
    window_contracts.WINDOW_COPY_PREDICATES["p_02"],
    message="selection stays within the originating document",
)
# Copy and cut receive a nonempty selected union.
@deal.pre(
    window_contracts.WINDOW_COPY_PREDICATES["p_01"],
    message="copy and cut receive a nonempty selected union",
)
# Only its native owner thread may inspect the editor.
@deal.pre(
    native.ORIGIN_PRE["p_02"],
    message="originating editor belongs to the current Qt thread",
)
# Avoid stale native pages during clipboard command orchestration.
@deal.pre(
    native.ORIGIN_PRE["p_01"], message="originating native editor is alive"
)
# Prevent accesses from the wrong Qt thread.
@deal.pre(
    native.WIDGET_PRE["p_02"],
    message="native widget belongs to the calling Qt thread",
)
# Reject a destroyed SIP wrapper before other native method calls.
@deal.pre(native.WIDGET_PRE["p_01"], message="native widget is still alive")
# Native widget calls require a GUI application.
@deal.pre(native.APP_PRE["p_01"], message="Qt application exists")
# Verify the clipboard write before removing text and check the original
# tab.
def _copy_selection(
    self: TransactionWindow, editor: Editor, ranges: list[Range], cut: bool
) -> bool:
    """Verify clipboard write and active page before destructive cut."""
    # Copy needs only the selected native spans; cut still snapshots the
    # complete document so a reentrant clipboard backend cannot delete
    # stale offsets after a same-tab edit.
    before = editor.contents() if cut else None
    outgoing = normalize(
        selection_bytes(before, ranges) if before is not None
        else b"".join(editor.contents(span) for span in ranges)
    )
    if not self.clipboard(outgoing).verified:
        return False
    if cut:
        # A clipboard backend may process events while it owns the
        # clipboard. Never redirect an edit to a newly selected tab.
        if (
            self.tabs.currentWidget() is not editor
            or editor.contents() != before
        ):
            return False
        editor.replace_ranges(ranges, b"")
    return True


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
    window_contracts.WINDOW_PASTE_PREDICATES["p_02"],
    message="replacement endpoints stay within the originating document",
)
# Clipboard operation receives reusable ranges.
@deal.pre(
    window_contracts.WINDOW_PASTE_PREDICATES["p_01"],
    message="clipboard operation receives reusable ranges",
)
# Only its native owner thread may inspect the editor.
@deal.pre(
    native.ORIGIN_PRE["p_02"],
    message="originating editor belongs to the current Qt thread",
)
# Avoid stale native pages during clipboard command orchestration.
@deal.pre(
    native.ORIGIN_PRE["p_01"], message="originating native editor is alive"
)
# Prevent accesses from the wrong Qt thread.
@deal.pre(
    native.WIDGET_PRE["p_02"],
    message="native widget belongs to the calling Qt thread",
)
# Reject a destroyed SIP wrapper before other native method calls.
@deal.pre(native.WIDGET_PRE["p_01"], message="native widget is still alive")
# Native widget calls require a GUI application.
@deal.pre(native.APP_PRE["p_01"], message="Qt application exists")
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
# A valid whole or selected swap has a replacement interval.
@deal.pre(SWAP_EVIDENCE[0], message="swap has an explicit replacement range")
# Outgoing swap payload is bytes.
@deal.pre(
    window_contracts.WINDOW_SWAP_PREDICATES["p_03"],
    message="outgoing swap payload is bytes",
)
# Replacement endpoints stay within the originating document.
@deal.pre(
    window_contracts.WINDOW_SWAP_PREDICATES["p_02"],
    message="replacement endpoints stay within the originating document",
)
# Clipboard operation receives reusable ranges.
@deal.pre(
    window_contracts.WINDOW_SWAP_PREDICATES["p_01"],
    message="clipboard operation receives reusable ranges",
)
# Only its native owner thread may inspect the editor.
@deal.pre(
    native.ORIGIN_PRE["p_02"],
    message="originating editor belongs to the current Qt thread",
)
# Avoid stale native pages during clipboard command orchestration.
@deal.pre(
    native.ORIGIN_PRE["p_01"], message="originating native editor is alive"
)
# Prevent accesses from the wrong Qt thread.
@deal.pre(
    native.WIDGET_PRE["p_02"],
    message="native widget belongs to the calling Qt thread",
)
# Reject a destroyed SIP wrapper before other native method calls.
@deal.pre(native.WIDGET_PRE["p_01"], message="native widget is still alive")
# Native widget calls require a GUI application.
@deal.pre(native.APP_PRE["p_01"], message="Qt application exists")
# Preserve transaction ordering and verify the page before committing the
# replacement.
def swap(
    self: TransactionWindow,
    editor: Editor,
    ranges: Sequence[Range],
    outgoing: bytes,
) -> SwapReceipt | None:
    """Exchange text and return the observed before/after byte evidence."""
    document_before = editor.contents()
    if outgoing != b"".join(document_before[a:b] for a, b in ranges):
        return None
    incoming = self.clipboard(None).payload
    if (
        incoming is None or self.tabs.currentWidget() is not editor
        or editor.contents() != document_before
    ):
        return None
    written = self.clipboard(normalize(outgoing))
    if written.verified is not True or written.payload is None:
        return None
    if (
        self.tabs.currentWidget() is not editor
        or editor.contents() != document_before
    ):
        return None
    editor.replace_ranges(ranges, normalize(incoming))
    return SwapReceipt(document_before, incoming, editor.contents(), written)
