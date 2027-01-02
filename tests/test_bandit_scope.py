# Exact security-analyzer coverage and independent evidence regressions.
"""Challenge valid, missing, substituted and contradictory Bandit reports."""

import io
import json
import unittest
from collections.abc import Callable
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import TypedDict, cast
from unittest.mock import patch

import deal as runtime_deal
from deal.introspection import Ensure

import scratchpad_contracts as deal
from scratchpad_bandit import bandit_evidence, bandit_metrics
from scratchpad_process import ProcessResult
from scratchpad_quality import ANALYZERS, run_analyzer
from scratchpad_report_values import ReportObject, ReportRecords, report_value
from tests.test_contracts import introspection_api, validate_result

FILES = ("scratchpad.py", str(Path("tests") / "test_quality.py"))


class _BanditFixtureSpec(TypedDict):
    """Requested clean/dirty fixture and the independent emitted report."""

    dirty: bool
    result: dict[str, object]


_BANDIT_FIXTURE: tuple[Callable[[_BanditFixtureSpec], bool], ...] = (
    # Select the clean or dirty fixture with an actual Boolean.
    lambda _: isinstance(cast(object, _["dirty"]), bool),
    # A complete fixture has the exact three top-level sections.
    lambda _: set(_["result"]) == {"errors", "results", "metrics"},
    # Neither fixture models analyzer execution errors.
    lambda _: _["result"]["errors"] == [],
    # The dirty case has two findings; the clean case has none.
    lambda _: len(cast(list[object], _["result"]["results"]))
    == (2 if _["dirty"] else 0),
    # Findings carry the exact source identities and classifications.
    lambda _: _["result"]["results"] == ([
        {"filename": str(Path(FILES[0])), "test_id": "B404",
         "issue_severity": "LOW", "issue_confidence": "HIGH"},
        {"filename": str(Path(FILES[1])), "test_id": "B603",
         "issue_severity": "HIGH", "issue_confidence": "MEDIUM"},
    ] if _["dirty"] else []),
    # Include precisely both source paths and the aggregate row.
    lambda _: set(cast(dict[str, object], _["result"]["metrics"]))
    == {str(Path(path)) for path in FILES} | {"_totals"},
    # Independent per-file rows must not alias each other.
    lambda _: cast(dict[str, object], _["result"]["metrics"])[str(
        Path(FILES[0])
    )] is not cast(dict[str, object], _["result"]["metrics"])[str(
        Path(FILES[1])
    )],
    # Both files have an independently specified five-line fixture.
    lambda _: all(cast(dict[str, dict[str, int]], _["result"]["metrics"])[
        str(Path(path))
    ]["loc"] == 5 for path in FILES),
    # The first file contains the low-severity finding only when dirty.
    lambda _: cast(dict[str, dict[str, int]], _["result"]["metrics"])[
        str(Path(FILES[0]))
    ]["SEVERITY.LOW"] == int(_["dirty"]),
    # The second file contains the high-severity finding only when dirty.
    lambda _: cast(dict[str, dict[str, int]], _["result"]["metrics"])[
        str(Path(FILES[1]))
    ]["SEVERITY.HIGH"] == int(_["dirty"]),
    # The first finding carries high confidence.
    lambda _: cast(dict[str, dict[str, int]], _["result"]["metrics"])[
        str(Path(FILES[0]))
    ]["CONFIDENCE.HIGH"] == int(_["dirty"]),
    # The second finding carries medium confidence.
    lambda _: cast(dict[str, dict[str, int]], _["result"]["metrics"])[
        str(Path(FILES[1]))
    ]["CONFIDENCE.MEDIUM"] == int(_["dirty"]),
    # No fixture row claims that a check was suppressed.
    lambda _: all(row["nosec"] == 0 for row in cast(
        dict[str, dict[str, int]], _["result"]["metrics"]
    ).values()),
    # No fixture row claims that a test was skipped.
    lambda _: all(row["skipped_tests"] == 0 for row in cast(
        dict[str, dict[str, int]], _["result"]["metrics"]
    ).values()),
    # Reconcile every aggregate metric with both independent source rows.
    lambda _: all(value == sum(cast(
        dict[str, dict[str, int]], _["result"]["metrics"]
    )[str(Path(path))][key] for path in FILES)
        for key, value in cast(dict[str, dict[str, int]],
                               _["result"]["metrics"])["_totals"].items()),
)


