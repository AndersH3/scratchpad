# Reconcile each Pylint and BasedPyright diagnostic category with its summary.
"""Validate independently reported category vectors without changing counts."""

from collections import Counter
from collections.abc import Callable
from operator import is_
from typing import NamedTuple, TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_report_values import ReportObject, ReportRecords, report_value

PYLINT_MESSAGE_TYPES = (
    "fatal", "error", "warning", "refactor", "convention", "info",
)
PYRIGHT_MESSAGE_TYPES = ("errorCount", "warningCount", "informationCount")


class SummarySchema(NamedTuple):
    """Pinned paths and category order for the two diagnostic formats."""

    section: str
    nested: str | None
    scope: str
    records: str
    category_field: str
    categories: tuple[str, ...]
    count_names: tuple[str, ...]


SUMMARY_SCHEMAS = {
    "pylint": SummarySchema(
        "statistics", "messageTypeCount", "modulesLinted", "messages",
        "type", PYLINT_MESSAGE_TYPES, PYLINT_MESSAGE_TYPES,
    ),
    "basedpyright": SummarySchema(
        "summary", None, "filesAnalyzed", "generalDiagnostics",
        "severity", ("error", "warning", "information"), PYRIGHT_MESSAGE_TYPES,
    ),
}


class DiagnosticSummary(NamedTuple):
    """Actual diagnostic category sequence, both count vectors and scope."""

    categories: tuple[str, ...]
    record_categories: tuple[str, ...]
    observed: tuple[int, ...]
    reported: tuple[int, ...]
    files: int


class _SummarySpec(TypedDict):
    """Pinned report name, actual payload and the verified receipt."""

    name: str
    payload: dict[str, object]
    result: DiagnosticSummary


_SUMMARY_CHECKS: tuple[Callable[[_SummarySpec], bool], ...] = (
    # Only the two independently summarized formats use this boundary.
    lambda _: _["name"] in SUMMARY_SCHEMAS,
    # The raw root is a JSON mapping.
    lambda _: isinstance(cast(object, _["payload"]), dict),
    # Return typed evidence rather than an opaque pass flag.
    lambda _: isinstance(cast(object, _["result"]), DiagnosticSummary),
    # Retain the configured category order, including zero-count categories.
    lambda _: _["result"].categories == SUMMARY_SCHEMAS[_["name"]].categories,
    # Preserve the actual diagnostic category sequence.
    lambda _: _["result"].record_categories == tuple(
        report_value(record[SUMMARY_SCHEMAS[_["name"]].category_field], str)
        for record in report_value(
            _["payload"][SUMMARY_SCHEMAS[_["name"]].records], ReportRecords
        )
    ),
    # Reject any unrecognized category, even if the counts otherwise agree.
    lambda _: set(_["result"].record_categories)
    <= set(_["result"].categories),
    # Every supported category receives one independent count.
    lambda _: len(_["result"].observed) == len(_["result"].categories),
    # Independently derive occurrences from the actual diagnostic sequence.
    lambda _: _["result"].observed == tuple(
        _["result"].record_categories.count(category)
        for category in _["result"].categories
    ),
    # Preserve the source count in every actual summary field.
    lambda _: _["result"].reported == tuple(
        report_value(counts[field], int)
        for schema in (SUMMARY_SCHEMAS[_["name"]],)
        for summary in (report_value(
            _["payload"][schema.section], ReportObject
        ),)
        for counts in (
            summary if schema.nested is None
            else report_value(summary[schema.nested], ReportObject),
        )
        for field in schema.count_names
    ),
    # Summary values cannot be fractional, negative or Boolean.
    lambda _: all(is_(type(count), int) and count >= 0
                  for count in _["result"].reported),
    # Each reported category count must equal the independently observed one.
    lambda _: _["result"].reported == _["result"].observed,
    # Every diagnostic contributes once to the reconciled vector.
    lambda _: sum(_["result"].reported) == len(report_value(
        _["payload"][SUMMARY_SCHEMAS[_["name"]].records], ReportRecords
    )),
    # Retain the actual tool-specific file/module count from its summary.
    lambda _: _["result"].files == report_value(
        report_value(
            _["payload"][SUMMARY_SCHEMAS[_["name"]].section], ReportObject
        )[SUMMARY_SCHEMAS[_["name"]].scope], int
    ),
    # The reported scope is an exact nonnegative integer.
    lambda _: is_(type(_["result"].files), int)
    and _["result"].files >= 0,
)


# Reconcile supplied evidence without filesystem or subprocess effects.
@deal.has()
# Malformed or incompatible reports fail closed.
@deal.raises(TypeError, ValueError, KeyError)
# Preserve the precise type and domain of the original scope count.
@deal.ensure(_SUMMARY_CHECKS[13], message="summary scope is nonnegative int")
# The scope comes from the correct source field without coercion.
@deal.ensure(_SUMMARY_CHECKS[12], message="summary scope actually reported")
# Every raw diagnostic must contribute once.
@deal.ensure(_SUMMARY_CHECKS[11], message="summary covers every diagnostic")
# Compare individual category counts, not just their sum.
@deal.ensure(_SUMMARY_CHECKS[10], message="summary category vectors agree")
# Only exact nonnegative integer counts are accepted.
@deal.ensure(_SUMMARY_CHECKS[9], message="summary counts nonnegative ints")
# The reported vector is the actual summary, not reconstructed from records.
@deal.ensure(_SUMMARY_CHECKS[8], message="summary count fields observed")
# Independently count each category using the observed original sequence.
@deal.ensure(_SUMMARY_CHECKS[7], message="summary independent observations")
# A vector has one entry per configured category.
@deal.ensure(_SUMMARY_CHECKS[6], message="summary vector complete")
# No unrecognized category can hide outside the compared vector.
@deal.ensure(_SUMMARY_CHECKS[5], message="summary categories recognized")
# Preserve exact raw diagnostic categories and ordering.
@deal.ensure(_SUMMARY_CHECKS[4], message="summary record categories observed")
# Retain the tool-specific configured ordering for both vectors.
@deal.ensure(_SUMMARY_CHECKS[3], message="summary category order")
# Return the typed evidence used by the existing summary boundary.
@deal.ensure(_SUMMARY_CHECKS[2], message="summary typed evidence")
# The input is the original report mapping.
@deal.pre(_SUMMARY_CHECKS[1], message="summary report is mapping")
# Select only a pinned, supported diagnostic format.
@deal.pre(_SUMMARY_CHECKS[0], message="summary format supported")
# Reconcile independently supplied summary and diagnostic classifications.
def diagnostic_summary(
    name: str, payload: dict[str, object]
) -> DiagnosticSummary:
    """Check exact category vectors and preserve the reported scope tally."""
    schema = SUMMARY_SCHEMAS[name]
    summary = report_value(payload[schema.section], ReportObject)
    counts = (
        summary if schema.nested is None
        else report_value(summary[schema.nested], ReportObject)
    )
    records = report_value(payload[schema.records], ReportRecords)
    record_categories = tuple(
        report_value(record[schema.category_field], str) for record in records
    )
    occurrences = Counter(record_categories)
    if not set(occurrences) <= set(schema.categories):
        raise ValueError("Analyzer reports unknown diagnostic category")
    observed = tuple(occurrences[key] for key in schema.categories)
    reported = tuple(report_value(counts[key], int)
                     for key in schema.count_names)
    if observed != reported:
        raise ValueError("Analyzer summary and diagnostic categories disagree")
    return DiagnosticSummary(
        schema.categories, record_categories, observed, reported,
        report_value(summary[schema.scope], int),
    )
