# Shared native Qt widget fixture and controllable clipboard test double.

"""Shared offscreen native-widget fixture and QtTest functions."""

import os
import unittest
from collections.abc import Callable, Sequence
from functools import cached_property
from importlib import import_module
from typing import TYPE_CHECKING, ClassVar, cast

from scratchpad import (
    Editor,
    Key,
    Qt,
    QtCore,
    QtGui,
    QtWidgets,
    Scratchpad,
)
from scratchpad_clipboard import ClipboardRequest, ClipboardResult
from scratchpad_compat import override
from scratchpad_core import Range
from scratchpad_keys import ModifierFlags
from scratchpad_qt import NO_MODIFIER

_ = os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


# QtTest must come from the binding selected by scratchpad, not whichever
# QtTest happens to be importable. PyQt6.QtTest can exist even if
# PyQt6.Qsci is missing and scratchpad falls back to PyQt5.
if TYPE_CHECKING:
    from PyQt5.QtTest import QTest
else:
    QTest = import_module(f"{QtCore.__package__}.QtTest").QTest

__all__ = [
    "KEY_CLICK",
    "KEY_CLICKS",
    "MOUSE_CLICK",
    "MOUSE_CLICK_AT",
    "MOUSE_PRESS",
    "MOUSE_RELEASE",
    "WAIT",
    "MemoryClipboard",
    "QTest",
    "WidgetTestCase",
]

# SIP's Qt5 stubs describe these namespace functions as instance methods.
# Bind the actual static functions once with their real call signatures.
KEY_CLICK = cast(
    Callable[[QtWidgets.QWidget, Key, ModifierFlags], None], QTest.keyClick
)
KEY_CLICKS = cast(Callable[[QtWidgets.QWidget, str], None], QTest.keyClicks)
MOUSE_CLICK = cast(
    Callable[[QtWidgets.QWidget | None, Qt.MouseButton], None],
    QTest.mouseClick,
)
MOUSE_CLICK_AT = cast(
    Callable[
        [QtWidgets.QWidget, Qt.MouseButton, ModifierFlags, QtCore.QPoint],
        None,
    ],
    QTest.mouseClick,
)
MOUSE_PRESS = cast(
    Callable[[QtWidgets.QWidget, Qt.MouseButton], None], QTest.mousePress
)
MOUSE_RELEASE = cast(
    Callable[[QtWidgets.QWidget, Qt.MouseButton], None], QTest.mouseRelease
)
WAIT = cast(Callable[[int], None], QTest.qWait)


class MemoryClipboard:
    """Deterministic clipboard double supporting non-text and failed writes."""

    # Initialize an isolated textual clipboard with an independently injectable
    # write failure.
    def __init__(self) -> None:
        self.data: bytes | None = b""
        self.fail_write: bool = False

    # Provide deterministic bytes or the explicit non-text sentinel to the
    # editor.
    def read(self) -> bytes | None:
        """Return the simulated clipboard payload."""
        return self.data

    # Simulate successful and rejected clipboard writes without touching the
    # desktop.
    def write(self, data: bytes) -> bool:
        """Simulate clipboard writes, optionally failing without a change."""
        if self.fail_write:
            return False
        self.data = data
        return True

    # Adapt the controllable test-double hooks to the one-observation API.
    def transfer(self, data: ClipboardRequest = None) -> ClipboardResult:
        """Return the simulated observation with the requested write status."""
        verified = None if data is None else self.write(
            b"" if data == "clear" else data
        )
        payload = self.read() if data is None else self.data
        return ClipboardResult(
            payload != b"", payload not in (None, b""),
            payload, verified, False
        )


class WidgetTestCase(unittest.TestCase):
    """Exercise the real widget against isolated clipboard state."""

    app: ClassVar[QtWidgets.QApplication]

    @cached_property
    # Lazily allocate a per-test clipboard to avoid cross-test state leakage.
    def clipboard(self) -> MemoryClipboard:
        """The test's private clipboard, built lazily after Qt starts."""
        return MemoryClipboard()

    @cached_property
    # Construct the widget only when a Qt application is available.
    def window(self) -> Scratchpad:
        """Create the test widget only after setUpClass establishes Qt."""
        return Scratchpad(self.clipboard.transfer)

    @property
    # Resolve the native editor from this test's current page rather than
    # caching stale pages.
    def editor(self) -> Editor:
        """Expose the actual native editor belonging to this test's window."""
        return self.window.editor

    @classmethod
    @override
    # Create or reuse the shared application once before any native widget is
    # constructed.
    def setUpClass(cls) -> None:
        """Start or reuse the shared Qt application before constructing
        widgets.
        """
        app = QtWidgets.QApplication.instance()
        cls.app = (
            app
            if isinstance(app, QtWidgets.QApplication)
            else QtWidgets.QApplication([])
        )

    @override
    # Prepare a fresh visible editor and clipboard state for each feature test.
    def setUp(self) -> None:
        """Show a fresh widget with an isolated clipboard for each test."""
        self.window.show()
        self.editor.setFocus()
        self.app.processEvents()

    @override
    # Dispose the test window and advance Qt events to avoid leaking native
    # objects.
    def tearDown(self) -> None:
        """Close the widget and process pending Qt deletion events."""
        _ = self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    # Populate the native byte document and configure directed range selections
    # for a test.
    def document(self, data: bytes, ranges: Sequence[Range] = ()) -> None:
        """Load the test data and set the supplied byte selections."""
        self.editor.replace_ranges([(0, self.editor.length())], data)
        self.editor.set_ranges(list(ranges))
        self.window.refresh_buttons()
        self.app.processEvents()

    # Exercise the real common dispatcher rather than a test-only editing
    # shortcut.
    def action(self, name: str) -> bool:
        """Invoke exactly the same dispatcher as a toolbar button."""
        return self.window.perform(name)

    # Send a native Qt key press and allow pending widget signals to be
    # processed.
    def key(self, key: Key, mods: ModifierFlags = NO_MODIFIER) -> None:
        """Deliver a real Qt key click and process pending events."""
        KEY_CLICK(self.editor, key, mods)
        self.app.processEvents()

    # Hold a real mouse button through repeat intervals to test GUI command
    # repeat.
    def hold_repeat_button(self, button: QtWidgets.QPushButton) -> None:
        """Hold a native button through several 30-ms repeat intervals."""
        button.setAutoRepeatDelay(30)
        button.setAutoRepeatInterval(30)
        MOUSE_PRESS(button, Qt.MouseButton.LeftButton)
        WAIT(115)
        MOUSE_RELEASE(button, Qt.MouseButton.LeftButton)

    # Deliver an explicit auto-repeat key event and check the filter consumed
    # it.
    def repeat_key(
        self, key: Key, mods: ModifierFlags = NO_MODIFIER
    ) -> None:
        """Deliver a native auto-repeat event and verify it was consumed."""
        event = QtGui.QKeyEvent(
            QtCore.QEvent.Type.KeyPress, key, mods, "", True
        )
        self.assertTrue(self.app.sendEvent(self.editor, event))
        self.assertTrue(event.isAccepted())
