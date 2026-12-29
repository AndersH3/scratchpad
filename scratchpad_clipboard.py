# Native plain-text clipboard boundary and observable transfer verification.

"""Acquire the native clipboard and verify a single observation."""

from collections.abc import Callable
from typing import Literal, NamedTuple, TypedDict, cast

import scratchpad_contracts as deal
import scratchpad_native_contracts as native
from scratchpad_qt import QtCore, QtGui, QtWidgets, sip

# Use a separate request for native clearing: an empty bytes payload is
# ordinary text and must not relinquish clipboard ownership during a swap.
ClipboardRequest = bytes | Literal["clear"] | None


class ClipboardResult(NamedTuple):
    """One MIME observation and, for writes, its verification outcome."""

    has_formats: bool
    has_text: bool
    payload: bytes | None
    verified: bool | None
    windows_newlines: bool


class _TransferArgs(TypedDict):
    """Input and observed result; never reread mutable clipboard state."""

    data: ClipboardRequest
    result: ClipboardResult


_TRANSFER: tuple[Callable[[_TransferArgs], bool], ...] = (
    # Only inspection, text writes and explicit native clear are valid.
    lambda _: (
        _["data"] is None or _["data"] == "clear"
        or isinstance(cast(object, _["data"]), bytes)
    ),
    # Submitted bytes must decode without substituting invalid sequences.
    lambda _: (
        not isinstance(data := _["data"], bytes)
        or data.decode("utf-8", "replace").encode("utf-8") == data
    ),
    # Keep the MIME evidence and verification together, not only a Boolean.
    lambda _: isinstance(cast(object, _["result"]), ClipboardResult),
    # The format flag records a Boolean observation.
    lambda _: isinstance(cast(object, _["result"].has_formats), bool),
    # The text flag records a Boolean observation.
    lambda _: isinstance(cast(object, _["result"].has_text), bool),
    # No advertised MIME formats mean an empty clipboard, not binary data.
    lambda _: _["result"].has_formats or _["result"].payload == b"",
    # Text is not reported when no MIME formats were advertised.
    lambda _: _["result"].has_formats or not _["result"].has_text,
    # A populated non-text clipboard cannot be mistaken for empty text.
    lambda _: (
        not _["result"].has_formats or _["result"].has_text
        or _["result"].payload is None
    ),
    # A textual MIME observation yields bytes, including empty text.
    lambda _: (
        not _["result"].has_text
        or isinstance(cast(object, _["result"].payload), bytes)
    ),
    # Textual clipboard data is valid UTF-8 without replacement of bad bytes.
    lambda _: (
        (payload := _["result"].payload) is None
        or isinstance(cast(object, payload), bytes)
        and payload.decode("utf-8", "replace").encode("utf-8") == payload
    ),
    # Inspection never claims a successful or failed write.
    lambda _: _["data"] is not None or _["result"].verified is None,
    # A requested write always yields an explicit Boolean verification.
    lambda _: _["data"] is None or isinstance(_["result"].verified, bool),
    # Exact text write read-back, including empty text, succeeds.
    lambda _: (
        not isinstance(_["data"], bytes)
        or _["result"].payload != _["data"]
        or _["result"].verified is True
    ),
    # A non-text-only observation cannot verify a requested write.
    lambda _: (
        _["data"] is None or _["result"].payload is not None
        or _["result"].verified is False
    ),
    # Windows newline handling is considered only for a differing write.
    lambda _: (
        not _["result"].windows_newlines
        or isinstance(_["data"], bytes)
        and _["result"].payload != _["data"]
    ),
    # A differing non-Windows result must fail verification.
    lambda _: (
        not isinstance(_["data"], bytes) or _["result"].windows_newlines
        or _["result"].payload == _["data"] or _["result"].verified is False
    ),
    # Windows allows only CRLF/LF representation differences, not other edits.
    lambda _: (
        not isinstance(data := _["data"], bytes)
        or not _["result"].windows_newlines
        or (payload := _["result"].payload) is None
        or _["result"].verified == (
            payload.replace(b"\r\n", b"\n")
            == data.replace(b"\r\n", b"\n")
        )
    ),
    # Clearing requires absence of all advertised MIME formats, not merely
    # an empty textual representation in a still-populated clipboard.
    lambda _: _["data"] != "clear" or _["result"].verified == (
        not _["result"].has_formats
    ),
)


