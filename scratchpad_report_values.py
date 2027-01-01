# Shared developer-only JSON value validation and safe type narrowing.

"""Validate the exact JSON shapes consumed by the static-analysis gate."""

from collections.abc import Callable
from operator import is_
from typing import NamedTuple, TypedDict, TypeVar, cast

import scratchpad_contracts as deal

# Runtime classes remain unparameterized; the annotations retain the
# precise mapping and diagnostic-list types for callers and analyzers.
ReportObject: type[dict[str, object]] = dict
ReportRecords: type[list[dict[str, object]]] = list
_ReportValue = TypeVar(
    "_ReportValue", dict[str, object], list[dict[str, object]], int, str
)


class _ReportValueSpec(TypedDict):
    """The JSON source value, required shape and returned original value."""

    value: object
    kind: type[object]
    result: object


_REPORT_VALUE_CHECKS: tuple[Callable[[_ReportValueSpec], bool], ...] = (
    # Only the JSON shapes actually needed by pinned report readers.
    lambda _: _["kind"] in (dict, list, int, str),
    # Preserve the source object without converting or copying it.
    lambda _: _["result"] is _["value"],
    # Object results must be mappings.
    lambda _: _["kind"] is not dict or isinstance(_["result"], dict),
    # JSON object keys must be strings.
    lambda _: _["kind"] is not dict or all(
        isinstance(key, str) for key in cast(dict[object, object], _["result"])
    ),
    # Diagnostic results must be lists, not arbitrary iterables.
    lambda _: _["kind"] is not list or isinstance(_["result"], list),
    # Each diagnostic in the list must be an object.
    lambda _: _["kind"] is not list or all(
        isinstance(item, dict) for item in cast(list[object], _["result"])
    ),
    # Each diagnostic object must have JSON string keys.
    lambda _: _["kind"] is not list or all(
        isinstance(key, str)
        for record in cast(list[dict[object, object]], _["result"])
        for key in record
    ),
    # Native JSON counts are exact integers, not Boolean or float values.
    lambda _: _["kind"] is not int or is_(type(_["result"]), int),
    # A diagnostic or file count cannot be negative.
    lambda _: _["kind"] is not int or cast(int, _["result"]) >= 0,
    # Required configuration text must be a string.
    lambda _: _["kind"] is not str or isinstance(_["result"], str),
    # Empty or whitespace-only configuration is not valid evidence.
    lambda _: _["kind"] is not str or bool(cast(str, _["result"]).strip()),
    # TypeError is limited to object/list/text shape violations.
    lambda _: (
        _["kind"] is not int
        and (
            not isinstance(_["value"], _["kind"])
            or _["kind"] is dict
            and any(
                not isinstance(key, str)
                for key in cast(dict[object, object], _["value"])
            )
            or _["kind"] is list
            and any(
                not isinstance(record, dict)
                or any(
                    not isinstance(key, str)
                    for key in cast(dict[object, object], record)
                )
                for record in cast(list[object], _["value"])
            )
        )
    ),
    # ValueError means an invalid numeric count or a blank text field.
    lambda _: (
        _["kind"] is int
        and (
            not is_(type(_["value"]), int)
            or cast(int, _["value"]) < 0
        )
        or _["kind"] is str
        and isinstance(_["value"], str)
        and not _["value"].strip()
    ),
)


class ReportRecordIssue(NamedTuple):
    """First malformed record and, for a mapping, its first bad key."""

    record_index: int
    key_index: int | None


class _RecordIssueSpec(TypedDict):
    """Original record sequence and first-failure evidence."""

    records: list[object]
    result: ReportRecordIssue | None


