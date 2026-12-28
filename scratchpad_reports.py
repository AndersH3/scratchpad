# Parse and validate pinned static-analyzer reports without executing tools.
"""Fail-closed report parsing and the exact approved Qt diagnostic identity."""

import ast
import json
from collections.abc import Callable
from dataclasses import dataclass
from json import JSONDecodeError
from operator import is_
from typing import TypedDict, cast

import scratchpad_contracts as deal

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


@dataclass(frozen=True, slots=True)
class Analyzer:
    """A command and its pinned tool's output and exit-code conventions."""

    name: str
    args: tuple[str, ...]
    json_key: str | None
    finding_status: int = 1


class _CallbackLineSpec(TypedDict):
    """Deal argument namespace for callback_line."""

    source: str
    result: int | None


_CALLBACK_LINE_CHECKS: tuple[Callable[[_CallbackLineSpec], bool], ...] = (
    # Require source to be str.
    lambda _: isinstance(cast(object, _["source"]), str),
    # Location is absent or an exact integer.
    lambda _: _["result"] is None or is_(type(_["result"]), int),
    # A returned source location is within the input.
    lambda _: (
        _["result"] is None
        or 1 <= _["result"] <= len(_["source"].splitlines())
    ),
    # Empty source contains no callback.
    lambda _: bool(_["source"].strip()) or _["result"] is None,
    # Source without the required name cannot match.
    lambda _: (
        _["result"] is None
        or any(
            isinstance(node, ast.FunctionDef) and node.name == "eventFilter"
            for node in ast.walk(ast.parse(_["source"]))
        )
    ),
    # Source without an Editor class cannot match.
    lambda _: (
        _["result"] is None
        or any(
            isinstance(node, ast.ClassDef) and node.name == "Editor"
            for node in ast.parse(_["source"]).body
        )
    ),
    # Source without an override cannot match.
    lambda _: (
        _["result"] is None
        or any(
            isinstance(node, ast.Name) and node.id == "override"
            for node in ast.walk(ast.parse(_["source"]))
        )
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Propagate syntax or value errors from parsing invalid Python source.
@deal.raises(SyntaxError, ValueError)
# Source without an override cannot match.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[6],
    message="source without an override cannot match",
)
# Source without an Editor class cannot match.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[5],
    message="source without an editor class cannot match",
)
# Source without the required name cannot match.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[4],
    message="source without the required name cannot match",
)
# Empty source contains no callback.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[3],
    message="empty source contains no callback",
)
# A returned source location is within the input.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[2],
    message="a returned source location is within the input",
)
# Location is absent or an exact integer.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[1],
    message="location is absent or an exact integer",
)
# Require source to be str.
@deal.pre(
    _CALLBACK_LINE_CHECKS[0],
    message="require source to be str",
)
# Derive the mandatory callback's location from source rather than a stale line
# number.
def callback_line(source: str) -> int | None:
    """Locate the exception's exact class and method in the source AST."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.ClassDef) and node.name == "Editor":
            for method in node.body:
                if (
                    isinstance(method, ast.FunctionDef)
                    and method.name == "eventFilter"
                    and any(
                        isinstance(dec, ast.Name) and dec.id == "override"
                        for dec in method.decorator_list
                    )
                ):
                    return method.lineno
    return None


class _ApprovedPylintSpec(TypedDict):
    """Deal argument namespace for approved_pylint."""

    item: dict[str, object]
    line: int | None
    result: bool


_APPROVED_PYLINT_CHECKS: tuple[Callable[[_ApprovedPylintSpec], bool], ...] = (
    # Require item to be dict.
    lambda _: isinstance(cast(object, _["item"]), dict),
    # Callback location is absent or a positive source line.
    lambda _: (
        _["line"] is None or (is_(type(_["line"]), int) and _["line"] > 0)
    ),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # An absent source location approves no finding.
    lambda _: _["line"] is not None or not _["result"],
    # Only the Qt editor path can be approved.
    lambda _: (
        _["item"].get("path") == "scratchpad_editor.py" or not _["result"]
    ),
    # Only the required callback can be approved.
    lambda _: _["item"].get("obj") == "Editor.eventFilter" or not _["result"],
    # Other diagnostic identifiers cannot be approved.
    lambda _: _["item"].get("messageId") == "C0103" or not _["result"],
    # Other source locations cannot be approved.
    lambda _: _["item"].get("line") == _["line"] or not _["result"],
    # Only invalid-name symbol can be approved.
    lambda _: not _["result"] or _["item"].get("symbol") == "invalid-name",
    # Only convention diagnostic can be approved.
    lambda _: not _["result"] or _["item"].get("type") == "convention",
    # Only exact callback naming text is approved.
    lambda _: (
        not _["result"]
        or _["item"].get("message")
        == (
            'Method name "eventFilter" doesn\'t conform to snake_case '
            "naming style"
        )
    ),
    # Diagnostic location cannot be a Boolean.
    lambda _: not _["result"] or is_(type(_["item"].get("line")), int),
    # Complete approved diagnostic identity must match.
    lambda _: (
        _["result"]
        or _["line"] is None
        or not (
            all(
                _["item"].get(name) == expected
                for name, expected in (
                    ("path", "scratchpad_editor.py"),
                    ("obj", "Editor.eventFilter"),
                    ("messageId", "C0103"),
                    ("symbol", "invalid-name"),
                    ("type", "convention"),
                    (
                        "message",
                        (
                            'Method name "eventFilter" doesn\'t conform '
                            "to snake_case naming style"
                        ),
                    ),
                    ("line", _["line"]),
                )
            )
            and is_(type(_["item"].get("line")), int)
        )
    ),
)


# Only invalid-name symbol can be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[8],
    message="only invalid-name symbol can be approved",
)
# Only convention diagnostic can be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[9],
    message="only convention diagnostic can be approved",
)
# Only exact callback naming text is approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[10],
    message="only exact callback naming text is approved",
)
# Diagnostic location cannot be a Boolean.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[11],
    message="diagnostic location cannot be a Boolean",
)
# Complete approved diagnostic identity must match.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[12],
    message="complete approved diagnostic identity must match",
)
# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# Other source locations cannot be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[7],
    message="other source locations cannot be approved",
)
# Other diagnostic identifiers cannot be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[6],
    message="other diagnostic identifiers cannot be approved",
)
# Only the required callback can be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[5],
    message="only the required callback can be approved",
)
# Only the Qt editor path can be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[4],
    message="only the qt editor path can be approved",
)
# An absent source location approves no finding.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[3],
    message="an absent source location approves no finding",
)
# Return an actual Boolean.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[2],
    message="return an actual boolean",
)
# Callback location is absent or a positive source line.
@deal.pre(
    _APPROVED_PYLINT_CHECKS[1],
    message="callback location is absent or a positive source line",
)
# Require item to be dict.
@deal.pre(
    _APPROVED_PYLINT_CHECKS[0],
    message="require item to be dict",
)
# Require the complete approved finding identity before accepting its raw
# diagnostic.
def approved_pylint(item: dict[str, object], line: int | None) -> bool:
    """Accept the exact required naming diagnostic, not other methods."""
    return (
        line is not None
        and item.get("path") == "scratchpad_editor.py"
        and item.get("obj") == "Editor.eventFilter"
        and item.get("messageId") == "C0103"
        and item.get("symbol") == "invalid-name"
        and item.get("type") == "convention"
        and item.get("message")
        == (
            'Method name "eventFilter" doesn\'t conform to snake_case '
            "naming style"
        )
        and is_(type(item.get("line")), int)
        and item.get("line") == line
    )


class _ApprovedFlake8Spec(TypedDict):
    """Deal argument namespace for approved_flake8."""

    item: str
    line: int | None
    result: bool


_APPROVED_FLAKE8_CHECKS: tuple[Callable[[_ApprovedFlake8Spec], bool], ...] = (
    # Require item to be str.
    lambda _: isinstance(cast(object, _["item"]), str),
    # Callback location is absent or a positive source line.
    lambda _: (
        _["line"] is None or (is_(type(_["line"]), int) and _["line"] > 0)
    ),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # An absent source location approves no finding.
    lambda _: _["line"] is not None or not _["result"],
    # Only the editor and callback line can be approved.
    lambda _: (
        not _["result"]
        or _["item"].startswith(f"scratchpad_editor.py:{_['line']}:")
    ),
    # Only the exact lowercase-name complaint is accepted.
    lambda _: (
        not _["result"]
        or _["item"]
        .rstrip()
        .endswith("N802 function name 'eventFilter' should be lowercase")
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# Only the exact lowercase-name complaint is accepted.
@deal.ensure(
    _APPROVED_FLAKE8_CHECKS[5],
    message="only the exact lowercase-name complaint is accepted",
)
# Only the editor and callback line can be approved.
@deal.ensure(
    _APPROVED_FLAKE8_CHECKS[4],
    message="only the editor and callback line can be approved",
)
# An absent source location approves no finding.
@deal.ensure(
    _APPROVED_FLAKE8_CHECKS[3],
    message="an absent source location approves no finding",
)
# Return an actual Boolean.
@deal.ensure(
    _APPROVED_FLAKE8_CHECKS[2],
    message="return an actual boolean",
)
# Callback location is absent or a positive source line.
@deal.pre(
    _APPROVED_FLAKE8_CHECKS[1],
    message="callback location is absent or a positive source line",
)
# Require item to be str.
@deal.pre(
    _APPROVED_FLAKE8_CHECKS[0],
    message="require item to be str",
)
# Match only the exact callback naming line rather than all naming warnings.
def approved_flake8(item: str, line: int | None) -> bool:
    """Match Flake8's path, AST-derived definition line, and exact message."""
    parts = item.split(":", 3)
    return (
        line is not None
        and len(parts) == 4
        and parts[0] == "scratchpad_editor.py"
        and parts[1] == str(line)
        and parts[3].strip()
        == "N802 function name 'eventFilter' should be lowercase"
    )


