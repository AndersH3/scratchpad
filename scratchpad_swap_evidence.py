# Immutable clipboard-edit evidence and side-effect-free byte contracts.
"""Describe and validate native clipboard operations independently."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import TypedDict, cast

from scratchpad_clipboard import ClipboardResult
from scratchpad_core import Range, normalize


@dataclass(frozen=True)
class SwapSelectionEvidence:
    """Native selected unions observed around each reentrant transfer."""

    before: tuple[Range, ...]
    after_read: tuple[Range, ...]
    after_write: tuple[Range, ...]


@dataclass(frozen=True)
class SwapReceipt:
    """Successful native exchange evidence, retained only for this call."""

    document_before: bytes
    clipboard_before: bytes
    document_after: bytes
    clipboard_after: ClipboardResult
    # Defaults retain the existing four-argument value-record constructor.
    selection: SwapSelectionEvidence | None = None
    caret_after: int | None = None


class _SwapEvidenceArgs(TypedDict):
    """Contract arguments with one observed clipboard write, not a reread."""

    ranges: Sequence[Range]
    outgoing: bytes
    selected: bool
    result: SwapReceipt | None


SWAP_EVIDENCE: tuple[Callable[[_SwapEvidenceArgs], bool], ...] = (
    # A swap always replaces an explicit interval, even an empty whole tab.
    lambda _: bool(_["ranges"]),
    # None signals failure; a successful result retains native evidence.
    lambda _: _["result"] is None or isinstance(
        cast(object, _["result"]), SwapReceipt
    ),
    # Successful replacement requires a verified outgoing clipboard write.
    lambda _: (
        (receipt := _["result"]) is None
        or receipt.clipboard_after.verified is True
    ),
    # A successful exchange cannot report a binary-only clipboard.
    lambda _: (
        (receipt := _["result"]) is None
        or receipt.clipboard_after.payload is not None
    ),
    # The outgoing text must be exactly the original selected byte union.
    lambda _: (
        (receipt := _["result"]) is None
        or _["outgoing"] == b"".join(
            receipt.document_before[a:b] for a, b in _["ranges"]
        )
    ),
    # The clipboard receives the old normalized document (or selection).
    # Only the native Windows CRLF representation is equivalent to LF.
    lambda _: (
        (receipt := _["result"]) is None
        or receipt.clipboard_after.payload == normalize(_["outgoing"])
        or receipt.clipboard_after.windows_newlines
        and (payload := receipt.clipboard_after.payload) is not None
        and payload.replace(b"\r\n", b"\n") == normalize(_["outgoing"])
    ),
    # The document receives the old normalized clipboard exactly once,
    # with every unselected byte preserved in order. For a whole tab,
    # this is precisely the opposite direction of the exchange.
    lambda _: (
        (receipt := _["result"]) is None
        or receipt.document_after == (
            receipt.document_before[:_["ranges"][0][0]]
            + normalize(receipt.clipboard_before)
            + b"".join(
                receipt.document_before[left[1]:right[0]]
                for left, right in pairwise(_["ranges"])
            )
            + receipt.document_before[_["ranges"][-1][1]:]
        )
    ),
    # Only selected swaps require native selection observations.
    lambda _: (
        (receipt := _["result"]) is None
        or _["selected"] == (receipt.selection is not None)
    ),
    # The observed starting selection is exactly the requested target.
    lambda _: (
        (receipt := _["result"]) is None or receipt.selection is None
        or receipt.selection.before == tuple(_["ranges"])
    ),
    # A selected swap must retain its selection across the clipboard read.
    lambda _: (
        (receipt := _["result"]) is None or receipt.selection is None
        or receipt.selection.after_read == receipt.selection.before
    ),
    # A selected swap must retain its selection across the clipboard write.
    lambda _: (
        (receipt := _["result"]) is None or receipt.selection is None
        or receipt.selection.after_write == receipt.selection.before
    ),
    # Clipboard input must be valid native UTF-8, not the binary sentinel.
    lambda _: (
        (receipt := _["result"]) is None
        or isinstance(cast(object, receipt.clipboard_before), bytes)
        and receipt.clipboard_before.decode("utf-8", "replace").encode("utf-8")
        == receipt.clipboard_before
    ),
    # Observe the actual caret after the one normalized insertion.
    lambda _: (
        (receipt := _["result"]) is None
        or receipt.caret_after == _["ranges"][0][0]
        + len(normalize(receipt.clipboard_before))
    ),
)


@dataclass(frozen=True)
class PasteReceipt:
    """One successful native paste, including actual document and caret."""

    document_before: bytes
    clipboard_before: bytes
    document_after: bytes
    caret_before: int
    caret_after: int


class _PasteEvidenceArgs(TypedDict):
    """Paste result and original selected intervals (possibly none)."""

    ranges: Sequence[Range]
    result: PasteReceipt | None


PASTE_EVIDENCE: tuple[Callable[[_PasteEvidenceArgs], bool], ...] = (
    # None explicitly identifies an aborted operation.
    lambda _: _["result"] is None or isinstance(
        cast(object, _["result"]), PasteReceipt
    ),
    # Paste never deletes text merely because clipboard data normalizes empty.
    lambda _: (
        (receipt := _["result"]) is None
        or bool(normalize(receipt.clipboard_before))
    ),
    # The recorded original caret must belong to the original byte document.
    lambda _: (
        (receipt := _["result"]) is None
        or 0 <= receipt.caret_before <= len(receipt.document_before)
    ),
    # Selected paste inserts once at the first selection, preserving all
    # unselected bytes including each interior gap.
    lambda _: (
        (receipt := _["result"]) is None
        or not _["ranges"]
        or receipt.document_after == (
            receipt.document_before[:_["ranges"][0][0]]
            + normalize(receipt.clipboard_before)
            + b"".join(
                receipt.document_before[left[1]:right[0]]
                for left, right in pairwise(_["ranges"])
            )
            + receipt.document_before[_["ranges"][-1][1]:]
        )
    ),
    # Without a selection, insertion occurs at the captured original caret.
    lambda _: (
        (receipt := _["result"]) is None
        or bool(_["ranges"])
        or receipt.document_after == (
            receipt.document_before[:receipt.caret_before]
            + normalize(receipt.clipboard_before)
            + receipt.document_before[receipt.caret_before:]
        )
    ),
    # The actual resulting caret follows the one normalized insertion.
    lambda _: (
        (receipt := _["result"]) is None
        or receipt.caret_after == (
            (_["ranges"][0][0] if _["ranges"] else receipt.caret_before)
            + len(normalize(receipt.clipboard_before))
        )
    ),
)


@dataclass(frozen=True)
class CutEvidence:
    """Native document and caret observations for a successful cut."""

    before: bytes
    after: bytes
    caret_after: int


@dataclass(frozen=True)
class CopyReceipt:
    """Observed clipboard write; only a destructive cut needs full bytes."""

    source: bytes
    clipboard_after: ClipboardResult
    cut: CutEvidence | None


class _CopyEvidenceArgs(TypedDict):
    """Selected intervals, cut flag and actual clipboard transfer receipt."""

    ranges: Sequence[Range]
    cut: bool
    result: CopyReceipt | None


COPY_EVIDENCE: tuple[Callable[[_CopyEvidenceArgs], bool], ...] = (
    # Failure is represented by None; success has real write evidence.
    lambda _: _["result"] is None or isinstance(
        cast(object, _["result"]), CopyReceipt
    ),
    # All accepted clipboard writes were verified by the backend.
    lambda _: (
        (receipt := _["result"]) is None
        or receipt.clipboard_after.verified is True
    ),
    # A verified write cannot be a binary-only observation.
    lambda _: (
        (receipt := _["result"]) is None
        or receipt.clipboard_after.payload is not None
    ),
    # The bounded source read includes every selected byte.
    lambda _: (
        (receipt := _["result"]) is None
        or len(receipt.source) == sum(b - a for a, b in _["ranges"])
    ),
    # The outgoing text matches the normalized selected bytes; Windows may
    # represent LF with CRLF, but no other byte changes are accepted.
    lambda _: (
        (receipt := _["result"]) is None
        or receipt.clipboard_after.payload == normalize(receipt.source)
        or receipt.clipboard_after.windows_newlines
        and (payload := receipt.clipboard_after.payload) is not None
        and payload.replace(b"\r\n", b"\n") == normalize(receipt.source)
    ),
    # Copy does not retain a full document; cut carries native edit evidence.
    lambda _: (
        (receipt := _["result"]) is None
        or _["cut"] == (receipt.cut is not None)
    ),
    # The selected union sent to the clipboard came from the original tab.
    lambda _: (
        (receipt := _["result"]) is None or (evidence := receipt.cut) is None
        or receipt.source == b"".join(
            evidence.before[a:b] for a, b in _["ranges"]
        )
    ),
    # Cut removes precisely the selected bytes, including disconnected spans.
    lambda _: (
        (receipt := _["result"]) is None
        or (evidence := receipt.cut) is None
        or evidence.after == (
            evidence.before[:_["ranges"][0][0]]
            + b"".join(
                evidence.before[left[1]:right[0]]
                for left, right in pairwise(_["ranges"])
            )
            + evidence.before[_["ranges"][-1][1]:]
        )
    ),
    # The native caret collapses to the first deleted selection start.
    lambda _: (
        (receipt := _["result"]) is None or receipt.cut is None
        or receipt.cut.caret_after == _["ranges"][0][0]
    ),
)
