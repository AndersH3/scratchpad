# Isolated real Qt startup, contract witnesses and native event-loop checks.
"""Test the graphical startup boundary in fresh Python subprocesses."""

import os
import subprocess
import sys
import unittest
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from ctypes import c_int, sizeof
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast
from unittest.mock import patch

import deal
from deal.introspection import Ensure

from scratchpad import (
    LaunchSession,
    QtCore,
    QtWidgets,
    Scratchpad,
    main,
    start_application,
)
from tests.test_contracts import introspection_api, validate_result
from tests.widget_fixture import MemoryClipboard


# Test the contract checks without constructing a QApplication in the parent.
def child_startup() -> int:
    """Run isolated native startup checks and return the Qt exit code."""
    case = unittest.TestCase()
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(start_application, ["scratchpad.py"])
        with case.assertRaisesRegex(deal.PreContractError, "main thread"):
            _ = future.result(timeout=5)
    for invalid, message in (
        ("scratchpad.py", "argument sequence"),
        ([], "executable argument"),
        ([123], "argument is a string"),
    ):
        with case.subTest(message=message), case.assertRaisesRegex(
            deal.PreContractError, message
        ):
            _ = start_application(cast(Sequence[str], invalid))

    # Pass a real synthetic filename and Qt option. Neither is consumed.
    with TemporaryDirectory() as folder:
        file = Path(folder) / "must-not-load.txt"
        _ = file.write_text("not a scratchpad document", encoding="utf-8")
        arguments = ["scratchpad.py", str(file), "-platform", "not-a-platform"]
        session = start_application(arguments)
        case.assertEqual(session[0].arguments(), ["scratchpad.py"])
        case.assertEqual(session[1].editor.contents(), b"")
        case.assertTrue(session[1].isVisible())
        case.assertEqual(
            file.read_text(encoding="utf-8"), "not a scratchpad document"
        )
        with case.assertRaisesRegex(deal.PreContractError, "without a Qt"):
            _ = start_application(arguments)

    check_launch_postconditions(case, arguments, session)

    # Run the actual Qt event loop and propagate the timer exit status.
    QtCore.QTimer.singleShot(0, partial(session[0].exit, 17))
    return session[0].exec()


# Challenge the individual postconditions separately from native construction.
def check_launch_postconditions(
    case: unittest.TestCase, arguments: list[str], session: LaunchSession
) -> None:
    """Observe native state and challenge every startup result predicate."""
    checks = {
        item.message: item
        for item in introspection_api.get_contracts(start_application)
        if isinstance(item, Ensure)
    }
    # Challenge structural return, GUI application and scratchpad types.
    wrong_app = cast(QtWidgets.QApplication, cast(object, None))
    wrong_window = QtWidgets.QWidget()
    for message, invalid_result in (
        ("launch retains application and window", session[0]),
        ("launch application is graphical",
         (wrong_app, session[1])),
        ("launch window is a scratchpad",
         (session[0], cast(Scratchpad, wrong_window))),
    ):
        with case.subTest(message=message), case.assertRaises(
            deal.PostContractError
        ):
            validate_result(checks[message], (arguments,), invalid_result)

    # Each remaining witness changes only the specific returned/observed state.
    for message, target, attribute, bad in (
        ("launch application is Qt singleton", QtCore.QCoreApplication,
         "instance", None),
        ("launch window belongs to GUI thread", session[1],
         "thread", None),
        ("launch window is top level", session[0], "topLevelWidgets", []),
        ("launch passes only executable argument", session[0],
         "arguments", ["scratchpad.py", "file.txt"]),
    ):
        with (
            case.subTest(message=message),
            patch.object(target, attribute, return_value=bad),
            case.assertRaises(deal.PostContractError),
        ):
            validate_result(checks[message], (arguments,), session)

    # Use the actual native state for the remaining distinct startup checks.
    session[1].hide()
    with case.assertRaises(deal.PostContractError):
        validate_result(
            checks["launch window is visible"], (arguments,), session
        )
    session[1].show()
    case.assertTrue(session[1].perform("create_tab"))
    with case.assertRaises(deal.PostContractError):
        validate_result(
            checks["launch has exactly one tab"], (arguments,), session
        )
    case.assertTrue(session[1].perform("delete_tab"))
    session[1].editor.replace_ranges([(0, 0)], b"old")
    with case.assertRaises(deal.PostContractError):
        validate_result(
            checks["launch document is empty"], (arguments,), session
        )
    case.assertTrue(session[1].perform("clear_tab"))
    session[1].set_shortcuts_enabled(False)
    with case.assertRaises(deal.PostContractError):
        validate_result(
            checks["launch enables shortcuts"], (arguments,), session
        )
    session[1].set_shortcuts_enabled(True)
    session[1].tabs.setTabText(0, "filename")
    with case.assertRaises(deal.PostContractError):
        validate_result(
            checks["launch uses default tab name"], (arguments,), session
        )
    session[1].tabs.setTabText(0, "Tab 1")
    with (
        patch.object(session[1], "clipboard", MemoryClipboard().transfer),
        case.assertRaises(deal.PostContractError),
    ):
        validate_result(
            checks["launch uses native clipboard backend"],
            (arguments,), session
        )


# Verify the existing main() compatibility callable in a separate process.
def child_main() -> int:
    """Schedule a controlled exit while still using native startup and main."""
    case = unittest.TestCase()
    # Challenge the public entry boundary before starting the Qt process.
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(main)
        with case.assertRaisesRegex(deal.PreContractError, "main thread"):
            _ = future.result(timeout=5)
    with (
        patch.object(sys, "argv", "scratchpad.py"),
        case.assertRaisesRegex(
            deal.PreContractError, "arguments are a sequence"
        ),
    ):
        _ = main()
    checks = {
        item.message: item
        for item in introspection_api.get_contracts(main)
        if isinstance(item, Ensure)
    }
    # Test the real status contract independently, not an impossible Qt call.
    outside = 1 << (8 * sizeof(c_int))
    with case.assertRaises(deal.PostContractError):
        validate_result(
            checks["Qt exit status fits native integer"], (), outside
        )

    # Launch a real GUI and schedule Qt to exit only once its loop runs.
    def timed_launch(arguments: Sequence[str]) -> LaunchSession:
        """Observe the actual application and keep its real window alive."""
        session = start_application(arguments)
        QtCore.QTimer.singleShot(0, partial(session[0].exit, 23))
        return session

    with patch("scratchpad.start_application", side_effect=timed_launch):
        return main()


class StartupTests(unittest.TestCase):
    """Keep Qt's process singleton isolated from the shared widget fixture."""

    # Both success and each negative startup predicate execute in the child.
    def test_startup_native_process_and_witnesses(self) -> None:
        """Complete the startup checks and propagate native exit status."""
        child = subprocess.run(
            [sys.executable, "-m", "tests.test_startup", "startup"],
            env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(child.returncode, 17, child.stdout + child.stderr)

    # The compatibility entry point keeps its integer exit-code behavior.
    def test_main_uses_native_launch_and_event_loop(self) -> None:
        """Existing callers still receive the actual Qt exit status."""
        child = subprocess.run(
            [sys.executable, "-m", "tests.test_startup", "main"],
            env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(child.returncode, 23, child.stdout + child.stderr)


if __name__ == "__main__":
    sys.exit(child_startup() if sys.argv[-1] == "startup" else child_main())
