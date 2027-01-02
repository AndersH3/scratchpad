# Validate exact Bandit coverage and reconcile independently reported metrics.
"""Fail closed on incomplete or internally inconsistent security reports."""

from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple, TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_report_values import ReportObject, ReportRecords, report_value

# Pinned Bandit metrics account for both independent finding classifications.
LEVELS = ("HIGH", "MEDIUM", "LOW", "UNDEFINED")
SEVERITY_KEYS = tuple(f"SEVERITY.{level}" for level in LEVELS)
CONFIDENCE_KEYS = tuple(f"CONFIDENCE.{level}" for level in LEVELS)
METRIC_KEYS = (
    *SEVERITY_KEYS, *CONFIDENCE_KEYS, "loc", "nosec", "skipped_tests",
)


class BanditMetrics(NamedTuple):
    """Normalized file identities and immutable observed metric vectors."""

    paths: tuple[str, ...]
    rows: tuple[tuple[int, ...], ...]
    totals: tuple[int, ...]


class BanditEvidence(NamedTuple):
    """Exact metrics plus independent severity and confidence observations."""

    metrics: BanditMetrics
    severity: tuple[tuple[tuple[str, str], int], ...]
    confidence: tuple[tuple[tuple[str, str], int], ...]
    findings: int


class _MetricsSpec(TypedDict):
    """Deal argument namespace for the raw metrics observation."""

    metrics: dict[str, object]
    files: tuple[str, ...]
    result: BanditMetrics


_METRICS_CHECKS: tuple[Callable[[_MetricsSpec], bool], ...] = (
    # The metrics object has textual keys and JSON values.
    lambda _: isinstance(cast(object, _["metrics"]), dict),
    # Use a stable immutable requested path inventory.
    lambda _: isinstance(cast(object, _["files"]), tuple),
    # The quality gate must request at least one file.
    lambda _: bool(_["files"]),
    # Every requested path is a textual native path.
    lambda _: all(isinstance(cast(object, path), str) for path in _["files"]),
    # Never accept duplicate requested names.
    lambda _: len(_["files"]) == len(set(_["files"])),
    # The exact requested scope cannot contain aliases or traversal.
    lambda _: all(
        str(Path(path)) == path and not Path(path).is_absolute()
        and ".." not in Path(path).parts
        for path in _["files"]
    ),
    # The requested items are Python source paths.
    lambda _: all(Path(path).suffix == ".py" for path in _["files"]),
    # One metric row per observed file.
    lambda _: len(_["result"].rows) == len(_["result"].paths),
    # All normalized identities match the actual source request exactly.
    lambda _: set(_["result"].paths) == set(_["files"]),
    # The normalization must not silently collapse duplicate aliases.
    lambda _: len(_["result"].paths) == len(set(_["result"].paths)),
    # The output preserves the exact metric file order and normalized names.
    lambda _: _["result"].paths == tuple(
        str(Path(path)) for path in _["metrics"] if path != "_totals"
    ),
    # Each individual row retains the original metric values, in key order.
    lambda _: _["result"].rows == tuple(
        tuple(
            report_value(report_value(row, ReportObject)[key], int)
            for key in METRIC_KEYS
        )
        for name, row in _["metrics"].items() if name != "_totals"
    ),
    # The aggregate vector is read from the actual Bandit summary.
    lambda _: _["result"].totals == tuple(
        report_value(report_value(_["metrics"]["_totals"], ReportObject)[key],
                     int)
        for key in METRIC_KEYS
    ),
    # Each independently measured file vector must sum to the aggregate.
    lambda _: tuple(map(sum, zip(*_["result"].rows, strict=True)))
    == _["result"].totals,
    # No skipped or suppressed security checks are allowed.
    lambda _: _["result"].totals[-2:] == (0, 0),
)


