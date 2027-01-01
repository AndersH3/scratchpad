# Parse and validate pinned static-analyzer reports without executing tools.
"""Fail-closed report parsing and the exact approved Qt diagnostic identity."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from itertools import chain
from json import JSONDecodeError
from operator import is_
from typing import NamedTuple, TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_diagnostics import (
    approved_flake8,
    approved_pylint,
    callback_line,
)
from scratchpad_report_values import (
    ReportObject,
    ReportRecords,
    report_value,
)

# Retain the existing report module API while locating policy separately.
__all__ = [
    "NATIVE_QT_MODULES",
    "PROSPECTOR_TOOLS",
    "Analyzer",
    "ReportObject",
    "ReportRecords",
    "approved_flake8",
    "approved_pylint",
    "callback_line",
    "report_counts",
    "report_value",
    "validate_summary",
]


# Pylint/Astroid cannot inspect compiled SIP modules from source. This
# explicit list permits introspection without disabling no-member checks.
# It is mirrored by the Prospector native-Qt profile.
NATIVE_QT_MODULES = tuple(
    f"{binding}.{module}"
    for binding in ("PyQt5", "PyQt6")
    for module in ("QtCore", "QtGui", "QtWidgets", "Qsci", "sip", "QtTest")
)

# These tools are enabled by the existing pinned Prospector profile. A
# silently missing tool is a failed analysis, even if the list is empty.
PROSPECTOR_TOOLS = frozenset(
    {
        "dodgy",
        "mccabe",
        "profile-validator",
        "pycodestyle",
        "pyflakes",
        "pylint",
    }
)
PYLINT_MESSAGE_TYPES = (
    "fatal",
    "error",
    "warning",
    "refactor",
    "convention",
    "info",
)
PYRIGHT_MESSAGE_TYPES = ("errorCount", "warningCount", "informationCount")
TEXT_ANALYZERS = frozenset(("flake8", "vulture", "pyflakes"))
BANDIT_SEVERITIES = ("HIGH", "MEDIUM", "LOW", "UNDEFINED")
# Radon has no finding exit code. Treat grade C or worse as review findings.
RADON_REVIEW_RANKS = frozenset("CDEF")


@dataclass(frozen=True, slots=True)
class Analyzer:
    """A command and its pinned tool's output and exit-code conventions."""

    name: str
    args: tuple[str, ...]
    json_key: str | None
    finding_status: int = 1


class ProspectorEvidence(NamedTuple):
    """Observed count, enabled tools and native extension profile."""

    message_count: int
    tools: tuple[object, ...]
    extension_allowlist: str


class _ProspectorEvidenceSpec(TypedDict):
    """Original analyzer JSON and its validated summary evidence."""

    payload: dict[str, object]
    result: ProspectorEvidence


_PROSPECTOR_EVIDENCE_CHECKS: tuple[
    Callable[[_ProspectorEvidenceSpec], bool], ...
] = (
    # Return the immutable evidence record, not an inferred gate status.
    lambda _: isinstance(cast(object, _["result"]), ProspectorEvidence),
    # The summary is a JSON object.
    lambda _: isinstance(_["payload"]["summary"], dict),
    # The profile is a JSON object.
    lambda _: isinstance(_["payload"]["profile"], dict),
    # The message count is an exact integer.
    lambda _: is_(type(_["result"].message_count), int),
    # A successful analyzer summary cannot have a negative count.
    lambda _: _["result"].message_count >= 0,
    # The count comes from the original summary without coercion.
    lambda _: _["result"].message_count == report_value(
        _["payload"]["summary"], ReportObject
    )["message_count"],
    # The tool roster is retained as an immutable tuple.
    lambda _: isinstance(cast(object, _["result"].tools), tuple),
    # The input roster is a JSON array.
    lambda _: isinstance(
        report_value(_["payload"]["summary"], ReportObject)["tools"], list
    ),
    # Preserve the original tool roster and its order.
    lambda _: _["result"].tools == tuple(cast(
        list[object],
        report_value(_["payload"]["summary"], ReportObject)["tools"],
    )),
    # Every configured tool must appear in the evidence.
    lambda _: PROSPECTOR_TOOLS.issubset(_["result"].tools),
    # The allow-list is text.
    lambda _: isinstance(cast(object, _["result"].extension_allowlist), str),
    # The allow-list exactly preserves the native Qt introspection policy.
    lambda _: _["result"].extension_allowlist == ",".join(NATIVE_QT_MODULES),
    # The profile evidence matches the reported Pylint options.
    lambda _: _["result"].extension_allowlist == report_value(
        report_value(
            report_value(_["payload"]["profile"], ReportObject)["pylint"],
            ReportObject,
        )["options"],
        ReportObject,
    )["extension-pkg-allow-list"],
)


