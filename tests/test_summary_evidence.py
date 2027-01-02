# Verify complete diagnostic category evidence and gate rejection of forgeries.
"""Exercise independent Pylint and BasedPyright count reconciliation."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from typing import cast
from unittest.mock import patch

import deal
from deal.introspection import Ensure

from scratchpad_process import ProcessResult
from scratchpad_quality import ANALYZERS, report_counts, run_analyzer
from scratchpad_report_values import ReportObject, ReportRecords, report_value
from scratchpad_summary import DiagnosticSummary, diagnostic_summary
from tests.test_contracts import introspection_api, validate_result
from tests.test_quality import pylint_callback

# Include zero-count categories and repeated diagnostic classes in each case.
PYLINT_REPORT: dict[str, object] = {
    "messages": [
        {"type": "convention"}, {"type": "warning"}, {"type": "convention"},
    ],
    "statistics": {
        "messageTypeCount": {
            "fatal": 0, "error": 0, "warning": 1, "refactor": 0,
            "convention": 2, "info": 0,
        },
        "modulesLinted": 4,
    },
}
PYRIGHT_REPORT: dict[str, object] = {
    "generalDiagnostics": [
        {"severity": "information"}, {"severity": "error"},
        {"severity": "information"},
    ],
    "summary": {
        "errorCount": 1, "warningCount": 0, "informationCount": 2,
        "filesAnalyzed": 3,
    },
}


# Create an independent mutable JSON fixture without sharing nested objects.
def copy_report(report: dict[str, object]) -> dict[str, object]:
    """Preserve the independent raw report while mutating one test case."""
    return report_value(cast(object, json.loads(json.dumps(report))),
                        ReportObject)


class DiagnosticSummaryTests(unittest.TestCase):
    """Reject inconsistent category totals even when raw counts match."""

    # Exercise both complete vectors including categories with zero findings.
    def test_observed_vectors_and_scope(self) -> None:
        """Actual diagnostic order and summary counts must both survive."""
        self.assertEqual(
            diagnostic_summary("pylint", PYLINT_REPORT),
            DiagnosticSummary(
                ("fatal", "error", "warning", "refactor",
                 "convention", "info"),
                ("convention", "warning", "convention"),
                (0, 0, 1, 0, 2, 0), (0, 0, 1, 0, 2, 0), 4,
            ),
        )
        self.assertEqual(
            diagnostic_summary("basedpyright", PYRIGHT_REPORT),
            DiagnosticSummary(
                ("error", "warning", "information"),
                ("information", "error", "information"),
                (1, 0, 2), (1, 0, 2), 3,
            ),
        )
        self.assertEqual(report_counts(
            ANALYZERS[0], json.dumps(PYLINT_REPORT), None
        ), (3, 0))
        self.assertEqual(report_counts(
            ANALYZERS[2], json.dumps(PYRIGHT_REPORT), None
        ), (3, 0))

    # Reassign findings between categories, retaining the total count.
    def test_equal_total_inconsistent_vectors(self) -> None:
        """A category substitution cannot certify a valid raw report."""
        pylint = copy_report(PYLINT_REPORT)
        counts = report_value(
            report_value(pylint["statistics"], ReportObject)[
                "messageTypeCount"
            ], ReportObject,
        )
        counts.update({"warning": 2, "convention": 1})
        pyright = copy_report(PYRIGHT_REPORT)
        report_value(pyright["summary"], ReportObject).update({
            "errorCount": 0, "warningCount": 1,
        })
        for analyzer, payload in (
            (ANALYZERS[0], pylint), (ANALYZERS[2], pyright),
        ):
            with (
                self.subTest(name=analyzer.name),
                self.assertRaisesRegex(ValueError, "categories disagree"),
            ):
                _ = report_counts(analyzer, json.dumps(payload), None)

    # Unknown diagnostic classes may not be lost outside the known vector.
    def test_malformed_and_unknown_record_categories(self) -> None:
        """Missing, unknown, whitespace and non-text categories fail."""
        for name, report, key, field in (
            ("pylint", PYLINT_REPORT, "messages", "type"),
            ("basedpyright", PYRIGHT_REPORT, "generalDiagnostics", "severity"),
        ):
            for bad in ("unknown", "", 1, None):
                payload = copy_report(report)
                item = report_value(payload[key], ReportRecords)[0]
                if bad is None:
                    _ = item.pop(field)
                else:
                    item[field] = bad
                with (
                    self.subTest(name=name, category=bad),
                    self.assertRaises((KeyError, TypeError, ValueError)),
                ):
                    _ = diagnostic_summary(name, payload)

    # Numeric summary validation must reject invalid native count types.
    def test_malformed_count_fields_rejected(self) -> None:
        """A malformed category tally cannot become an accepted count."""
        for bad in (-1, 1.0, False, "1", None):
            payload = copy_report(PYRIGHT_REPORT)
            counts = report_value(payload["summary"], ReportObject)
            if bad is None:
                _ = counts.pop("warningCount")
            else:
                counts["warningCount"] = bad
            with (
                self.subTest(count=bad),
                self.assertRaises((KeyError, ValueError)),
            ):
                _ = diagnostic_summary("basedpyright", payload)

    # Existing scope count semantics continue to work for direct callers.
    def test_minimum_scope_is_preserved(self) -> None:
        """Pylint may report imported modules; insufficient scope fails."""
        for index, report, scope in (
            (0, PYLINT_REPORT, 4), (2, PYRIGHT_REPORT, 3),
        ):
            self.assertEqual(
                report_counts(ANALYZERS[index], json.dumps(report),
                              None, scope),
                (3, 0),
            )
            with self.assertRaisesRegex(ValueError, "fewer modules/files"):
                _ = report_counts(
                    ANALYZERS[index], json.dumps(report), None, scope + 1
                )

    # The accepted Qt naming diagnostic cannot mask inconsistent statistics.
    def test_gate_rejects_forged_approved_pylint_report(self) -> None:
        """Same raw count and exit 16 are not sufficient to pass."""
        payload = copy_report(PYLINT_REPORT)
        payload["messages"] = [pylint_callback(827)]
        counts = report_value(
            report_value(payload["statistics"], ReportObject)[
                "messageTypeCount"
            ], ReportObject,
        )
        counts.update({"warning": 0, "convention": 1})
        analyzer = ANALYZERS[0]
        for forged in (False, True):
            if forged:
                counts.update({"error": 1, "convention": 0})
            output = json.dumps(payload)
            receipt = ProcessResult((), 16, output, "")
            with (
                self.subTest(forged=forged),
                patch("scratchpad_quality.run_python_module",
                      return_value=receipt),
                redirect_stdout(io.StringIO()) as out,
                redirect_stderr(io.StringIO()) as err,
            ):
                self.assertEqual(run_analyzer(
                    analyzer, ["scratchpad_editor.py"], 827
                ), not forged)
                self.assertIn(output, out.getvalue())
                if forged:
                    self.assertIn("categories disagree", err.getvalue())

    # Challenge distinct receipt postconditions independent of normal results.
    def test_summary_negative_witnesses(self) -> None:
        """A false receipt must fail its corresponding evidence predicate."""
        result = diagnostic_summary("basedpyright", PYRIGHT_REPORT)
        checks = {
            c.message: c for c in introspection_api.get_contracts(
                diagnostic_summary
            ) if isinstance(c, Ensure)
        }
        cases = (
            ("summary category order",
             result._replace(categories=("warning", "error", "information"))),
            ("summary record categories observed",
             result._replace(record_categories=("error", "information",
                                                "information"))),
            ("summary categories recognized",
             result._replace(record_categories=("unknown",))),
            ("summary vector complete", result._replace(observed=(1, 2))),
            ("summary independent observations",
             result._replace(observed=(0, 1, 2))),
            ("summary count fields observed",
             result._replace(reported=(0, 1, 2))),
            ("summary counts nonnegative ints",
             result._replace(reported=(-1, 1, 3))),
            ("summary category vectors agree",
             result._replace(observed=(0, 1, 2))),
            ("summary covers every diagnostic",
             result._replace(reported=(1, 0, 1))),
            ("summary scope actually reported", result._replace(files=9)),
            ("summary scope is nonnegative int", result._replace(files=-1)),
        )
        for label, bad in cases:
            with self.subTest(label=label), self.assertRaises(
                deal.PostContractError
            ):
                validate_result(
                    checks[label], ("basedpyright", PYRIGHT_REPORT), bad
                )
