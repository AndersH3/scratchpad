# Developer gate report-schema, exception and subprocess failure tests.

"""Regression tests for the exact development-only diagnostic exception."""

import ast
import io
import json
import re
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast
from unittest.mock import patch

import deal
from deal.introspection import Ensure

from scratchpad_process import ProcessResult, ProcessTimeout
from scratchpad_quality import (
    ANALYZER_TIMEOUT_SECONDS,
    ANALYZERS,
    NATIVE_QT_MODULES,
    analysis_files,
    approved_flake8,
    approved_pylint,
    callback_line,
    main,
    report_counts,
    run_analyzer,
)
from scratchpad_reports import (
    ProspectorEvidence,
    prospector_evidence,
    radon_count,
)
from tests.test_contracts import introspection_api, validate_result


# Build an independent fixture that represents the exact permitted raw
# diagnostic.
def pylint_callback(line: int) -> dict[str, object]:
    """Provide a representative raw record from the pinned Pylint."""
    return {
        "path": "scratchpad_editor.py",
        "obj": "Editor.eventFilter",
        "messageId": "C0103",
        "line": line,
        "type": "convention",
        "symbol": "invalid-name",
        "message": (
            'Method name "eventFilter" doesn\'t conform to snake_case '
            "naming style"
        ),
    }