# Summary extraction reads only the supplied JSON.
@deal.has()
# Incomplete, inconsistent or malformed reports never certify a count.
@deal.raises(TypeError, ValueError, KeyError)
# Retain the actual reported extension configuration.
@deal.ensure(
    _PROSPECTOR_EVIDENCE_CHECKS[12], message="observed Pylint options"
)
# Require the exact configured native extension roster.
@deal.ensure(_PROSPECTOR_EVIDENCE_CHECKS[11], message="exact Qt allow-list")
# The reported allow-list must contain text.
@deal.ensure(_PROSPECTOR_EVIDENCE_CHECKS[10], message="textual allow-list")
# Every expected analyzer component must have run.
@deal.ensure(_PROSPECTOR_EVIDENCE_CHECKS[9], message="complete tool roster")
# Preserve the actual sequence of reported tools.
@deal.ensure(_PROSPECTOR_EVIDENCE_CHECKS[8], message="observed tool sequence")
# Check the array representation of the input tools.
@deal.ensure(_PROSPECTOR_EVIDENCE_CHECKS[7], message="JSON tool array")
# Expose the roster as an immutable observation.
@deal.ensure(_PROSPECTOR_EVIDENCE_CHECKS[6], message="immutable tool roster")
# Retain the actual count observed in the summary.
@deal.ensure(_PROSPECTOR_EVIDENCE_CHECKS[5], message="observed message count")
# Reject negative counts.
@deal.ensure(_PROSPECTOR_EVIDENCE_CHECKS[4], message="nonnegative count")
# Preserve exact integer count type.
@deal.ensure(_PROSPECTOR_EVIDENCE_CHECKS[3], message="integer count")
# The source profile must be a mapping.
@deal.ensure(_PROSPECTOR_EVIDENCE_CHECKS[2], message="JSON profile object")
# The source summary must be a mapping.
@deal.ensure(_PROSPECTOR_EVIDENCE_CHECKS[1], message="JSON summary object")
# Return complete typed observations.
@deal.ensure(
    _PROSPECTOR_EVIDENCE_CHECKS[0], message="typed Prospector evidence"
)
# Isolate Prospector's special completion and Qt profile requirements.
def prospector_evidence(payload: dict[str, object]) -> ProspectorEvidence:
    """Read exact Prospector completion evidence or reject the report."""
    summary = report_value(payload["summary"], ReportObject)
    count = report_value(summary["message_count"], int)
    tools = summary["tools"]
    if not isinstance(tools, list) or not PROSPECTOR_TOOLS.issubset(
        cast(list[object], tools)
    ):
        raise ValueError("Prospector did not report all expected tools")
    profile = report_value(payload["profile"], ReportObject)
    pylint = report_value(profile["pylint"], ReportObject)
    options = report_value(pylint["options"], ReportObject)
    allowlist = report_value(options["extension-pkg-allow-list"], str)
    if allowlist != ",".join(NATIVE_QT_MODULES):
        raise ValueError("Prospector Qt extension allow-list differs")
    return ProspectorEvidence(
        count, tuple(cast(list[object], tools)), allowlist
    )


class _ValidateSummarySpec(TypedDict):
    """Deal argument namespace for validate_summary."""

    name: str
    payload: dict[str, object]
    raw: int
    minimum_files: int
    result: None