# Access native mutable state, not a pure computation.
@deal.has("io", "global")
# A native clear succeeds only when no MIME formats remain.
@deal.ensure(_TRANSFER[17], message="clear removes all MIME formats")
# A Windows newline-only difference may verify, other edits may not.
@deal.ensure(_TRANSFER[16], message="Windows newline verification")
# A differing non-Windows result must be rejected.
@deal.ensure(_TRANSFER[15], message="reject differing non-Windows write")
# Consider Windows newline handling only for mismatched writes.
@deal.ensure(_TRANSFER[14], message="Windows fallback only on mismatch")
# Nontext cannot verify a write.
@deal.ensure(_TRANSFER[13], message="nontext write verification fails")
# An exact text read-back, including empty text, verifies the write.
@deal.ensure(_TRANSFER[12], message="exact write verification succeeds")
# A write has an explicit Boolean result.
@deal.ensure(_TRANSFER[11], message="explicit Boolean write verification")
# A read has no write status.
@deal.ensure(_TRANSFER[10], message="read has no write verification")
# Reject invalid UTF-8 observed bytes.
@deal.ensure(_TRANSFER[9], message="textual clipboard data is valid UTF-8")
# Textual data must be bytes.
@deal.ensure(_TRANSFER[8], message="textual MIME data yields bytes")
# Preserve nontext sentinel.
@deal.ensure(_TRANSFER[7], message="nontext MIME data yields sentinel")
# A MIME list without entries cannot claim text.
@deal.ensure(_TRANSFER[6], message="no MIME formats cannot advertise text")
# Distinguish a truly empty clipboard.
@deal.ensure(_TRANSFER[5], message="empty clipboard yields empty bytes")
# Text observation is Boolean.
@deal.ensure(_TRANSFER[4], message="MIME text flag is Boolean")
# Format observation is Boolean.
@deal.ensure(_TRANSFER[3], message="MIME format flag is Boolean")
# Return the typed evidence record.
@deal.ensure(_TRANSFER[2], message="return clipboard observation")
# Validate encoding before any native mutation.
@deal.pre(
    _TRANSFER[1], message="clipboard payload can be decoded without loss"
)
# Reject unsupported requests before accessing mutable native state.
@deal.pre(_TRANSFER[0], message="clipboard request is read, bytes or clear")
# Native access must occur on the application thread.
@deal.pre(
    native.APP_PRE["p_02"],
    message="clipboard access runs on the Qt application thread",
)
# The native application must exist.
@deal.pre(native.APP_PRE["p_01"], message="Qt application exists")
# Acquire the native clipboard once, optionally write, inspect MIME once
# and return the evidence consumed by the command transaction.
def clipboard_transfer(data: ClipboardRequest = None) -> ClipboardResult:
    """Read, write text or explicitly clear; verify one MIME observation."""
    qt = QtWidgets.QApplication.clipboard()
    if (
        qt is None or sip.isdeleted(qt)
        or qt.thread() != QtCore.QThread.currentThread()
    ):
        raise RuntimeError("Qt application clipboard is unavailable")
    if data == "clear":
        # Only the explicit clear button requests removal of all formats.
        qt.clear()
    elif isinstance(data, bytes):
        # Even an empty outgoing text value is written as text, so an
        # exchange does not depend on the platform's native clear behavior.
        qt.setText(data.decode("utf-8"))
    mime = qt.mimeData()
    has_formats = mime is not None and bool(mime.formats())
    has_text = has_formats and mime is not None and mime.hasText()
    payload = (
        mime.text().encode("utf-8") if has_text and mime is not None
        else None if has_formats else b""
    )
    windows = (
        isinstance(data, bytes) and payload != data
        and QtGui.QGuiApplication.platformName().lower() == "windows"
    )
    # Native ownership can change asynchronously; this only verifies the
    # observed read-back, not the future state of the system clipboard.
    verified = None if data is None else (
        not has_formats if data == "clear" else payload == data or (
            windows and payload is not None
            and payload.replace(b"\r\n", b"\n")
            == data.replace(b"\r\n", b"\n")
        )
    )
    return ClipboardResult(
        has_formats, has_text, payload, verified, windows
    )
