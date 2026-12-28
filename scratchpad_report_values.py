# Shared developer-only JSON value validation and safe type narrowing.

"""Validate the exact JSON shapes consumed by the static-analysis gate."""

from collections.abc import Callable
from operator import is_
from typing import TypedDict, TypeVar, cast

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
        not isinstance(value, int) or not is_(type(value), int) or value < 0
    ):
        raise ValueError("Expected a nonnegative diagnostic or file count")
    if not isinstance(value, kind):
        raise TypeError("Unexpected report value type")
    if is_(kind, dict) and any(
        not isinstance(key, str) for key in cast(dict[object, object], value)
    ):
        raise TypeError("Expected JSON object with string keys")
    if is_(kind, list) and any(
        not isinstance(item, dict)
        or any(
            not isinstance(key, str)
            for key in cast(dict[object, object], item)
        )
        for item in cast(list[object], value)
    ):
        raise TypeError("Expected diagnostic objects with string keys")
    if is_(kind, str) and not cast(str, value).strip():
        raise ValueError("Expected nonblank configuration text")
    return cast(_ReportValue, value)
