# Immutable clipboard-edit evidence and side-effect-free byte contracts.
"""Describe and validate real paste and swap operations independently."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import TypedDict, cast

from scratchpad_clipboard import ClipboardResult
from scratchpad_core import Range, normalize


@dataclass(frozen=True)
class SwapReceipt:
    """Successful native exchange evidence, retained only for this call."""

    document_before: bytes
    clipboard_before: bytes
    document_after: bytes
    clipboard_after: ClipboardResult


class _SwapEvidenceArgs(TypedDict):
    """Contract arguments with one observed clipboard write, not a reread."""

    ranges: Sequence[Range]
    outgoing: bytes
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
