# Native plain-text clipboard boundary, independent of editor widgets.

"""Read and verify Qt clipboard transfers without file or editor commands."""

import scratchpad_contracts as deal
import scratchpad_native_contracts as native
from scratchpad_qt import QtGui, QtWidgets


class Clipboard:
    """Plain UTF-8 text; reads refuse a clipboard containing only non-text
    data.
    """

    # Constructed clipboard belongs to the Qt application thread.
    @deal.ensure(
        native.CLIPBOARD_INIT_PREDICATES["p_03"],
        message="constructed clipboard belongs to the Qt application thread",
    )
    # Constructed clipboard handle is live.
    @deal.ensure(native.CLIPBOARD_INIT_PREDICATES['p_02'],
                 message='constructed clipboard handle is live')
    # Constructor acquires a native QClipboard.
    @deal.ensure(native.CLIPBOARD_INIT_PREDICATES['p_01'],
                 message='constructor acquires a native QClipboard')
    # Construction must occur on the application's owning thread.
    @deal.pre(native.APP_PRE['p_02'],
              message='construction runs on the Qt application thread')
    # Require the QApplication before constructing native objects.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Acquire the application's existing clipboard after Qt initialization.
    def __init__(self) -> None:
        qt = QtWidgets.QApplication.clipboard()
        if qt is None:
            raise RuntimeError("Qt application clipboard is unavailable")
        self.qt: QtGui.QClipboard = qt

    # Textual clipboard data is valid UTF-8.
    @deal.ensure(native.CLIPBOARD_READ_PREDICATES['p_02'],
                 message='textual clipboard data is valid UTF-8')
    # Clipboard read returns bytes or the nontext sentinel.
    @deal.ensure(
        native.CLIPBOARD_READ_PREDICATES["p_01"],
        message="clipboard read returns bytes or the nontext sentinel",
    )
    # Access clipboard state only on its Qt owner thread.
    @deal.pre(native.CLIPBOARD_PRE['p_02'],
              message='clipboard access runs on its owner thread')
    # Reject a deleted clipboard handle before native methods.
    @deal.pre(native.CLIPBOARD_PRE['p_01'],
              message='clipboard handle is still alive')
    # The clipboard belongs to a live QApplication.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Inspect MIME formats before asking Qt to encode its current text.
    def read(self) -> bytes | None:
        """Read UTF-8 text or distinguish non-text clipboard data."""
        mime = self.qt.mimeData()
        if mime is None or not mime.formats():
            return b""  # an empty clipboard can participate in a swap
        if not mime.hasText():
            return None
        return mime.text().encode("utf-8")

    # Explicit Boolean command outcome.
    @deal.ensure(native.OUTCOME_POST['p_01'],
                 message='explicit Boolean command outcome')
    # Clipboard payload can be decoded without loss.
    @deal.pre(native.CLIPBOARD_WRITE_PREDICATES['p_02'],
              message='clipboard payload can be decoded without loss')
    # Clipboard write uses a byte payload.
    @deal.pre(native.CLIPBOARD_WRITE_PREDICATES['p_01'],
              message='clipboard write uses a byte payload')
    # Access clipboard state only on its Qt owner thread.
    @deal.pre(native.CLIPBOARD_PRE['p_02'],
              message='clipboard access runs on its owner thread')
    # Reject a deleted clipboard handle before native methods.
    @deal.pre(native.CLIPBOARD_PRE['p_01'],
              message='clipboard handle is still alive')
    # The clipboard belongs to a live QApplication.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Use a read-back check because Qt's setter has no success result.
    def write(self, data: bytes) -> bool:
        """Write plain text and verify the result before destructive edits."""
        self.qt.setText(data.decode("utf-8"))
        # QClipboard.setText has no success return. Read back before edits
        # that remove text. This is not a cross-process atomic transaction.
        received = self.read()
        if received == data:
            return True
        # Windows transports multiline text using CRLF. Accept only that
        # newline representation difference, never trimmed or missing text.
        return (
            QtGui.QGuiApplication.platformName().lower() == "windows"
            and received is not None
            and received.replace(b"\r\n", b"\n")
            == data.replace(b"\r\n", b"\n")
        )
