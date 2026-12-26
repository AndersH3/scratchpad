"""Regression tests for the exact development-only diagnostic exception."""

import io
import json
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from scratchpad_quality import (
    ANALYZERS,
    approved_flake8,
    approved_pylint,
    callback_line,
    main,
    report_counts,
)


class QualityTests(unittest.TestCase):
    """Check that unrelated diagnostics can never count as accepted."""

    def test_callback_exception_requires_expected_class_and_override(
        self,
    ) -> None:
        """Find the intended method only, including after line movement."""
        outside = (
            "class Other:\n    @override\n    def eventFilter(self): ...\n"
        )
        no_override = "class Editor:\n    def eventFilter(self): ...\n"
        source = (
            "class Editor:\n    @override\n    def eventFilter(self): ...\n"
        )
        self.assertIsNone(callback_line(outside))
        self.assertIsNone(callback_line(no_override))
        self.assertEqual(callback_line(source), 3)
        self.assertEqual(callback_line("\n\n" + source), 5)

    def test_only_exact_pylint_diagnostic_is_accepted(self) -> None:
        """Reject wrong object, source path, diagnostic code or line."""
        good: dict[str, object] = {
            "path": "scratchpad.py", "obj": "Editor.eventFilter",
            "messageId": "C0103", "line": 305,
        }
        self.assertTrue(approved_pylint(good, 305))
        self.assertFalse(approved_pylint(good, None))
        for key, wrong in (
            ("path", "other.py"), ("obj", "Other.eventFilter"),
            ("messageId", "E0103"), ("line", 304),
        ):
            with self.subTest(key=key):
                self.assertFalse(approved_pylint({**good, key: wrong}, 305))

    def test_only_exact_flake8_diagnostic_is_accepted(self) -> None:
        """Reject another file, line, diagnostic or method."""
        good = (
            "scratchpad.py:305:10: N802 "
            "function name 'eventFilter' should be lowercase"
        )
        self.assertTrue(approved_flake8(good, 305))
        self.assertFalse(approved_flake8(good, None))
        for old, new in (
            ("scratchpad.py", "tests/test_example.py"), ("305", "306"),
            ("N802", "E802"), ("eventFilter", "keyPressEvent"),
        ):
            with self.subTest(old=old):
                self.assertFalse(
                    approved_flake8(good.replace(old, new), 305)
                )
        self.assertEqual(
            report_counts(ANALYZERS[-1], good + "\nextra finding", 305),
            (2, 1),
        )
        # Never accept several instances for a single approved method.
        self.assertEqual(
            report_counts(ANALYZERS[-1], good + "\n" + good, 305),
            (2, 1),
        )

    def test_invalid_report_is_not_treated_as_empty(self) -> None:
        """Malformed tool reports fail instead of reporting zero findings."""
        with self.assertRaises(ValueError):
            _ = report_counts(ANALYZERS[0], "not JSON", 305)
        with self.assertRaises(KeyError):
            _ = report_counts(ANALYZERS[0], "{}", 305)
        with self.assertRaises(TypeError):
            _ = report_counts(ANALYZERS[0], '{"messages": {}}', 305)

    def test_gate_fails_closed_on_tool_failure(self) -> None:
        """Even with empty JSON, failed tools cannot yield a passing gate."""
        # Simulate all five tool outputs. A nonzero exit with an empty
        # diagnostic list must be treated as a tool failure, not a pass.
        outputs = (
            '{"messages": []}', '{"messages": []}',
            '{"generalDiagnostics": []}', "[]", "",
        )
        for index, analyzer in enumerate(ANALYZERS):
            with self.subTest(tool=analyzer.name):
                reports = [
                    subprocess.CompletedProcess(
                        [entry.name], 2 if i == index else 0, output, "",
                    )
                    for i, (entry, output) in enumerate(
                        zip(ANALYZERS, outputs, strict=True)
                    )
                ]
                with (
                    patch("scratchpad_quality.subprocess.run",
                          side_effect=reports) as runner,
                    redirect_stdout(io.StringIO()),
                    redirect_stderr(io.StringIO()),
                ):
                    self.assertEqual(main(), 1)
                    self.assertEqual(runner.call_count, len(ANALYZERS))

    def test_gate_reports_raw_and_actionable_counts(self) -> None:
        """An approved diagnostic stays in raw counts; another one fails."""
        line = 305
        item = {
            "path": "scratchpad.py", "obj": "Editor.eventFilter",
            "messageId": "C0103", "line": line,
        }
        flake8 = (
            f"scratchpad.py:{line}:10: N802 "
            "function name 'eventFilter' should be lowercase"
        )
        for extra in (False, True):
            pylint = {"messages": [item, item] if extra else [item]}
            outputs = (
                json.dumps(pylint), '{"messages": []}',
                '{"generalDiagnostics": []}', "[]", flake8,
            )
            reports = [
                subprocess.CompletedProcess(
                    [entry.name], entry.finding_status if raw else 0,
                    output, "",
                )
                for entry, output, raw in zip(
                    ANALYZERS, outputs, (1, 0, 0, 0, 1), strict=True
                )
            ]
            out = io.StringIO()
            with (
                self.subTest(extra=extra),
                patch("scratchpad_quality.callback_line", return_value=line),
                patch("scratchpad_quality.subprocess.run",
                      side_effect=reports),
                redirect_stdout(out),
            ):
                self.assertEqual(main(), int(extra))
                expected = (
                    f"Raw: {1+int(extra)}; approved: 1; "
                    + f"actionable: {int(extra)}"
                )
                self.assertIn(expected, out.getvalue())
                self.assertIn(json.dumps(pylint), out.getvalue())
