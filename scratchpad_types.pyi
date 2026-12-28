# Declare structural native interfaces for static type checking only.
from typing import Protocol

from scratchpad_core import Range
from scratchpad_qt import QtGui, QtWidgets

__all__ = [
    "ClipboardAccess", "ClipboardState", "EditorState",
    "TransactionWindow", "WindowState",
]


# Describe the clipboard boundary without a runtime implementation.
class ClipboardAccess(Protocol):
    """Text clipboard boundary shared with the in-memory test double."""

    # Separate unavailable non-text data from an empty textual clipboard.
    def read(self) -> bytes | None: ...

    # Make success observable before callers commit destructive document edits.
    def write(self, data: bytes) -> bool: ...


class ClipboardState(ClipboardAccess, Protocol):
    """Native clipboard handle exposed by the concrete adapter."""

    @property
    # Expose the native clipboard instance for read-only lifecycle checks.
    def qt(self) -> QtGui.QClipboard: ...


class EditorState(Protocol):
    """Read the editor-specific properties needed by window validators."""

    shortcuts_enabled: bool

    # Access the native byte length rather than counting Unicode characters.
    def length(self) -> int: ...

    # Read native selection pairs independently of the empty-selection flag.
    def raw_ranges(self) -> list[Range]: ...


class TransactionWindow(Protocol):
    """Read-only tab and clipboard capabilities needed by transactions."""

    @property
    # Expose the native tab container for transaction origin checks.
    def tabs(self) -> QtWidgets.QTabWidget: ...

    @property
    # Expose the clipboard backend without requiring other window controls.
    def clipboard(self) -> ClipboardAccess: ...


class WindowState(TransactionWindow, Protocol):
    """Public Qt and scratchpad state consumed by window predicates."""

    buttons: dict[str, QtWidgets.QPushButton]
    arrow_buttons: dict[str, QtWidgets.QPushButton]

    @property
    # Expose Qt shortcut toggle for read-only state validation.
    def shortcut_toggle(self) -> QtWidgets.QPushButton: ...

    editor: EditorState