_RECORD_ISSUE_CHECKS: tuple[Callable[[_RecordIssueSpec], bool], ...] = (
    # The diagnostic array is reusable and has a stable order.
    lambda _: isinstance(cast(object, _["records"]), list),
    # Distinguish a valid collection from a precise failure witness.
    lambda _: _["result"] is None or isinstance(
        cast(object, _["result"]), ReportRecordIssue
    ),
    # No witness means every diagnostic is a mapping.
    lambda _: _["result"] is not None or all(
        isinstance(record, dict) for record in _["records"]
    ),
    # No witness also means every key of every mapping is textual.
    lambda _: _["result"] is not None or all(
        isinstance(key, str)
        for record in _["records"]
        for key in cast(dict[object, object], record)
    ),
    # The record coordinate must be an actual integer, never bool.
    lambda _: _["result"] is None or is_(
        type(_["result"].record_index), int
    ),
    # The record coordinate must identify an existing input record.
    lambda _: _["result"] is None or (
        0 <= _["result"].record_index < len(_["records"])
    ),
    # No earlier record can be a non-mapping.
    lambda _: _["result"] is None or all(
        isinstance(record, dict)
        for record in _["records"][:_["result"].record_index]
    ),
    # No earlier mapping can contain a non-textual key.
    lambda _: _["result"] is None or all(
        isinstance(key, str)
        for record in _["records"][:_["result"].record_index]
        for key in cast(dict[object, object], record)
    ),
    # A record-only witness identifies a non-mapping.
    lambda _: (
        _["result"] is None or _["result"].key_index is not None
        or not isinstance(_["records"][_["result"].record_index], dict)
    ),
    # A key coordinate may only refer to a mapping.
    lambda _: (
        _["result"] is None or _["result"].key_index is None
        or isinstance(_["records"][_["result"].record_index], dict)
    ),
    # A key coordinate is an actual integer.
    lambda _: (
        _["result"] is None or _["result"].key_index is None
        or is_(type(_["result"].key_index), int)
    ),
    # The key position lies within the identified mapping's key order.
    lambda _: (
        _["result"] is None or (key := _["result"].key_index) is None
        or 0 <= key < len(cast(
            dict[object, object], _["records"][_["result"].record_index]
        ))
    ),
    # The identified key must actually be non-textual.
    lambda _: (
        _["result"] is None or (key := _["result"].key_index) is None
        or not isinstance(tuple(cast(
            dict[object, object], _["records"][_["result"].record_index]
        ))[key], str)
    ),
    # No earlier key of that same record can be non-textual.
    lambda _: (
        _["result"] is None or (key := _["result"].key_index) is None
        or all(isinstance(item, str) for item in tuple(cast(
            dict[object, object], _["records"][_["result"].record_index]
        ))[:key])
    ),
)


# Inspect the supplied collection without mutation or external effects.
@deal.has()
# Report the earliest non-textual key, not any later key.
@deal.ensure(_RECORD_ISSUE_CHECKS[13], message="earlier keys are textual")
# The key coordinate must witness a real schema violation.
@deal.ensure(_RECORD_ISSUE_CHECKS[12], message="reported key is nontextual")
# A key coordinate cannot refer outside the chosen record.
@deal.ensure(_RECORD_ISSUE_CHECKS[11], message="reported key index in bounds")
# Require an exact integer key ordinal when one is supplied.
@deal.ensure(_RECORD_ISSUE_CHECKS[10], message="reported key index integer")
# A key error belongs to a mapping, not a scalar.
@deal.ensure(_RECORD_ISSUE_CHECKS[9], message="key issue belongs to mapping")
# A record-only error must identify a non-mapping.
@deal.ensure(_RECORD_ISSUE_CHECKS[8], message="record issue is nonmapping")
# A failure must follow only records with textual keys.
@deal.ensure(_RECORD_ISSUE_CHECKS[7], message="earlier record keys textual")
# A failure must follow only genuine mappings.
@deal.ensure(_RECORD_ISSUE_CHECKS[6], message="earlier records are mappings")
# The record index must point inside the original sequence.
@deal.ensure(
    _RECORD_ISSUE_CHECKS[5], message="reported record index in bounds"
)
# A record coordinate is never a Boolean.
@deal.ensure(_RECORD_ISSUE_CHECKS[4], message="reported record index integer")
# Success requires textual keys throughout the sequence.
@deal.ensure(_RECORD_ISSUE_CHECKS[3], message="valid report keys textual")
# Success requires mapping entries throughout the sequence.
@deal.ensure(_RECORD_ISSUE_CHECKS[2], message="valid report records mappings")
# Preserve the exact failure witness type, or return None on success.
@deal.ensure(_RECORD_ISSUE_CHECKS[1], message="record issue or no failure")
# Check an ordered list, never a one-shot iterator.
@deal.pre(_RECORD_ISSUE_CHECKS[0], message="report records are a list")
# Share one ordered schema scan for single objects and diagnostic arrays.
def first_record_issue(records: list[object]) -> ReportRecordIssue | None:
    """Identify the earliest invalid record or key without exposing values."""
    for record_index, record in enumerate(records):
        if not isinstance(record, dict):
            return ReportRecordIssue(record_index, None)
        for key_index, key in enumerate(cast(dict[object, object], record)):
            if not isinstance(key, str):
                return ReportRecordIssue(record_index, key_index)
    return None


