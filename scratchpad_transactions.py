# Clipboard transactions on the active native editor.

"""Keep clipboard I/O and selection mutation separate from toolbar policy."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import scratchpad_contracts as deal
import scratchpad_native_contracts as native
import scratchpad_window_contracts as window_contracts
import scratchpad_window_invariants as wi
from scratchpad_clipboard import verified_text_write
from scratchpad_core import Range, normalize, selection_bytes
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
    window_contracts.WINDOW_SWAP_PREDICATES["p_06"],
    message="selected swap targets current selection",
)
# Selection-only scope excludes empty caret intervals.
@deal.pre(
    window_contracts.WINDOW_SWAP_PREDICATES["p_05"],
    message="selected swap contains selected bytes",
)
# Scope is explicit even when the selection covers an entire tab.
@deal.pre(
    window_contracts.WINDOW_SWAP_PREDICATES["p_04"],
    message="swap scope is explicit Boolean",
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
    selected: bool = False,
) -> SwapReceipt | None:
    """Exchange text unless the original tab or selected target changed."""
    target = tuple(ranges)
    document_before = editor.contents()
    before = tuple(editor.ranges()) if selected else ()
    if (
        outgoing != b"".join(document_before[a:b] for a, b in target)
        or selected and before != target
    ):
        return None
    incoming = self.clipboard(None).payload
    if (
        not isinstance(incoming, bytes)
        or incoming.decode("utf-8", "replace").encode("utf-8") != incoming
        or self.tabs.currentWidget() is not editor
        or editor.contents() != document_before or tuple(ranges) != target
    ):
        return None
    # A read may have reentered the widget; only selected scope observes
    # the selected union. Whole-tab scope deliberately ignores selections.
    after_read = tuple(editor.ranges()) if selected else ()
    if after_read != before:
        return None
    normalized = normalize(outgoing)
    written = self.clipboard(normalized)
    if (
        not verified_text_write(normalized, written)
        or self.tabs.currentWidget() is not editor
        or editor.contents() != document_before or tuple(ranges) != target
    ):
        return None
    after_write = tuple(editor.ranges()) if selected else ()
    if after_write != before:
        return None
    editor.replace_ranges(target, normalize(incoming))
    return SwapReceipt(
        document_before, incoming, editor.contents(), written,
        SwapSelectionEvidence(before, after_read, after_write)
        if selected else None,
        editor.SendScintilla(S.SCI_GETCURRENTPOS),
    )