# The verification performs pure computation over supplied JSON.
@deal.has()
# Invalid file names or malformed metrics fail rather than becoming clean.
@deal.raises(TypeError, ValueError, KeyError)
# No skips or nosec suppressions may be counted.
@deal.ensure(_METRICS_CHECKS[14], message="Bandit does not skip checks")
# Per-file metrics must add up to the actual aggregate.
@deal.ensure(_METRICS_CHECKS[13], message="Bandit metrics sum to totals")
# Preserve reported aggregate values.
@deal.ensure(_METRICS_CHECKS[12], message="Bandit totals read from report")
# Preserve each file's reported metric vector.
@deal.ensure(_METRICS_CHECKS[11], message="Bandit rows read from report")
# Preserve the actual report path order.
@deal.ensure(_METRICS_CHECKS[10], message="Bandit path identities observed")
# Do not collapse duplicate reported paths.
@deal.ensure(_METRICS_CHECKS[9], message="Bandit reported paths unique")
# Require exact identities rather than a lower bound on count.
@deal.ensure(_METRICS_CHECKS[8], message="Bandit covers requested paths")
# Each reported file has one metrics vector.
@deal.ensure(_METRICS_CHECKS[7], message="Bandit one row per file")
# The expected files are Python sources.
@deal.pre(_METRICS_CHECKS[6], message="Bandit requests Python files")
# Preserve native relative path identity.
@deal.pre(_METRICS_CHECKS[5], message="Bandit requests canonical paths")
# Requested paths are not duplicated.
@deal.pre(_METRICS_CHECKS[4], message="Bandit requests unique paths")
# Requested names are text.
@deal.pre(_METRICS_CHECKS[3], message="Bandit requested paths are text")
# Empty requests cannot establish coverage.
@deal.pre(_METRICS_CHECKS[2], message="Bandit requests nonempty scope")
# The requested path vector is immutable.
@deal.pre(_METRICS_CHECKS[1], message="Bandit scope is immutable")
# The metric report is a JSON object.
@deal.pre(_METRICS_CHECKS[0], message="Bandit metrics are an object")
# Reconcile the reported scope with the exact invocation argument vector.
def bandit_metrics(
    metrics: dict[str, object], files: tuple[str, ...]
) -> BanditMetrics:
    """Read every file metric and reject missing, extra or suppressed scope."""
    entries = dict(metrics)
    aggregate = report_value(entries.pop("_totals"), ReportObject)
    paths = tuple(str(Path(name)) for name in entries)
    rows = tuple(
        tuple(
            report_value(report_value(row, ReportObject)[key], int)
            for key in METRIC_KEYS
        )
        for row in entries.values()
    )
    totals = tuple(report_value(aggregate[key], int) for key in METRIC_KEYS)
    if len(paths) != len(files) or set(paths) != set(files):
        raise ValueError("Bandit metrics do not cover exact requested paths")
    if tuple(map(sum, zip(*rows, strict=True))) != totals:
        raise ValueError("Bandit file metrics and aggregate disagree")
    if totals[-2:] != (0, 0):
        raise ValueError("Bandit reports skipped or suppressed checks")
    return BanditMetrics(paths, rows, totals)


class _EvidenceSpec(TypedDict):
    """Raw report, requested files and verified diagnostic evidence."""

    payload: dict[str, object]
    files: tuple[str, ...]
    result: BanditEvidence


_EVIDENCE_CHECKS: tuple[Callable[[_EvidenceSpec], bool], ...] = (
    # The report is a JSON mapping.
    lambda _: isinstance(cast(object, _["payload"]), dict),
    # Requested source identities are immutable throughout verification.
    lambda _: isinstance(cast(object, _["files"]), tuple),
    # The tool explicitly reports errors as an empty list on success.
    lambda _: _["payload"]["errors"] == [],
    # Observe the independent diagnostic array without inferring its length.
    lambda _: _["result"].findings
    == len(report_value(_["payload"]["results"], ReportRecords)),
    # Exact file scope is retained in the metrics receipt.
    lambda _: set(_["result"].metrics.paths) == set(_["files"]),
    # Each severity class observation is a positive occurrence count.
    lambda _: all(count > 0 for _, count in _["result"].severity),
    # Every confidence class observation has positive occurrences.
    lambda _: all(count > 0 for _, count in _["result"].confidence),
    # Severity covers every finding exactly once.
    lambda _: sum(count for _, count in _["result"].severity)
    == _["result"].findings,
    # Confidence covers every finding exactly once.
    lambda _: sum(count for _, count in _["result"].confidence)
    == _["result"].findings,
    # Each severity observation comes from an actual finding record.
    lambda _: Counter(dict(_["result"].severity)) == Counter(
        (str(Path(report_value(item["filename"], str))),
         f'SEVERITY.{report_value(item["issue_severity"], str)}')
        for item in report_value(_["payload"]["results"], ReportRecords)
    ),
    # Each confidence observation comes from an actual finding record.
    lambda _: Counter(dict(_["result"].confidence)) == Counter(
        (str(Path(report_value(item["filename"], str))),
         f'CONFIDENCE.{report_value(item["issue_confidence"], str)}')
        for item in report_value(_["payload"]["results"], ReportRecords)
    ),
    # The per-file severity vector is independently reconciled.
    lambda _: Counter(dict(_["result"].severity)) == Counter({
        (path, key): count
        for path, row in zip(_["result"].metrics.paths,
                             _["result"].metrics.rows, strict=True)
        for key, count in zip(SEVERITY_KEYS, row[:4], strict=True)
    }),
    # The per-file confidence vector is independently reconciled.
    lambda _: Counter(dict(_["result"].confidence)) == Counter({
        (path, key): count
        for path, row in zip(_["result"].metrics.paths,
                             _["result"].metrics.rows, strict=True)
        for key, count in zip(CONFIDENCE_KEYS, row[4:8], strict=True)
    }),
    # The receipt retains all aggregate metric values from the input.
    lambda _: _["result"].metrics.totals == tuple(
        report_value(
            report_value(
                report_value(_["payload"]["metrics"], ReportObject)["_totals"],
                ReportObject,
            )[key], int
        )
        for key in METRIC_KEYS
    ),
)