# Validation is read-only and has no external effects.
@deal.has()
# Unsupported input values fail with one of two explicit schema errors.
@deal.raises(TypeError, ValueError)
# A bad count or blank configuration is a value failure, not a shape error.
@deal.reason(
    ValueError, _REPORT_VALUE_CHECKS[12], message="invalid report field value"
)
# Non-count JSON shape violations are classified as type failures.
@deal.reason(
    TypeError, _REPORT_VALUE_CHECKS[11], message="invalid report field shape"
)
# A textual configuration field cannot be blank.
@deal.ensure(_REPORT_VALUE_CHECKS[10], message="required text is nonblank")
# Text fields preserve a real string.
@deal.ensure(_REPORT_VALUE_CHECKS[9], message="configuration text is string")
# Counts cannot be negative.
@deal.ensure(_REPORT_VALUE_CHECKS[8], message="report count is nonnegative")
# Counts are exact JSON integers.
@deal.ensure(_REPORT_VALUE_CHECKS[7], message="report count is exact integer")
# Every nested diagnostic key is a JSON string.
@deal.ensure(_REPORT_VALUE_CHECKS[6], message="diagnostic keys are strings")
# The diagnostic list cannot contain scalars or other nonobjects.
@deal.ensure(_REPORT_VALUE_CHECKS[5], message="diagnostics are objects")
# Diagnostic arrays retain their list representation.
@deal.ensure(_REPORT_VALUE_CHECKS[4], message="diagnostic array is list")
# JSON object keys are strings.
@deal.ensure(_REPORT_VALUE_CHECKS[3], message="object keys are strings")
# JSON objects retain their mapping representation.
@deal.ensure(_REPORT_VALUE_CHECKS[2], message="report object is mapping")
# Narrow the original value without fabricating a substitute.
@deal.ensure(
    _REPORT_VALUE_CHECKS[1], message="report value identity preserved"
)
# Only supported schemas are valid call arguments.
@deal.pre(_REPORT_VALUE_CHECKS[0], message="supported report value shape")
# Validate one typed JSON boundary for all pinned analyzer readers.
def report_value(value: object, kind: type[_ReportValue]) -> _ReportValue:
    """Return a validated report value without coercion or copying."""
    if kind not in (dict, list, int, str):
        raise TypeError("Unsupported report value shape")
    if is_(kind, int) and (
        not is_(type(value), int) or cast(int, value) < 0
    ):
        raise ValueError("Expected a nonnegative diagnostic or file count")
    if not isinstance(value, kind):
        raise TypeError("Unexpected report value type")
    if kind in (dict, list):
        # Single mappings are a one-record sequence; diagnostic arrays
        # retain their actual order and original entry identities.
        containers: dict[type[object], list[object]] = {
            dict: [cast(object, value)],
            list: cast(list[object], value),
        }
        records = containers[kind]
        issue = first_record_issue(records)
        if issue is not None:
            message = {
                dict: "Expected JSON object with string keys",
                list: "Expected diagnostic objects with string keys",
            }[kind]
            location = f"record={issue.record_index}, key={issue.key_index}"
            raise TypeError(f"{message} ({location})")
    if is_(kind, str) and not cast(str, value).strip():
        raise ValueError("Expected nonblank configuration text")
    return cast(_ReportValue, value)