# Build a clean fixture from the project's directly declared outer blocks.
def radon_fixture(files: list[str]) -> dict[str, object]:
    """Use AST declarations, independently of the report validator."""
    report: dict[str, object] = {}
    for name in files:
        tree = ast.parse(
            (Path(__file__).resolve().parents[1] / name).read_bytes()
        )
        blocks: list[tuple[
            str, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
        ]] = [
            ("function", node) for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                blocks.append(("class", node))
                blocks.extend(
                    ("method", child) for child in node.body
                    if isinstance(
                        child, (ast.FunctionDef, ast.AsyncFunctionDef)
                    )
                )
        if blocks:
            report[name] = [
                {"type": kind, "name": item.name, "lineno": item.lineno,
                 "col_offset": item.col_offset, "rank": "A", "complexity": 1}
                for kind, item in blocks
            ]
    return report


# Construct the pinned tool summary shapes without relying on the production
# parser.
def valid_reports(
    pylint_records: list[dict[str, object]], flake8: str = ""
) -> tuple[str, ...]:
    """Independent fixture for each pinned tool's required report fields."""
    files = len(analysis_files())
    # Independent complete metrics fixture, including suppression counters.
    metrics = {
        "SEVERITY.HIGH": 0, "SEVERITY.MEDIUM": 0,
        "SEVERITY.LOW": 0, "SEVERITY.UNDEFINED": 0,
        "CONFIDENCE.HIGH": 0, "CONFIDENCE.MEDIUM": 0,
        "CONFIDENCE.LOW": 0, "CONFIDENCE.UNDEFINED": 0,
        "loc": 0, "nosec": 0, "skipped_tests": 0,
    }
    return (
        json.dumps(
            {
                "messages": pylint_records,
                "statistics": {
                    "messageTypeCount": {
                        "fatal": 0,
                        "error": 0,
                        "warning": 0,
                        "refactor": 0,
                        "convention": len(pylint_records),
                        "info": 0,
                    },
                    "modulesLinted": files + 2,
                },
            }
        ),
        json.dumps(
            {
                "messages": [],
                "summary": {
                    "message_count": 0,
                    "tools": [
                        "dodgy", "mccabe", "profile-validator",
                        "pycodestyle", "pyflakes", "pylint",
                    ],
                },
                "profile": {
                    "pylint": {
                        "options": {
                            "extension-pkg-allow-list": (
                                "PyQt5.QtCore,PyQt5.QtGui,PyQt5.QtWidgets,"
                                "PyQt5.Qsci,PyQt5.sip,PyQt5.QtTest,"
                                "PyQt6.QtCore,PyQt6.QtGui,PyQt6.QtWidgets,"
                                "PyQt6.Qsci,PyQt6.sip,PyQt6.QtTest"
                            ),
                        }
                    }
                },
            }
        ),
        json.dumps(
            {
                "generalDiagnostics": [],
                "summary": {
                    "filesAnalyzed": files,
                    "errorCount": 0,
                    "warningCount": 0,
                    "informationCount": 0,
                },
            }
        ),
        "[]",
        flake8,
        json.dumps(radon_fixture(analysis_files())),
        "",
        json.dumps(
            {
                "results": [],
                "errors": [],
                "metrics": {
                    **{path: dict(metrics) for path in analysis_files()},
                    "_totals": dict(metrics),
                },
            }
        ),
        "",
    )


class QualityTests(unittest.TestCase):
    """Check that unrelated diagnostics can never count as accepted."""

    # Exercise actual root inventory rather than an artificial result.
    def test_analysis_files_rejects_resolved_aliases(self) -> None:
        """Reject external symlinks and duplicate resolved source paths."""
        with TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            root = base / "repo"
            root.mkdir()
            (root / "tests").mkdir()
            (root / "module.py").touch()
            (root / "tests" / "test_module.py").touch()
            with patch("scratchpad_quality.ROOT", root):
                self.assertEqual(
                    analysis_files(),
                    ["module.py", str(Path("tests/test_module.py"))],
                )
                alias = root / "alias.py"
                try:
                    alias.symlink_to(root / "module.py")
                except OSError:
                    self.skipTest("Host does not support creating symlinks")
                with self.assertRaises(ValueError):
                    _ = analysis_files()
                alias.unlink()
                outside = base / "external.py"
                outside.touch()
                alias.symlink_to(outside)
                with self.assertRaises(ValueError):
                    _ = analysis_files()

    # Command-option names and line separators cannot become tool arguments.
    def test_analysis_files_rejects_unsafe_names(self) -> None:
        """Fail closed for a source filename that is a command option."""
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "tests").mkdir()
            (root / "-bad.py").touch()
            with (
                patch("scratchpad_quality.ROOT", root),
                self.assertRaises(ValueError),
            ):
                _ = analysis_files()

    # Check that source shifts work but similarly named methods cannot acquire
    # the exception.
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
        for ambiguous in (
            source + source,
            source + "    def eventFilter(self): ...\n",
            source.replace("def eventFilter", "async def eventFilter"),
            source.replace("@override", "@override\n    @override"),
            source.replace("@override", "@typing.override"),
        ):
            with self.subTest(source=ambiguous):
                self.assertIsNone(callback_line(ambiguous))

    # Mutate raw diagnostic identity fields individually to test narrow
    # acceptance.
    def test_only_exact_pylint_diagnostic_is_accepted(self) -> None:
        """Reject wrong object, source path, diagnostic code or line."""
        good = pylint_callback(305)
        self.assertTrue(approved_pylint(good, 305))
        self.assertFalse(approved_pylint(good, None))
        for key, wrong in (
            ("path", "other.py"),
            ("obj", "Other.eventFilter"),
            ("messageId", "E0103"),
            ("line", 304),
            ("symbol", "other"),
            ("type", "error"),
            ("message", "A different naming finding"),
        ):
            with self.subTest(key=key):
                self.assertFalse(approved_pylint({**good, key: wrong}, 305))

    # JSON Boolean values compare equal to the integers zero and one in Python.
    def test_pylint_line_must_be_exact_integer(self) -> None:
        """Never approve a Boolean masquerading as a diagnostic line."""
        self.assertTrue(approved_pylint(pylint_callback(1), 1))
        self.assertFalse(
            approved_pylint({**pylint_callback(1), "line": True}, 1)
        )

    # Challenge location, text and duplicate handling without weakening the
    # approved exception.
    def test_only_exact_flake8_diagnostic_is_accepted(self) -> None:
        """Reject another file, line, diagnostic or method."""
        good = (
            "scratchpad_editor.py:305:10: N802 "
            "function name 'eventFilter' should be lowercase"
        )
        self.assertTrue(approved_flake8(good, 305))
        self.assertFalse(approved_flake8(good, None))
        for old, new in (
            ("scratchpad_editor.py", "tests/test_example.py"),
            ("305", "306"),
            ("N802", "E802"),
            ("eventFilter", "keyPressEvent"),
        ):
            with self.subTest(old=old):
                self.assertFalse(approved_flake8(good.replace(old, new), 305))
        for column in ("0", "01", "-1", "+1", "١", "zero", "10\n"):
            with self.subTest(column=column):
                self.assertFalse(
                    approved_flake8(good.replace(":10:", f":{column}:"), 305)
                )
        self.assertFalse(approved_flake8("junk " + good, 305))
        self.assertFalse(approved_flake8(good + "\n", 305))
        self.assertEqual(
            report_counts(ANALYZERS[4], good + "\nextra finding", 305),
            (2, 1),
        )
        # Never accept several instances for a single approved method.
        self.assertEqual(
            report_counts(ANALYZERS[4], good + "\n" + good, 305),
            (2, 1),
        )

    # Pass malformed JSON and wrong object shapes to the real report parser.
    def test_invalid_report_is_not_treated_as_empty(self) -> None:
        """Malformed tool reports fail instead of reporting zero findings."""
        with self.assertRaises(ValueError):
            _ = report_counts(ANALYZERS[0], "not JSON", 305)
        with self.assertRaises(KeyError):
            _ = report_counts(ANALYZERS[0], "{}", 305)
        with self.assertRaises(TypeError):
            _ = report_counts(ANALYZERS[0], '{"messages": {}}', 305)

    # Simulate a failing analyzer in every position and verify later tools run.
    def test_gate_fails_closed_on_tool_failure(self) -> None:
        """Even with empty JSON, failed tools cannot yield a passing gate."""
        # Simulate all nine tool outputs. A nonzero exit with an empty
        # diagnostic list must be treated as a tool failure, not a pass.
        outputs = valid_reports([])
        for index, analyzer in enumerate(ANALYZERS):
            with self.subTest(tool=analyzer.name):
                reports = [
                    ProcessResult(
                        (entry.name,),
                        2 if i == index else 0,
                        output,
                        "",
                    )
                    for i, (entry, output) in enumerate(
                        zip(ANALYZERS, outputs, strict=True)
                    )
                ]
                with (
                    patch(
                        "scratchpad_quality.run_python_module",
                        side_effect=reports,
                    ) as runner,
                    redirect_stdout(io.StringIO()),
                    redirect_stderr(io.StringIO()),
                ):
                    result = main()
                    self.assertEqual(result.exit_code, 1)
                    self.assertEqual(
                        result.outcomes,
                        tuple((entry.name, i != index)
                              for i, entry in enumerate(ANALYZERS)),
                    )
                    self.assertEqual(result.files, tuple(analysis_files()))
                    self.assertEqual(runner.call_count, len(ANALYZERS))

    # Check that the approved raw diagnostic remains visible and duplicates
    # still fail.
    def test_gate_reports_raw_and_actionable_counts(self) -> None:
        """An approved diagnostic stays in raw counts; another one fails."""
        line = 305
        item = pylint_callback(line)
        flake8 = (
            f"scratchpad_editor.py:{line}:10: N802 "
            "function name 'eventFilter' should be lowercase"
        )
        for extra in (False, True):
            outputs = valid_reports([item, item] if extra else [item], flake8)
            reports = [
                ProcessResult(
                    (entry.name,),
                    entry.finding_status if raw else 0,
                    output,
                    "",
                )
                for entry, output, raw in zip(
                    ANALYZERS, outputs, (1, 0, 0, 0, 1, 0, 0, 0, 0),
                    strict=True
                )
            ]
            out = io.StringIO()
            with (
                self.subTest(extra=extra),
                patch("scratchpad_quality.callback_line", return_value=line),
                patch(
                    "scratchpad_quality.run_python_module", side_effect=reports
                ),
                redirect_stdout(out),
            ):
                self.assertEqual(main().exit_code, int(extra))
                expected = (
                    f"Raw: {1 + int(extra)}; approved: 1; "
                    + f"actionable: {int(extra)}"
                )
                self.assertIn(expected, out.getvalue())
                self.assertIn(outputs[0], out.getvalue())

    # Ensure an empty diagnostic list alone cannot establish a valid complete
    # report.
    def test_clean_report_requires_complete_summary(self) -> None:
        """Reject incomplete otherwise clean JSON for summary-based tools."""
        for analyzer, key in zip(
            ANALYZERS[:3],
            ("messages", "messages", "generalDiagnostics"),
            strict=True,
        ):
            with self.subTest(tool=analyzer.name), self.assertRaises(KeyError):
                _ = report_counts(analyzer, json.dumps({key: []}), None)

    # Inject nonzero summaries against clean lists to prevent inconsistent
    # false passes.
    def test_summaries_must_match_diagnostic_counts(self) -> None:
        """A valid empty list cannot hide the summary's nonzero count."""
        outputs = valid_reports([])
        for analyzer, old, new, output in zip(
            ANALYZERS[:3],
            ('"error": 0', '"message_count": 0', '"warningCount": 0'),
            ('"error": 1', '"message_count": 1', '"warningCount": 1'),
            outputs[:3],
            strict=True,
        ):
            with (
                self.subTest(tool=analyzer.name),
                self.assertRaises(ValueError),
            ):
                _ = report_counts(analyzer, output.replace(old, new), None)

    # Challenge invalid and insufficient scope tallies with representative
    # report fixtures.
    def test_summaries_reject_bad_counts_and_incomplete_scope(self) -> None:
        """Negative, non-integer and too-small file tallies fail closed."""
        outputs = valid_reports([])
        for analyzer, field, output in (
            (ANALYZERS[0], "modulesLinted", outputs[0]),
            (ANALYZERS[2], "filesAnalyzed", outputs[2]),
        ):
            # Replace the actual reported file count without relying on a
            # specific current source tree size.
            for wrong in ("-1", "true", '"5"', "0", "1.5"):
                changed = re.sub(
                    f'"{field}": [0-9]+', f'"{field}": {wrong}', output
                )
                with (
                    self.subTest(tool=analyzer.name, count=wrong),
                    self.assertRaises(ValueError),
                ):
                    _ = report_counts(analyzer, changed, None, 2)

    # Remove a required tool or alter the effective Qt list to exercise profile
    # drift detection.
    def test_prospector_requires_tools_and_native_allowlist(self) -> None:
        """Detect an omitted tool or drift in the effective Qt allow-list."""
        output = valid_reports([])[1]
        for old, new in (
            ('"pyflakes", ', ""),
            ("PyQt6.QtTest", "PyQt6.QtUnknown"),
            (",".join(NATIVE_QT_MODULES), "*"),
        ):
            with self.subTest(old=old), self.assertRaises(ValueError):
                _ = report_counts(ANALYZERS[1], output.replace(old, new), None)

    # Exercise non-object diagnostics through the per-tool execution failure
    # boundary.
    def test_direct_tool_run_rejects_malformed_record(self) -> None:
        """A non-object Ruff diagnostic is not interpreted as clean."""
        result = ProcessResult(("ruff",), 0, "[null]", "")
        with (
            patch("scratchpad_quality.run_python_module", return_value=result),
            redirect_stdout(io.StringIO()) as out,
            redirect_stderr(io.StringIO()) as err,
        ):
            self.assertFalse(
                run_analyzer(ANALYZERS[3], analysis_files(), None)
            )
            self.assertIn("[null]", out.getvalue())
            self.assertIn("Expected diagnostic objects", err.getvalue())

    # Distinguish complexity review blocks from the nested method copies.
    def test_radon_counts_complexity_and_rejects_invalid_reports(self) -> None:
        """Check the full report and its grade C boundary."""
        analyzer = ANALYZERS[5]
        method = {"rank": "C", "complexity": 11}
        output = json.dumps({
            "module.py": [
                {"rank": "B", "complexity": 10, "methods": [method]},
                method,
                {"rank": "F", "complexity": 50},
            ]
        })
        self.assertEqual(report_counts(analyzer, output, None), (2, 0))
        for invalid in (
            '{"module.py": {"error": "parse failed"}}',
            '{"module.py": [{"rank": "A", "complexity": 11}]}',
            '{"module.py": [{"rank": "Z", "complexity": 3}]}',
        ):
            with (
                self.subTest(output=invalid),
                self.assertRaises((TypeError, ValueError)),
            ):
                _ = report_counts(analyzer, invalid, None)

    # Challenge the extracted Radon counter directly, including false
    # counts and malformed individual records.
    def test_radon_counter_evidence_and_negative_controls(self) -> None:
        """Check review-boundary counts and malformed record data."""
        valid: list[dict[str, object]] = [
            {"rank": "B", "complexity": 10},
            {"rank": "C", "complexity": 11},
            {"rank": "F", "complexity": 40},
        ]
        self.assertEqual(radon_count(valid), 2)
        self.assertEqual(radon_count([]), 0)
        invalid: tuple[dict[str, object], ...] = (
            {"rank": "AB", "complexity": 3},
            {"rank": "C", "complexity": 10},
            {"rank": "B", "complexity": 11},
            {"rank": "A", "complexity": True},
            {"rank": "A", "complexity": -1},
        )
        for bad in invalid:
            with (
                self.subTest(record=bad),
                self.assertRaises(ValueError),
            ):
                _ = radon_count([bad])
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(radon_count)
            if isinstance(item, Ensure)
        }
        for name in ("rank review count", "complexity complement count"):
            with (
                self.subTest(contract=name),
                self.assertRaises(deal.PostContractError),
            ):
                validate_result(checks[name], (valid,), 1)

    # Verify Prospector evidence against the independently constructed JSON
    # fixture, and falsify each of the observed result fields.
    def test_prospector_evidence_preserves_observed_fields(self) -> None:
        """Require actual summary count, sequence and Qt profile evidence."""
        payload = cast(dict[str, object], json.loads(valid_reports([])[1]))
        evidence = prospector_evidence(payload)
        self.assertEqual(evidence.message_count, 0)
        self.assertEqual(
            evidence.extension_allowlist, ",".join(NATIVE_QT_MODULES)
        )
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(prospector_evidence)
            if isinstance(item, Ensure)
        }
        for name, bad in (
            ("observed message count", evidence._replace(message_count=1)),
            ("observed tool sequence", evidence._replace(tools=())),
            ("observed Pylint options", ProspectorEvidence(0, (), "other")),
        ):
            with (
                self.subTest(contract=name),
                self.assertRaises(deal.PostContractError),
            ):
                validate_result(checks[name], (payload,), bad)

    # Fail closed when Bandit omits scanned files, errors, or severity counts.
    def test_bandit_requires_complete_results_and_metrics(self) -> None:
        """Validate count, coverage and absence of analysis errors."""
        analyzer = ANALYZERS[7]
        totals = {
            "SEVERITY.HIGH": 0, "SEVERITY.MEDIUM": 0,
            "SEVERITY.LOW": 1, "SEVERITY.UNDEFINED": 0,
        }
        report: dict[str, object] = {
            "results": [{"test_id": "B404"}],
            "errors": [],
            "metrics": {
                "module.py": {},
                "_totals": totals,
            },
        }
        self.assertEqual(
            report_counts(analyzer, json.dumps(report), None, 1), (1, 0)
        )
        invalid_reports: tuple[dict[str, object], ...] = (
            {**report, "errors": [{"reason": "parse failed"}]},
            {**report, "results": []},
            {**report, "metrics": {"_totals": totals}},
        )
        for changed in invalid_reports:
            with (
                self.subTest(report=changed),
                self.assertRaises(ValueError),
            ):
                _ = report_counts(analyzer, json.dumps(changed), None, 1)

    # Check that text diagnostics have no new owner-approved exemptions.
    def test_vulture_and_pyflakes_findings_remain_unapproved(self) -> None:
        """Both text reports count every finding, including Qt names."""
        output = "scratchpad_editor.py:1: unused method 'eventFilter'"
        for analyzer in (ANALYZERS[6], ANALYZERS[8]):
            with self.subTest(tool=analyzer.name):
                self.assertEqual(report_counts(analyzer, output, 1), (1, 0))
                self.assertEqual(report_counts(analyzer, "", 1), (0, 0))


