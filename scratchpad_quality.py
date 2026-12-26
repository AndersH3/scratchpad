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


def approved_pylint(item: dict[str, object], line: int | None) -> bool:
    """Accept the exact required naming diagnostic, not other methods."""
    return (
        line is not None
        and item.get("path") == "scratchpad.py"
        and item.get("obj") == "Editor.eventFilter"
        and item.get("messageId") == "C0103"
        and item.get("line") == line
    )


def approved_flake8(item: str, line: int | None) -> bool:
    """Match Flake8's path, AST-derived definition line, and exact message."""
    parts = item.split(":", 3)
    return (
        line is not None
        and len(parts) == 4
        and parts[0] == "scratchpad.py"
        and parts[1] == str(line)
        and parts[3].strip()
        == "N802 function name 'eventFilter' should be lowercase"
    )


def report_counts(
    analyzer: Analyzer, output: str, line: int | None
) -> tuple[int, int]:
    """Return raw and accepted counts from the tools' documented formats."""
    if analyzer.name == "flake8":
        findings = output.splitlines()
        return len(findings), int(
            any(approved_flake8(item, line) for item in findings)
        )

    # The development requirements pin the output schemas. Malformed JSON
    # or missing fields raise instead of being interpreted as a clean check.
    payload = cast(object, json.loads(output))
    if analyzer.json_key is not None:
        if not isinstance(payload, dict):
            raise TypeError("Expected a report object")
        payload = cast(dict[str, object], payload)[analyzer.json_key]
    if not isinstance(payload, list):
        raise TypeError("Expected an analyzer diagnostic list")
    records = cast(list[object], payload)
    accepted = (
        int(any(
            approved_pylint(cast(dict[str, object], item), line)
            for item in records if isinstance(item, dict)
        ))
        if analyzer.name == "pylint" else 0
    )
    return len(records), accepted


def main() -> int:
    """Run all tools; fail closed for unexpected diagnostics or tool errors."""
    files = sorted(
        str(p.relative_to(ROOT))
        for pattern in ("scratchpad*.py", "tests/*.py")
        for p in ROOT.glob(pattern)
    )
    line = callback_line((ROOT / "scratchpad.py").read_text(encoding="utf-8"))
    success = True
    for analyzer in ANALYZERS:
        result = subprocess.run(
            [sys.executable, "-m", analyzer.name, *analyzer.args, *files],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        # Keep the complete unmodified output, including tool failures.
        print(f"\n--- {analyzer.name} (raw exit {result.returncode}) ---")
        print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr, end="")
        try:
            raw, accepted = report_counts(analyzer, result.stdout, line)
        except (TypeError, ValueError, KeyError, AttributeError) as exc:
            print(f"Unrecognized analyzer output: {exc}", file=sys.stderr)
            success = False
            continue
        status_ok = result.returncode == (
            analyzer.finding_status if raw else 0
        )
        print(f"Raw: {raw}; approved: {accepted}; actionable: {raw-accepted}")
        success = success and status_ok and raw == accepted
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