# Pure verification of the supplied metrics and diagnostics.
@deal.has()
# Fail closed on missing fields and contradictory reports.
@deal.raises(TypeError, ValueError, KeyError)
# Keep the actually reported aggregate values.
@deal.ensure(_EVIDENCE_CHECKS[13], message="Bandit evidence retains totals")
# Reconcile each confidence vector with the file metrics.
@deal.ensure(_EVIDENCE_CHECKS[12], message="Bandit confidence metrics agree")
# Reconcile each severity vector with the file metrics.
@deal.ensure(_EVIDENCE_CHECKS[11], message="Bandit severity metrics agree")
# Retain observed confidence occurrences from original diagnostics.
@deal.ensure(_EVIDENCE_CHECKS[10], message="Bandit confidence from findings")
# Retain observed severity occurrences from original diagnostics.
@deal.ensure(_EVIDENCE_CHECKS[9], message="Bandit severity from findings")
# Every finding has one confidence classification.
@deal.ensure(_EVIDENCE_CHECKS[8], message="Bandit confidence counts findings")
# Every finding has one severity classification.
@deal.ensure(_EVIDENCE_CHECKS[7], message="Bandit severity counts findings")
# Confidence occurrences are real positive observations.
@deal.ensure(_EVIDENCE_CHECKS[6], message="Bandit positive confidence counts")
# Severity occurrences are real positive observations.
@deal.ensure(_EVIDENCE_CHECKS[5], message="Bandit positive severity counts")
# Retain exact requested source identities.
@deal.ensure(_EVIDENCE_CHECKS[4], message="Bandit evidence covers scope")
# Diagnostic count is obtained from the observed result array.
@deal.ensure(_EVIDENCE_CHECKS[3], message="Bandit findings read from report")
# A successfully verified report has no tool errors.
@deal.ensure(_EVIDENCE_CHECKS[2], message="Bandit evidence has no errors")
# Preserve immutable requested source arguments.
@deal.pre(_EVIDENCE_CHECKS[1], message="Bandit evidence immutable scope")
# Accept a JSON mapping at this verification boundary.
@deal.pre(_EVIDENCE_CHECKS[0], message="Bandit evidence is an object")
# Cross-check finding classification and coverage without changing raw output.
def bandit_evidence(
    payload: dict[str, object], files: tuple[str, ...]
) -> BanditEvidence:
    """Require exact metric coverage and genuine per-file finding counts."""
    if report_value(payload["errors"], ReportRecords):
        raise ValueError("Bandit reported analysis errors")
    metrics = bandit_metrics(
        report_value(payload["metrics"], ReportObject), files
    )
    records = report_value(payload["results"], ReportRecords)
    severity = Counter(
        (str(Path(report_value(item["filename"], str))),
         f'SEVERITY.{report_value(item["issue_severity"], str)}')
        for item in records
    )
    confidence = Counter(
        (str(Path(report_value(item["filename"], str))),
         f'CONFIDENCE.{report_value(item["issue_confidence"], str)}')
        for item in records
    )
    observed = severity + confidence
    expected = Counter({
        (path, key): count
        for path, row in zip(metrics.paths, metrics.rows, strict=True)
        for key, count in zip(METRIC_KEYS[:8], row[:8], strict=True)
    })
    if observed != expected:
        raise ValueError("Bandit per-file metrics and findings disagree")
    return BanditEvidence(
        metrics, tuple(sorted(severity.items())),
        tuple(sorted(confidence.items())), len(records),
    )