class QualityExecutionTests(unittest.TestCase):
    """Verify bounded execution and continuation after child failures."""

    # Simulate launch and decoding failures to verify subsequent subprocess
    # calls still occur.
    def test_execution_failure_still_runs_other_analyzers(self) -> None:
        """A launch or decoding failure never skips subsequent tools."""
        reports = [
            ProcessResult((entry.name,), 0, output, "")
            for entry, output in zip(ANALYZERS, valid_reports([]), strict=True)
        ]
        for failure in (
            OSError("Cannot launch analyzer"),
            UnicodeError("Cannot decode output"),
        ):
            with (
                self.subTest(error=failure),
                patch(
                    "scratchpad_quality.run_python_module",
                    side_effect=[failure, *reports[1:]],
                ) as runner,
                redirect_stdout(io.StringIO()) as out,
                redirect_stderr(io.StringIO()) as err,
            ):
                self.assertEqual(main().exit_code, 1)
                self.assertEqual(runner.call_count, len(ANALYZERS))
                self.assertIn("execution failure", out.getvalue())
                self.assertIn(str(failure), err.getvalue())

    # A timeout is failed execution, never a clean report or an early exit.
    def test_analyzer_timeout_preserves_evidence_and_continues(self) -> None:
        """All nine tools get a deadline and the timeout fails the gate."""
        reports = [
            ProcessResult((entry.name,), 0, output, "")
            for entry, output in zip(ANALYZERS, valid_reports([]), strict=True)
        ]
        failure = ProcessTimeout(
            ["python", "-I", "-m", ANALYZERS[0].name],
            ANALYZER_TIMEOUT_SECONDS,
            output=b"partial stdout",
            stderr=b"partial stderr",
        )
        with (
            patch(
                "scratchpad_quality.run_python_module",
                side_effect=[failure, *reports[1:]],
            ) as runner,
            redirect_stdout(io.StringIO()) as out,
            redirect_stderr(io.StringIO()) as err,
        ):
            result = main()
            self.assertEqual(result.exit_code, 1)
            self.assertEqual(
                result.outcomes,
                tuple((entry.name, i != 0)
                      for i, entry in enumerate(ANALYZERS)),
            )
            self.assertEqual(runner.call_count, len(ANALYZERS))
            for call in runner.call_args_list:
                self.assertEqual(
                    call.kwargs["timeout"], ANALYZER_TIMEOUT_SECONDS
                )
            self.assertIn("execution timeout", out.getvalue())
            self.assertIn("Partial stdout: b'partial stdout'", out.getvalue())
            self.assertIn("Partial stderr: b'partial stderr'", err.getvalue())
            self.assertEqual(out.getvalue().count("Raw:"), len(ANALYZERS) - 1)