# Construct deterministic independent fixture data.
@deal.has()
# Every aggregate counter must agree with the individual source rows.
@deal.ensure(_BANDIT_FIXTURE[14], message="fixture aggregate metrics")
# Do not manufacture skipped tests.
@deal.ensure(_BANDIT_FIXTURE[13], message="fixture no skipped tests")
# Do not manufacture suppressed checks.
@deal.ensure(_BANDIT_FIXTURE[12], message="fixture no suppressed checks")
# The second file's confidence count is independently specified.
@deal.ensure(_BANDIT_FIXTURE[11], message="fixture second confidence")
# The first file's confidence count is independently specified.
@deal.ensure(_BANDIT_FIXTURE[10], message="fixture first confidence")
# The second file's severity count is independently specified.
@deal.ensure(_BANDIT_FIXTURE[9], message="fixture second severity")
# The first file's severity count is independently specified.
@deal.ensure(_BANDIT_FIXTURE[8], message="fixture first severity")
# Both source lengths are fixed by the fixture.
@deal.ensure(_BANDIT_FIXTURE[7], message="fixture per-file line counts")
# Source metrics must be independently mutable.
@deal.ensure(_BANDIT_FIXTURE[6], message="fixture independent metrics")
# Report exact source coverage.
@deal.ensure(_BANDIT_FIXTURE[5], message="fixture exact file scope")
# Preserve the two independent diagnostic identities.
@deal.ensure(_BANDIT_FIXTURE[4], message="fixture diagnostic identities")
# The input selects the diagnostic count.
@deal.ensure(_BANDIT_FIXTURE[3], message="fixture finding count")
# Return a complete execution with no errors.
@deal.ensure(_BANDIT_FIXTURE[2], message="fixture no execution errors")
# Retain the complete report sections.
@deal.ensure(_BANDIT_FIXTURE[1], message="fixture report sections")
# The clean/dirty selector is Boolean.
@deal.pre(_BANDIT_FIXTURE[0], message="fixture Boolean selector")
# Build a separate fixture from the pinned report schema, not the predicates.
def sample_report(dirty: bool = True) -> dict[str, object]:
    """Two distinct Python files, optional findings and truthful metrics."""
    clean = {
        "SEVERITY.HIGH": 0, "SEVERITY.MEDIUM": 0,
        "SEVERITY.LOW": 0, "SEVERITY.UNDEFINED": 0,
        "CONFIDENCE.HIGH": 0, "CONFIDENCE.MEDIUM": 0,
        "CONFIDENCE.LOW": 0, "CONFIDENCE.UNDEFINED": 0,
        "loc": 5, "nosec": 0, "skipped_tests": 0,
    }
    names = tuple(str(Path(".") / path) for path in FILES)
    first, second = dict(clean), dict(clean)
    records: list[dict[str, object]] = []
    if dirty:
        first["SEVERITY.LOW"] = 1
        first["CONFIDENCE.HIGH"] = 1
        second["SEVERITY.HIGH"] = 1
        second["CONFIDENCE.MEDIUM"] = 1
        records = [
            {"filename": names[0], "test_id": "B404",
             "issue_severity": "LOW", "issue_confidence": "HIGH"},
            {"filename": names[1], "test_id": "B603",
             "issue_severity": "HIGH", "issue_confidence": "MEDIUM"},
        ]
    return {
        "errors": [],
        "results": records,
        "metrics": {
            names[0]: first,
            names[1]: second,
            "_totals": {
                key: value + second[key] for key, value in first.items()
            },
        },
    }


