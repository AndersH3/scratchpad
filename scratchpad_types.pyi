# Declare structural native interfaces for static type checking only.
from collections.abc import Callable
from typing import Protocol

from scratchpad_clipboard import ClipboardRequest, ClipboardResult
from scratchpad_core import Range
from scratchpad_qt import QtWidgets

__all__ = [
    "ClipboardAccess", "EditorState",
    "TransactionWindow", "WindowState",
]


# A clipboard backend distinguishes read, text write, and explicit clear.
ClipboardAccess = Callable[[ClipboardRequest], ClipboardResult]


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
