# Developer-only five-analyzer execution and verified diagnostic reports.

"""Run the pinned static analyzers and report raw and actionable findings.

Only the two repository-owner-approved diagnostics for Qt's required
Editor.eventFilter override are accepted. Nothing changes the analyzer
naming policy, and the raw reports and native exit statuses remain visible.
Qt extension introspection is limited to the bindings in use.
This is a development tool; the scratchpad itself never imports it.
"""

import ast
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parent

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
PROSPECTOR_TOOLS = frozenset({
    "dodgy", "mccabe", "profile-validator", "pycodestyle", "pyflakes",
    "pylint",
})
PYLINT_MESSAGE_TYPES = (
    "fatal", "error", "warning", "refactor", "convention", "info",
)
PYRIGHT_MESSAGE_TYPES = ("errorCount", "warningCount", "informationCount")


@dataclass(frozen=True, slots=True)
class Analyzer:
    """A command and its pinned tool's output and exit-code conventions."""

    name: str
    args: tuple[str, ...]
    json_key: str | None
    finding_status: int = 1


ANALYZERS = (
    Analyzer(
        "pylint",
        ("--output-format=json2",
         "--extension-pkg-allow-list=" + ",".join(NATIVE_QT_MODULES)),
        "messages", 16,
    ),
    Analyzer(
        "prospector",
        (
            "--profile", "prospector-native-qt.yaml", "--no-blending",
            "--die-on-tool-error", "--output-format=json", "--show-profile",
        ),
        "messages",
    ),
    Analyzer(
        "basedpyright",
        ("--pythonpath", sys.executable, "--pythonversion", "3.13",
         "--outputjson"),
        "generalDiagnostics",
    ),
    Analyzer("ruff", ("check", "--output-format=json"), None),
    Analyzer(
        "flake8", ("--format=%(path)s:%(row)d:%(col)d: %(code)s %(text)s",),
        None,
    ),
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
        == ("Method name \"eventFilter\" doesn't conform to snake_case "
            "naming style")
        and item.get("line") == line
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


# Narrow JSON values at the parsing boundary before accessing required fields.
def report_object(value: object) -> dict[str, object]:
    """Narrow a JSON object before reading its required fields."""
    if not isinstance(value, dict):
        raise TypeError("Expected a report object")
    return cast(dict[str, object], value)


# Reject invalid count types and ranges rather than coercing malformed report
# values.
def report_count(value: object) -> int:
    """Reject negative counts, booleans and other non-integer values."""
    if (
        not isinstance(value, int) or isinstance(value, bool) or value < 0
    ):
        raise ValueError("Expected a nonnegative diagnostic or file count")
    return value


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
        int(any(
            approved_pylint(report_object(item), line) for item in records
        ))
        if analyzer.name == "pylint" else 0
    )
    return len(records), accepted


# Derive the deterministic source and test analysis scope from the repository.
def analysis_files() -> list[str]:
    """List the complete, deterministic source and test scope."""
    return sorted(
        str(p.relative_to(ROOT))
        for pattern in ("*.py", "tests/*.py")
        for p in ROOT.glob(pattern)
    )


# Capture one tool's raw output and isolate failures from subsequent tools.
def run_analyzer(
    analyzer: Analyzer, files: list[str], line: int | None
) -> bool:
    """Run one analyzer and report its untouched output and gate result."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", analyzer.name, *analyzer.args, *files],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
    except (OSError, UnicodeError) as exc:
        # An execution/decoding failure must not stop subsequent analyzers.
        print(f"\n--- {analyzer.name} (execution failure) ---")
        print(str(exc), file=sys.stderr)
        return False

    print(f"\n--- {analyzer.name} (raw exit {result.returncode}) ---")
    print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="")
    try:
        raw, accepted = report_counts(
            analyzer, result.stdout, line, len(files)
        )
    except (TypeError, ValueError, KeyError, AttributeError) as exc:
        print(f"Unrecognized analyzer output: {exc}", file=sys.stderr)
        return False
    status_ok = result.returncode == (
        analyzer.finding_status if raw else 0
    )
    print(f"Raw: {raw}; approved: {accepted}; actionable: {raw-accepted}")
    return status_ok and raw == accepted


# Run the entire analyzer list before producing the aggregate pass or failure
# status.
def main() -> int:
    """Run all tools; fail closed for unexpected diagnostics or tool errors."""
    files = analysis_files()
    line = callback_line(
        (ROOT / "scratchpad_editor.py").read_text(encoding="utf-8")
    )
    # Materialize every outcome before using all(); a generator would
    # short-circuit and silently skip tools after the first failure.
    outcomes = [run_analyzer(analyzer, files, line) for analyzer in ANALYZERS]
    return 0 if all(outcomes) else 1


if __name__ == "__main__":
    raise SystemExit(main())