_VALIDATE_SUMMARY_CHECKS: tuple[
    Callable[[_ValidateSummarySpec], bool], ...
] = (
    # Require name to be str.
    lambda _: isinstance(cast(object, _["name"]), str),
    # Require payload to be dict.
    lambda _: isinstance(cast(object, _["payload"]), dict),
    # Require a built-in integer raw.
    lambda _: is_(type(_["raw"]), int),
    # Require nonnegative raw.
    lambda _: _["raw"] >= 0,
    # Require a built-in integer minimum_files.
    lambda _: is_(type(_["minimum_files"]), int),
    # Require nonnegative minimum_files.
    lambda _: _["minimum_files"] >= 0,
    # Summary verification has no return payload.
    lambda _: _["result"] is None,
    # A successful report uses a supported summary format.
    lambda _: _["name"] in ("pylint", "prospector", "basedpyright", "bandit"),
    # A Pylint report returns statistics.
    lambda _: (
        _["name"] != "pylint"
        or isinstance(_["payload"].get("statistics"), dict)
    ),
    # Other summary formats return a summary object.
    lambda _: (
        _["name"] not in ("prospector", "basedpyright")
        or isinstance(_["payload"].get("summary"), dict)
    ),
    # Pylint counts all configured diagnostic categories.
    lambda _: (
        _["name"] != "pylint"
        or set(PYLINT_MESSAGE_TYPES)
        <= report_value(
            report_value(
                _["payload"]["statistics"], ReportObject
            )["messageTypeCount"],
            ReportObject,
        ).keys()
    ),
    # BasedPyright counts all configured diagnostic categories.
    lambda _: (
        _["name"] != "basedpyright"
        or set(PYRIGHT_MESSAGE_TYPES)
        <= report_value(_["payload"]["summary"], ReportObject).keys()
    ),
    # Prospector reports the selected tool profile.
    lambda _: (
        _["name"] != "prospector"
        or isinstance(_["payload"].get("profile"), dict)
    ),
    # Prospector summary includes a tool list.
    lambda _: (
        _["name"] != "prospector"
        or isinstance(
            report_value(_["payload"]["summary"], ReportObject).get("tools"),
            list,
        )
    ),
    # Prospector reports the same number of diagnostics.
    lambda _: (
        _["name"] != "prospector"
        or report_value(_["payload"]["summary"], ReportObject)[
            "message_count"
        ] == _["raw"]
    ),
    # Bandit must account for scanned files and report no analysis errors.
    lambda _: _["name"] != "bandit" or _["payload"]["errors"] == [],
    # Bandit includes per-file counts plus its aggregate metrics.
    lambda _: _["name"] != "bandit" or (
        len(report_value(_["payload"]["metrics"], ReportObject))
        >= _["minimum_files"] + 1
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Propagate invalid report schema or decoding errors to the gate.
@deal.raises(TypeError, ValueError, KeyError, AttributeError)
# Bandit must report metrics for the requested file count.
@deal.ensure(
    _VALIDATE_SUMMARY_CHECKS[16], message="Bandit metrics cover source count"
)
# Bandit must not silently skip analysis errors.
@deal.ensure(
    _VALIDATE_SUMMARY_CHECKS[15], message="Bandit reports no analysis errors"
)
# Prospector reports the same number of diagnostics.
@deal.ensure(
    _VALIDATE_SUMMARY_CHECKS[14],
    message="prospector reports the same number of diagnostics",
)
# Prospector summary includes a tool list.
@deal.ensure(
    _VALIDATE_SUMMARY_CHECKS[13],
    message="prospector summary includes a tool list",
)
# Prospector reports the selected tool profile.
@deal.ensure(
    _VALIDATE_SUMMARY_CHECKS[12],
    message="prospector reports the selected tool profile",
)
# BasedPyright counts all configured diagnostic categories.
@deal.ensure(
    _VALIDATE_SUMMARY_CHECKS[11],
    message="basedpyright counts all configured diagnostic categories",
)
# Pylint counts all configured diagnostic categories.
@deal.ensure(
    _VALIDATE_SUMMARY_CHECKS[10],
    message="pylint counts all configured diagnostic categories",
)
# Other summary formats return a summary object.
@deal.ensure(
    _VALIDATE_SUMMARY_CHECKS[9],
    message="other summary formats return a summary object",
)
# A Pylint report returns statistics.
@deal.ensure(
    _VALIDATE_SUMMARY_CHECKS[8],
    message="a pylint report returns statistics",
)
# A successful report uses a supported summary format.
@deal.ensure(
    _VALIDATE_SUMMARY_CHECKS[7],
    message="a successful report uses a supported summary format",
)
# Summary verification has no return payload.
@deal.ensure(
    _VALIDATE_SUMMARY_CHECKS[6],
    message="summary verification has no return payload",
)
# Require nonnegative minimum_files.
@deal.pre(
    _VALIDATE_SUMMARY_CHECKS[5],
    message="require nonnegative minimum_files",
)
# Require a built-in integer minimum_files.
@deal.pre(
    _VALIDATE_SUMMARY_CHECKS[4],
    message="require a built-in integer minimum_files",
)
# Require nonnegative raw.
@deal.pre(
    _VALIDATE_SUMMARY_CHECKS[3],
    message="require nonnegative raw",
)
# Require a built-in integer raw.
@deal.pre(
    _VALIDATE_SUMMARY_CHECKS[2],
    message="require a built-in integer raw",
)
# Require payload to be dict.
@deal.pre(
    _VALIDATE_SUMMARY_CHECKS[1],
    message="require payload to be dict",
)
# Require name to be str.
@deal.pre(
    _VALIDATE_SUMMARY_CHECKS[0],
    message="require name to be str",
)
# Cross-check completion, diagnostic totals and available scope information.
def validate_summary(
    name: str, payload: dict[str, object], raw: int, minimum_files: int
) -> None:
    """Check pinned JSON summaries against diagnostics and intended scope.

    Report summaries provide independent evidence that the analyzer
    finished and did not silently omit work. They do not prove coverage
    of every line: Pylint may count imported modules in addition to files.
    """
    if name in ("pylint", "basedpyright"):
        # Both tools provide a complete vector of diagnostic categories.
        # Pylint nests its vector, whereas BasedPyright uses its summary.
        section, nested, categories, scope_key = {
            "pylint": (
                "statistics", "messageTypeCount", PYLINT_MESSAGE_TYPES,
                "modulesLinted",
            ),
            "basedpyright": (
                "summary", None, PYRIGHT_MESSAGE_TYPES, "filesAnalyzed",
            ),
        }[name]
        summary = report_value(payload[section], ReportObject)
        counts = (
            summary if nested is None
            else report_value(summary[nested], ReportObject)
        )
        total = sum(report_value(counts[k], int) for k in categories)
        files = report_value(summary[scope_key], int)
    elif name == "prospector":
        total = prospector_evidence(payload).message_count
        # The pinned Prospector summary reports tools, not file count.
        files = minimum_files
    elif name == "bandit":
        if report_value(payload["errors"], ReportRecords):
            raise ValueError("Bandit reported analysis errors")
        metrics = report_value(payload["metrics"], ReportObject)
        totals = report_value(metrics["_totals"], ReportObject)
        total = sum(
            report_value(totals[f"SEVERITY.{severity}"], int)
            for severity in BANDIT_SEVERITIES
        )
        files = len(metrics) - 1
    else:
        raise ValueError("Unsupported JSON report summary")
    if total != raw:
        raise ValueError("Analyzer summary and diagnostic list disagree")
    if files < minimum_files:
        raise ValueError("Analyzer reports fewer modules/files than requested")


class _RadonCountSpec(TypedDict):
    """Flat, once-per-block Radon diagnostic records and their review count."""

    blocks: list[dict[str, object]]
    result: int


_RADON_COUNT_CHECKS: tuple[Callable[[_RadonCountSpec], bool], ...] = (
    # The output is an ordinary integer rather than a Boolean.
    lambda _: is_(type(_["result"]), int),
    # Counts cannot be negative.
    lambda _: _["result"] >= 0,
    # At most one review finding can arise per record.
    lambda _: _["result"] <= len(_["blocks"]),
    # Each block includes a reported rank.
    lambda _: all("rank" in block for block in _["blocks"]),
    # Each block includes a reported complexity.
    lambda _: all("complexity" in block for block in _["blocks"]),
    # Every successful rank belongs to the supported A-F vocabulary.
    lambda _: all(block["rank"] in frozenset("ABCDEF") for block in _["blocks"]
                  if isinstance(block["rank"], str)),
    # Every rank is actually a string.
    lambda _: all(isinstance(block["rank"], str) for block in _["blocks"]),
    # Complexity values are exact JSON integers.
    lambda _: all(
        is_(type(block["complexity"]), int) for block in _["blocks"]
    ),
    # Complexity values cannot be negative.
    lambda _: all(
        cast(int, block["complexity"]) >= 0 for block in _["blocks"]
    ),
    # A/B entries are below or at the review boundary.
    lambda _: all(cast(int, block["complexity"]) <= 10
                  for block in _["blocks"] if block["rank"] in ("A", "B")),
    # C-F entries exceed the review boundary.
    lambda _: all(
        cast(int, block["complexity"]) > 10
        for block in _["blocks"] if block["rank"] in RADON_REVIEW_RANKS
    ),
    # Independently count all reported review ranks.
    lambda _: _["result"] == sum(
        block["rank"] in RADON_REVIEW_RANKS for block in _["blocks"]
    ),
    # Independently count the complement of the low-complexity blocks.
    lambda _: _["result"] == len(_["blocks"]) - sum(
        cast(int, block["complexity"]) <= 10 for block in _["blocks"]
    ),
)


# The counting policy is deterministic and read-only.
@deal.has()
# Missing fields or invalid complexity/rank values cannot look clean.
@deal.raises(TypeError, ValueError, KeyError)
# Count the complement of all low-complexity entries.
@deal.ensure(_RADON_COUNT_CHECKS[12], message="complexity complement count")
# Check the count using the independent grade vocabulary.
@deal.ensure(_RADON_COUNT_CHECKS[11], message="rank review count")
# Each C-F rank must be above the review boundary.
@deal.ensure(_RADON_COUNT_CHECKS[10], message="C-F above boundary")
# Each A/B rank must be at or below the review boundary.
@deal.ensure(_RADON_COUNT_CHECKS[9], message="A-B below boundary")
# Negative complexity is malformed.
@deal.ensure(_RADON_COUNT_CHECKS[8], message="nonnegative complexity")
# Complexity must be an exact JSON integer.
@deal.ensure(_RADON_COUNT_CHECKS[7], message="integer complexity")
# Rank must be text.
@deal.ensure(_RADON_COUNT_CHECKS[6], message="textual rank")
# Rank must be in the known A-F vocabulary.
@deal.ensure(_RADON_COUNT_CHECKS[5], message="known rank")
# Every block has a numeric complexity field.
@deal.ensure(_RADON_COUNT_CHECKS[4], message="complexity present")
# Every block has a reported grade.
@deal.ensure(_RADON_COUNT_CHECKS[3], message="rank present")
# No block contributes twice.
@deal.ensure(_RADON_COUNT_CHECKS[2], message="at most one finding per block")
# A finding count is nonnegative.
@deal.ensure(_RADON_COUNT_CHECKS[1], message="nonnegative findings")
# The count is an exact integer.
@deal.ensure(_RADON_COUNT_CHECKS[0], message="exact integer findings")
# Cross-check grade and complexity for each independently enumerated block.
def radon_count(blocks: list[dict[str, object]]) -> int:
    """Count C-F blocks only after validating the grade against complexity."""
    count = 0
    for block in blocks:
        complexity = report_value(block["complexity"], int)
        rank = report_value(block["rank"], str)
        if rank not in frozenset("ABCDEF") or (
            rank in RADON_REVIEW_RANKS
        ) != (complexity > 10):
            raise ValueError("Radon rank and complexity disagree")
        count += int(complexity > 10)
    return count


class _ReportCountsSpec(TypedDict):
    """Deal argument namespace for report_counts."""

    analyzer: Analyzer
    output: str
    line: int | None
    minimum_files: int
    result: tuple[int, int]


_REPORT_COUNTS_CHECKS: tuple[Callable[[_ReportCountsSpec], bool], ...] = (
    # Require analyzer to be Analyzer.
    lambda _: isinstance(cast(object, _["analyzer"]), Analyzer),
    # Require output to be str.
    lambda _: isinstance(cast(object, _["output"]), str),
    # Callback location is absent or a positive source line.
    lambda _: (
        _["line"] is None or (is_(type(_["line"]), int) and _["line"] > 0)
    ),
    # Require a built-in integer minimum_files.
    lambda _: is_(type(_["minimum_files"]), int),
    # Require nonnegative minimum_files.
    lambda _: _["minimum_files"] >= 0,
    # Return precisely a pair of counts.
    lambda _: (
        isinstance(cast(object, _["result"]), tuple)
        and len(cast(tuple[object, ...], _["result"])) == 2
    ),
    # Raw count is an exact integer.
    lambda _: is_(type(_["result"][0]), int),
    # Accepted count is an exact integer.
    lambda _: is_(type(_["result"][1]), int),
    # Raw count cannot be negative.
    lambda _: _["result"][0] >= 0,
    # Accepted count is zero or one.
    lambda _: _["result"][1] in (0, 1),
    # Accepted count cannot exceed raw count.
    lambda _: _["result"][1] <= _["result"][0],
    # Other analyzers have no approved diagnostics.
    lambda _: (
        _["analyzer"].name in ("pylint", "flake8") or _["result"][1] == 0
    ),
    # No source callback location means no accepted diagnostic.
    lambda _: _["line"] is not None or _["result"][1] == 0,
    # Text-format analyzers count every output line.
    lambda _: (
        _["analyzer"].name not in TEXT_ANALYZERS
        or _["result"][0] == len(_["output"].splitlines())
    ),
    # A bare JSON diagnostic list determines its count.
    lambda _: (
        _["analyzer"].name in TEXT_ANALYZERS | {"radon"}
        or _["analyzer"].json_key is not None
        or _["result"][0] == len(cast(list[object], json.loads(_["output"])))
    ),
    # A keyed JSON diagnostic list determines its count.
    lambda _: (
        _["analyzer"].json_key is None
        or _["result"][0]
        == len(
            cast(
                list[object],
                report_value(
                    cast(object, json.loads(_["output"])), ReportObject
                )[
                    _["analyzer"].json_key
                ],
            )
        )
    ),
    # Independently count Radon's reported C-F ranks once per outer block.
    lambda _: _["analyzer"].name != "radon" or _["result"][0] == sum(
        record["rank"] in RADON_REVIEW_RANKS
        for group in report_value(
            cast(object, json.loads(_["output"])), ReportObject
        ).values()
        for record in report_value(group, ReportRecords)
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Propagate invalid report schema or decoding errors to the gate.
@deal.raises(TypeError, ValueError, KeyError, AttributeError, JSONDecodeError)
# Radon's rank report must agree with the complexity-derived count.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[16], message="Radon counts each C-F block once"
)
# A keyed JSON diagnostic list determines its count.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[15],
    message="a keyed json diagnostic list determines its count",
)
# A bare JSON diagnostic list determines its count.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[14],
    message="a bare json diagnostic list determines its count",
)
# Text-format analyzers count every output line.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[13],
    message="text analyzers count every output line",
)
# No source callback location means no accepted diagnostic.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[12],
    message="no source callback location means no accepted diagnostic",
)
# Other analyzers have no approved diagnostics.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[11],
    message="other analyzers have no approved diagnostics",
)
# Accepted count cannot exceed raw count.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[10],
    message="accepted count cannot exceed raw count",
)
# Accepted count is zero or one.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[9],
    message="accepted count is zero or one",
)
# Raw count cannot be negative.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[8],
    message="raw count cannot be negative",
)
# Accepted count is an exact integer.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[7],
    message="accepted count is an exact integer",
)
# Raw count is an exact integer.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[6],
    message="raw count is an exact integer",
)
# Return precisely a pair of counts.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[5],
    message="return precisely a pair of counts",
)
# Require nonnegative minimum_files.
@deal.pre(
    _REPORT_COUNTS_CHECKS[4],
    message="require nonnegative minimum_files",
)
# Require a built-in integer minimum_files.
@deal.pre(
    _REPORT_COUNTS_CHECKS[3],
    message="require a built-in integer minimum_files",
)
# Callback location is absent or a positive source line.
@deal.pre(
    _REPORT_COUNTS_CHECKS[2],
    message="callback location is absent or a positive source line",
)
# Require output to be str.
@deal.pre(
    _REPORT_COUNTS_CHECKS[1],
    message="require output to be str",
)
# Require analyzer to be Analyzer.
@deal.pre(
    _REPORT_COUNTS_CHECKS[0],
    message="require analyzer to be analyzer",
)
# Preserve the raw diagnostic count and accept at most one permitted naming
# exception.
def report_counts(
    analyzer: Analyzer, output: str, line: int | None, minimum_files: int = 1
) -> tuple[int, int]:
    """Return raw and accepted counts from the tools' documented formats."""
    if analyzer.name in TEXT_ANALYZERS:
        findings = output.splitlines()
        return len(findings), int(
            analyzer.name == "flake8"
            and any(approved_flake8(item, line) for item in findings)
        )

    # The development requirements pin the output schemas. Malformed JSON,
    # partial reports or missing summary fields must not look clean.
    payload = cast(object, json.loads(output))
    if analyzer.name == "radon":
        # Radon repeats method records inside classes; the outer lists
        # already contain those methods, so do not count the nested copies.
        blocks = list(chain.from_iterable(
            report_value(group, ReportRecords)
            for group in report_value(payload, ReportObject).values()
        ))
        return radon_count(blocks), 0
    if analyzer.json_key is not None:
        report = report_value(payload, ReportObject)
        payload = report[analyzer.json_key]
    else:
        report = {}
    # Validate the diagnostic array and every record in one typed boundary.
    records = report_value(payload, ReportRecords)
    if analyzer.json_key is not None:
        validate_summary(analyzer.name, report, len(records), minimum_files)
    accepted = (
        int(
            any(approved_pylint(item, line) for item in records)
        )
        if analyzer.name == "pylint"
        else 0
    )
    return len(records), accepted
