# Application entry point and compatibility exports.

"""Memory-only tabbed scratchpad using native Scintilla."""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from typing import cast

# Keep public Qt aliases for scripts/tests using the historical entry point.
import scratchpad_contracts as deal
import scratchpad_native_contracts as native
import scratchpad_window_invariants as wi
from scratchpad_clipboard import clipboard_transfer
from scratchpad_core import (
    TypingPlan,
    complement,
    merge_ranges,
    normalize,
    selection_bytes,
    typing_carets,
    union_ranges,
)
from scratchpad_editor import (
    WINDOWS_KEYPAD_ARROW_VIRTUAL_KEYS,
    Editor,
)
from scratchpad_keys import (
    ACTIONS,
    ARROWS,
    NAVIGATION,
    KeyEvent,
    is_keypad_navigation,
    route_key,
)
from scratchpad_qt import (
    Event,
    Key,
    Mod,
    Qsci,
    Qt,
    QtCore,
    QtGui,
    QtWidgets,
    S,
    sip,
)
from scratchpad_window import Scratchpad

__all__ = [
    "ACTIONS",
    "ARROWS",
    "NAVIGATION",
    "WINDOWS_KEYPAD_ARROW_VIRTUAL_KEYS",
    "Editor",
    "Event",
    "Key",
    "KeyEvent",
    "Mod",
    "Qsci", "Qt", "QtCore", "QtGui", "QtWidgets",
    "S",
    "Scratchpad",
    "TypingPlan",
    "clipboard_transfer",
    "complement",
    "is_keypad_navigation",
    "main",
    "merge_ranges",
    "normalize",
    "route_key",
    "selection_bytes",
    "sip",
    "start_application",
    "typing_carets",
    "union_ranges",
]


# Keep the window alive alongside the Qt application for the full event loop.
LaunchSession = tuple[QtWidgets.QApplication, Scratchpad]

# Check the specific application-owned window type without a circular import.
_launch_window: Callable[[Sequence[str], LaunchSession], bool] = (
    # The second result component is a concrete Scratchpad, not any QWidget.
    lambda arguments, result: isinstance(cast(object, result[1]), Scratchpad)
)


# Application construction and showing a native window require GUI effects.
@deal.has("io", "global")
# Use the actual native clipboard transfer.
@deal.ensure(
    wi.LAUNCH_POST[11], message="launch uses native clipboard backend"
)
# Initial tab identity does not come from a filename.
@deal.ensure(wi.LAUNCH_POST[10], message="launch uses default tab name")
# Startup always enables allowed shortcuts.
@deal.ensure(wi.LAUNCH_POST[9], message="launch enables shortcuts")
# Initial native text is empty.
@deal.ensure(wi.LAUNCH_POST[8], message="launch document is empty")
# Startup creates only one tab.
@deal.ensure(wi.LAUNCH_POST[7], message="launch has exactly one tab")
# File paths and other command arguments never reach Qt.
@deal.ensure(
    wi.LAUNCH_POST[6], message="launch passes only executable argument"
)
# The window and GUI application must belong to the same native thread.
@deal.ensure(wi.LAUNCH_POST[5], message="launch window belongs to GUI thread")
# A top-level window is registered by the native library.
@deal.ensure(wi.LAUNCH_POST[4], message="launch window is top level")
# The actual window is shown before running the event loop.
@deal.ensure(wi.LAUNCH_POST[3], message="launch window is visible")
# Return the concrete scratchpad.
@deal.ensure(_launch_window, message="launch window is a scratchpad")
# Return the active process Qt application.
@deal.ensure(wi.LAUNCH_POST[2], message="launch application is Qt singleton")
# Application must be a GUI application.
@deal.ensure(wi.LAUNCH_POST[1], message="launch application is graphical")
# Preserve ownership references to both application and window.
@deal.ensure(
    wi.LAUNCH_POST[0], message="launch retains application and window"
)
# The executable argument is textual.
@deal.pre(wi.LAUNCH_PRE[4], message="launch executable argument is a string")
# An executable argument must be present.
@deal.pre(wi.LAUNCH_PRE[3], message="launch has an executable argument")
# Do not treat the characters of a path as individual arguments.
@deal.pre(wi.LAUNCH_PRE[2], message="launch receives an argument sequence")
# Construct native GUI objects only from the Python main thread.
@deal.pre(wi.LAUNCH_PRE[1], message="launch runs on main thread")
# Creating a second Qt application in the process is unsafe.
@deal.pre(wi.LAUNCH_PRE[0], message="launch starts without a Qt application")
# Separate testable native startup from the library-owned event loop.
def start_application(arguments: Sequence[str]) -> LaunchSession:
    """Create a fresh visible scratchpad without running the event loop."""
    # Ignore positional filenames and application flags: not a file editor.
    app = QtWidgets.QApplication([arguments[0]])
    window = Scratchpad()
    window.show()
    return app, window


# Native GUI event loop mutates external application state.
@deal.has('io', 'global')
# The native event-loop status must fit the actual C integer width.
@deal.ensure(native.MAIN_PREDICATES[6],
             message='Qt exit status fits native integer')
# Qt exit status is an integer.
@deal.ensure(native.MAIN_PREDICATES[3],
             message='Qt exit status is an integer')
# Executable argument is a string.
@deal.pre(native.MAIN_PREDICATES[2],
          message='executable argument is a string')
# Process has an executable argument.
@deal.pre(native.MAIN_PREDICATES[1],
          message='process has an executable argument')
# Arguments must be a sequence rather than one string of path characters.
@deal.pre(native.MAIN_PREDICATES[5],
          message='process arguments are a sequence')
# Native GUI construction must occur on the main thread.
@deal.pre(native.MAIN_PREDICATES[4],
          message='entry point runs on main thread')
# Entry point starts without an existing Qt application.
@deal.pre(native.MAIN_PREDICATES[0],
          message='entry point starts without an existing Qt application')
# Start Qt with only the executable name so file arguments cannot load
# documents.
def main() -> int:
    """Start a fresh memory-only tabbed window and run Qt’s event loop."""
    # Retain the launch session (and its window) until Qt's loop exits.
    session = start_application(sys.argv)
    return session[0].exec()


if __name__ == "__main__":
    sys.exit(main())