class _ReportObjectSpec(TypedDict):
    """Deal argument namespace for report_object."""

    value: object
    result: dict[str, object]


_REPORT_OBJECT_CHECKS: tuple[Callable[[_ReportObjectSpec], bool], ...] = (
    # A successful parse returns a mapping.
    lambda _: isinstance(cast(object, _["result"]), dict),
    # Narrow the original JSON object without copying.
    lambda _: _["result"] is _["value"],
    # TypeError is reserved for a non-mapping input.
    lambda _: not isinstance(_["value"], dict),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Reject non-object JSON values with the documented type error.
@deal.raises(TypeError)
# TypeError is reserved for non-mapping input, not a valid JSON object.
@deal.reason(
    TypeError,
    _REPORT_OBJECT_CHECKS[2],
    message="type error only for a non-mapping input",
)
# Narrow the original JSON object without copying.
@deal.ensure(
    _REPORT_OBJECT_CHECKS[1],
    message="narrow the original json object without copying",
)
# A successful parse returns a mapping.
@deal.ensure(
    _REPORT_OBJECT_CHECKS[0],
    message="a successful parse returns a mapping",
)
# Narrow JSON values at the parsing boundary before accessing required fields.
def report_object(value: object) -> dict[str, object]:
    """Narrow a JSON object before reading its required fields."""
    if not isinstance(value, dict):
        raise TypeError("Expected a report object")
    return cast(dict[str, object], value)


class _ReportCountSpec(TypedDict):
    """Deal argument namespace for report_count."""

    value: object
    result: int


_REPORT_COUNT_CHECKS: tuple[Callable[[_ReportCountSpec], bool], ...] = (
    # Successful count is an integer.
    lambda _: isinstance(cast(object, _["result"]), int),
    # Successful count is not a Boolean.
    lambda _: not isinstance(cast(object, _["result"]), bool),
    # Successful count is nonnegative.
    lambda _: _["result"] >= 0,
    # Count validation preserves the input value.
    lambda _: _["result"] is _["value"],
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Reject malformed counts with the documented value error.
@deal.raises(ValueError)
# Count validation preserves the input value.
@deal.ensure(
    _REPORT_COUNT_CHECKS[3],
    message="count validation preserves the input value",
)
# Successful count is nonnegative.
@deal.ensure(
    _REPORT_COUNT_CHECKS[2],
    message="successful count is nonnegative",
)
# Successful count is not a Boolean.
@deal.ensure(
    _REPORT_COUNT_CHECKS[1],
    message="successful count is not a boolean",
)
# Successful count is an integer.
@deal.ensure(
    _REPORT_COUNT_CHECKS[0],
    message="successful count is an integer",
)
# Reject invalid count types and ranges rather than coercing malformed report
# values.
def report_count(value: object) -> int:
    """Reject negative counts, booleans and other non-integer values."""
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError("Expected a nonnegative diagnostic or file count")
    return value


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
    lambda _: _["name"] in ("pylint", "prospector", "basedpyright"),
    # A Pylint report returns statistics.
    lambda _: (
        _["name"] != "pylint"
        or isinstance(_["payload"].get("statistics"), dict)
    ),
    # Other summary formats return a summary object.
    lambda _: (
        _["name"] == "pylint" or isinstance(_["payload"].get("summary"), dict)
    ),
    # Pylint counts all configured diagnostic categories.
    lambda _: (
        _["name"] != "pylint"
        or set(PYLINT_MESSAGE_TYPES)
        <= report_object(
            report_object(_["payload"]["statistics"])["messageTypeCount"]
        ).keys()
    ),
    # BasedPyright counts all configured diagnostic categories.
    lambda _: (
        _["name"] != "basedpyright"
        or set(PYRIGHT_MESSAGE_TYPES)
        <= report_object(_["payload"]["summary"]).keys()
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
            report_object(_["payload"]["summary"]).get("tools"), list
        )
    ),
    # Prospector reports the same number of diagnostics.
    lambda _: (
        _["name"] != "prospector"
        or report_object(_["payload"]["summary"])["message_count"] == _["raw"]
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Propagate invalid report schema or decoding errors to the gate.
@deal.raises(TypeError, ValueError, KeyError, AttributeError)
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
    if name == "pylint":
        summary = report_object(payload["statistics"])
        counts = report_object(summary["messageTypeCount"])
        total = sum(report_count(counts[k]) for k in PYLINT_MESSAGE_TYPES)
        files = report_count(summary["modulesLinted"])
    elif name == "basedpyright":
        summary = report_object(payload["summary"])
        total = sum(report_count(summary[k]) for k in PYRIGHT_MESSAGE_TYPES)
        files = report_count(summary["filesAnalyzed"])
    elif name == "prospector":
        summary = report_object(payload["summary"])
        total = report_count(summary["message_count"])
        tools = summary["tools"]
        if not isinstance(tools, list) or not PROSPECTOR_TOOLS.issubset(
            cast(list[object], tools)
        ):
            raise ValueError("Prospector did not report all expected tools")
        profile = report_object(payload["profile"])
        pylint = report_object(profile["pylint"])
        options = report_object(pylint["options"])
        if options["extension-pkg-allow-list"] != ",".join(NATIVE_QT_MODULES):
            raise ValueError("Prospector Qt extension allow-list differs")
        # The pinned Prospector summary reports tools, not file count.
        files = minimum_files
    else:
        raise ValueError("Unsupported JSON report summary")
    if total != raw:
        raise ValueError("Analyzer summary and diagnostic list disagree")
    if files < minimum_files:
        raise ValueError("Analyzer reports fewer modules/files than requested")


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
    # Flake8 counts every output line.
    lambda _: (
        _["analyzer"].name != "flake8"
        or _["result"][0] == len(_["output"].splitlines())
    ),
    # A bare JSON diagnostic list determines its count.
    lambda _: (
        _["analyzer"].name == "flake8"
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
                report_object(cast(object, json.loads(_["output"])))[
                    _["analyzer"].json_key
                ],
            )
        )
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Propagate invalid report schema or decoding errors to the gate.
@deal.raises(TypeError, ValueError, KeyError, AttributeError, JSONDecodeError)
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
# Flake8 counts every output line.
@deal.ensure(
    _REPORT_COUNTS_CHECKS[13],
    message="flake8 counts every output line",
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
    if analyzer.name == "flake8":
        findings = output.splitlines()
        return len(findings), int(
            any(approved_flake8(item, line) for item in findings)
        )

    # The development requirements pin the output schemas. Malformed JSON,
    # partial reports or missing summary fields must not look clean.
    payload = cast(object, json.loads(output))
    if analyzer.json_key is not None:
        report = report_object(payload)
        payload = report[analyzer.json_key]
    else:
        report = {}
    if not isinstance(payload, list):
        raise TypeError("Expected an analyzer diagnostic list")
    records = cast(list[object], payload)
    # Each JSON diagnostic in the four pinned formats is an object.
    if not all(isinstance(item, dict) for item in records):
        raise TypeError("Expected diagnostic objects")
    if analyzer.json_key is not None:
        validate_summary(analyzer.name, report, len(records), minimum_files)
    accepted = (
        int(
            any(approved_pylint(report_object(item), line) for item in records)
        )
        if analyzer.name == "pylint"
        else 0
    )
    return len(records), accepted