class BanditScopeTests(unittest.TestCase):
    """Reject reports that contain enough rows but not the requested files."""

    # Positive evidence includes clean and nonempty report variants.
    def test_clean_and_nonempty_scope_evidence(self) -> None:
        """Both full reports retain every requested path and classification."""
        for dirty in (False, True):
            with self.subTest(dirty=dirty):
                report = sample_report(dirty)
                evidence = bandit_evidence(report, FILES)
                self.assertEqual(evidence.metrics.paths, FILES)
                self.assertEqual(evidence.findings, 2 if dirty else 0)
                self.assertEqual(evidence.metrics.totals[-3:], (10, 0, 0))
                self.assertEqual(
                    sum(count for _, count in evidence.severity),
                    evidence.findings,
                )
                self.assertEqual(
                    sum(count for _, count in evidence.confidence),
                    evidence.findings,
                )

    # Equal and larger row counts cannot replace or omit actual file identity.
    def test_substituted_extra_missing_and_alias_paths(self) -> None:
        """Reject an extra file, a substitution, an omission or an alias."""
        for variant in ("substitute", "extra", "missing", "alias"):
            report = sample_report(False)
            metrics = report_value(report["metrics"], ReportObject)
            if variant == "extra":
                metrics["other.py"] = metrics[FILES[1]]
            else:
                removed = metrics.pop(FILES[1])
                if variant == "substitute":
                    metrics["other.py"] = removed
                elif variant == "alias":
                    # The relative spelling denotes the same existing file.
                    metrics["./" + FILES[0]] = removed
            with (
                self.subTest(variant=variant),
                self.assertRaisesRegex(ValueError, "exact requested paths"),
            ):
                _ = bandit_evidence(report, FILES)

    # Metrics can agree in total while misattributing results to files.
    def test_result_path_and_classifications_must_agree(self) -> None:
        """Detect fabricated file, severity and confidence classifications."""
        for field, value in (
            ("filename", FILES[1]),
            ("filename", "foreign.py"),
            ("issue_severity", "HIGH"),
            ("issue_severity", "OTHER"),
            ("issue_confidence", "LOW"),
            ("issue_confidence", "OTHER"),
        ):
            report = sample_report()
            results = report_value(report["results"], ReportRecords)
            results[0][field] = value
            with (
                self.subTest(field=field, value=value),
                self.assertRaisesRegex(ValueError, "metrics and findings"),
            ):
                _ = bandit_evidence(report, FILES)

    # Strict metric validation catches rogue integers and aggregate drift.
    def test_bad_metric_values_and_totals(self) -> None:
        """Reject malformed numeric values, missing keys and wrong sums."""
        for value in (True, -1, "1", None, 2):
            report = sample_report()
            metrics = report_value(report["metrics"], ReportObject)
            row = report_value(metrics[FILES[0]], ReportObject)
            row["SEVERITY.LOW"] = value
            with (
                self.subTest(value=value),
                self.assertRaises((TypeError, ValueError)),
            ):
                _ = bandit_evidence(report, FILES)
        report = sample_report()
        metrics = report_value(report["metrics"], ReportObject)
        row = report_value(metrics[FILES[0]], ReportObject)
        del row["CONFIDENCE.HIGH"]
        with self.assertRaises(KeyError):
            _ = bandit_evidence(report, FILES)

    # An aggregate that matches a suppressed row still fails the policy.
    def test_skip_and_nosec_counters_fail_closed(self) -> None:
        """Suppressed security checks cannot masquerade as a clean report."""
        for field in ("nosec", "skipped_tests"):
            report = sample_report(False)
            metrics = report_value(report["metrics"], ReportObject)
            row = report_value(metrics[FILES[0]], ReportObject)
            totals = report_value(metrics["_totals"], ReportObject)
            row[field] = totals[field] = 1
            with (
                self.subTest(field=field),
                self.assertRaisesRegex(ValueError, "skipped or suppressed"),
            ):
                _ = bandit_evidence(report, FILES)

    # Test the real gate path rather than merely the standalone parser.
    def test_gate_rejects_equal_count_wrong_file_report(self) -> None:
        """A normal child exit cannot turn substituted metrics into a pass."""
        analyzer = next(entry for entry in ANALYZERS if entry.name == "bandit")
        report = sample_report(False)
        for wrong in (False, True):
            if wrong:
                metrics = report_value(report["metrics"], ReportObject)
                metrics["other.py"] = metrics.pop(FILES[0])
            output = json.dumps(report)
            child = ProcessResult(("bandit",), 0, output, "")
            with (
                self.subTest(wrong=wrong),
                patch("scratchpad_quality.run_python_module",
                      return_value=child),
                redirect_stdout(io.StringIO()) as out,
                redirect_stderr(io.StringIO()) as err,
            ):
                self.assertEqual(
                    run_analyzer(analyzer, list(FILES), None), not wrong
                )
                self.assertIn(output, out.getvalue())
                if wrong:
                    self.assertIn("exact requested paths", err.getvalue())
                    self.assertNotIn("Raw: 0", out.getvalue())

    # Independently challenge the new direct metric evidence postconditions.
    def test_metric_contract_negative_witnesses(self) -> None:
        """False raw scope, vectors and totals fail their own predicates."""
        payload = sample_report()
        metrics = report_value(payload["metrics"], ReportObject)
        receipt = bandit_metrics(metrics, FILES)
        first, second = receipt.rows
        bad_row = (first[0] + 1, *first[1:])
        bad_total = (receipt.totals[0] + 1, *receipt.totals[1:])
        cases = (
            ("Bandit one row per file", receipt._replace(rows=(first,))),
            ("Bandit covers requested paths",
             receipt._replace(paths=("foreign.py", FILES[1]))),
            ("Bandit reported paths unique",
             receipt._replace(paths=(FILES[0], FILES[0]))),
            ("Bandit path identities observed",
             receipt._replace(paths=tuple(reversed(receipt.paths)))),
            ("Bandit rows read from report",
             receipt._replace(rows=(bad_row, second))),
            ("Bandit totals read from report",
             receipt._replace(totals=bad_total)),
            ("Bandit metrics sum to totals",
             receipt._replace(totals=bad_total)),
            ("Bandit does not skip checks",
             receipt._replace(totals=(*receipt.totals[:-1], 1))),
        )
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(bandit_metrics)
            if isinstance(item, Ensure)
        }
        self.assertEqual(set(checks), {name for name, _ in cases})
        for name, bad in cases:
            with self.subTest(name=name):
                validate_result(checks[name], (metrics, FILES), receipt)
                with self.assertRaises(runtime_deal.PostContractError):
                    validate_result(checks[name], (metrics, FILES), bad)

    # Diagnosis counts and report errors must be independent evidence.
    def test_finding_contract_negative_witnesses(self) -> None:
        """Wrong classified evidence fails the exact attached predicates."""
        report = sample_report()
        receipt = bandit_evidence(report, FILES)
        bad_severity = (((FILES[0], "SEVERITY.HIGH"), 2),)
        bad_confidence = (((FILES[0], "CONFIDENCE.LOW"), 2),)
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(bandit_evidence)
            if isinstance(item, Ensure)
        }
        cases = (
            ("Bandit findings read from report",
             receipt._replace(findings=3)),
            ("Bandit evidence covers scope", receipt._replace(
                metrics=receipt.metrics._replace(paths=("bad.py", FILES[1]))
            )),
            ("Bandit positive severity counts",
             receipt._replace(severity=(((FILES[0], "SEVERITY.LOW"), 0),))),
            ("Bandit positive confidence counts",
             receipt._replace(confidence=(
                 ((FILES[0], "CONFIDENCE.HIGH"), 0),
             ))),
            ("Bandit severity counts findings",
             receipt._replace(severity=())),
            ("Bandit confidence counts findings",
             receipt._replace(confidence=())),
            ("Bandit severity from findings",
             receipt._replace(severity=bad_severity)),
            ("Bandit confidence from findings",
             receipt._replace(confidence=bad_confidence)),
            ("Bandit severity metrics agree",
             receipt._replace(severity=bad_severity)),
            ("Bandit confidence metrics agree",
             receipt._replace(confidence=bad_confidence)),
            ("Bandit evidence retains totals", receipt._replace(
                metrics=receipt.metrics._replace(
                    totals=(*receipt.metrics.totals[:-1], 1)
                )
            )),
        )
        self.assertEqual(
            set(checks), {name for name, _ in cases} | {
                "Bandit evidence has no errors",
            }
        )
        for name, bad in cases:
            with self.subTest(name=name):
                validate_result(checks[name], (report, FILES), receipt)
                with self.assertRaises(runtime_deal.PostContractError):
                    validate_result(checks[name], (report, FILES), bad)
        check = checks["Bandit evidence has no errors"]
        validate_result(check, (report, FILES), receipt)
        changed = {**report, "errors": [{"reason": "parse error"}]}
        with self.assertRaises(runtime_deal.PostContractError):
            validate_result(check, (changed, FILES), receipt)
