# Developer-only nine-analyzer execution and verified diagnostic reports.

"""Run the pinned static analyzers and report raw and actionable findings.

Only the two repository-owner-approved diagnostics for Qt's required
Editor.eventFilter override are accepted. Nothing changes the analyzer
naming policy, and the raw reports and native exit statuses remain visible.
Qt extension introspection is limited to the bindings in use.
This is a development tool; the scratchpad itself never imports it.
"""

import ast
import json
import re
import sys
from collections.abc import Callable
from operator import is_
from pathlib import Path
from typing import NamedTuple, TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_bandit import bandit_evidence
from scratchpad_json import unique_json_object
from scratchpad_process import ProcessTimeout, run_python_module
from scratchpad_radon import radon_evidence, radon_source_blocks
from scratchpad_report_values import ReportObject, report_value
from scratchpad_reports import (
    NATIVE_QT_MODULES,
    Analyzer,
    approved_flake8,
    approved_pylint,
    callback_line,
    report_counts,
    validate_summary,
)

__all__ = [
    "ANALYZERS",
    "NATIVE_QT_MODULES",
    "Analyzer",
    "GateResult",
    "analysis_files",
    "approved_flake8",
    "approved_pylint",
    "callback_line",
    "main",
    "report_counts",
    "run_analyzer",
    "validate_summary",
]

ROOT = Path(__file__).resolve().parent

# Generated environments and caches are not project-authored Python source.
# Keep the list aligned with the repository's generated-artifact policy.
GENERATED_DIRECTORIES = frozenset({
    ".git", ".venv", ".venv-windows", "__pycache__", ".pytest_cache",
    ".ruff_cache", "build-windows", "dist-windows",
})

# Bound direct child execution without imposing a short analyzer deadline.
ANALYZER_TIMEOUT_SECONDS = 600

ANALYZERS = (
    Analyzer(
        "pylint",
        (
            "--output-format=json2",
            "--extension-pkg-allow-list=" + ",".join(NATIVE_QT_MODULES),
        ),
        "messages",
        16,
    ),
    Analyzer(
        "prospector",
        (
            "--profile",
            "prospector-native-qt.yaml",
            "--no-blending",
            "--die-on-tool-error",
            "--output-format=json",
            "--show-profile",
        ),
        "messages",
    ),
    Analyzer(
        "basedpyright",
        (
            "--pythonpath",
            sys.executable,
            "--pythonversion",
            "3.13",
            "--outputjson",
        ),
        "generalDiagnostics",
    ),
    Analyzer("ruff", ("check", "--output-format=json"), None),
    Analyzer(
        "flake8",
        ("--format=%(path)s:%(row)d:%(col)d: %(code)s %(text)s",),
        None,
    ),
    Analyzer("radon", ("cc", "-s", "-j"), None, 0),
    Analyzer("vulture", (), None, 3),
    # Bandit displays a progress bar on stdout above 50 paths. Its quiet
    # option disables informational output, not the JSON results or rules.
    Analyzer("bandit", ("-q", "-f", "json"), "results"),
    Analyzer("pyflakes", (), None),
)


class _AnalysisFilesSpec(TypedDict):
    """Deal argument namespace for analysis_files."""

    result: list[str]


_ANALYSIS_FILES_CHECKS: tuple[Callable[[_AnalysisFilesSpec], bool], ...] = (
    # Return a list of source paths.
    lambda _: isinstance(cast(object, _["result"]), list),
    # Paths are relative and project-local.
    lambda _: all(
        not Path(p).is_absolute() and ".." not in Path(p).parts
        for p in _["result"]
    ),
    # Paths have the analyzed Python file suffix.
    lambda _: all(Path(p).suffix == ".py" for p in _["result"]),
    # Source paths are in deterministic sorted order.
    lambda _: _["result"] == sorted(_["result"]),
    # Every source is listed only once.
    lambda _: len(_["result"]) == len(set(_["result"])),
    # No returned file belongs to generated environments or caches.
    lambda _: all(
        not GENERATED_DIRECTORIES.intersection(Path(p).parts)
        for p in _["result"]
    ),
    # Returned entries identify regular files.
    lambda _: all((ROOT / path).is_file() for path in _["result"]),
    # All root Python files are analyzed.
    lambda _: (
        {p.name for p in ROOT.iterdir() if p.is_file() and p.suffix == ".py"}
        <= set(_["result"])
    ),
    # All direct test Python files are analyzed.
    lambda _: (
        {
            str(p.relative_to(ROOT))
            for p in (ROOT / "tests").iterdir()
            if p.is_file() and p.suffix == ".py"
        }
        <= set(_["result"])
    ),
    # Source names are not command options.
    lambda _: all(not name.startswith("-") for name in _["result"]),
    # A source argument must be a string, not an arbitrary path-like object.
    lambda _: all(isinstance(cast(object, p), str) for p in _["result"]),
    # Reject alternate spellings that can evade path identity checks.
    lambda _: all(str(Path(p)) == p for p in _["result"]),
    # A symlink must not point outside the intended repository scope.
    lambda _: all(
        (ROOT / p).resolve().is_relative_to(ROOT.resolve())
        for p in _["result"]
    ),
    # Distinct diagnostic arguments must refer to distinct resolved paths.
    lambda _: len({(ROOT / p).resolve() for p in _["result"]})
    == len(_["result"]),
    # Line-based diagnostic formats cannot safely encode a newline in a path.
    lambda _: all("\n" not in p and "\r" not in p for p in _["result"]),
)


# Refuse ambiguous line-based diagnostic paths.
@deal.ensure(_ANALYSIS_FILES_CHECKS[14], message="no path line separator")
# Different source arguments must not resolve to the same file path.
@deal.ensure(_ANALYSIS_FILES_CHECKS[13], message="unique resolved sources")
# Every resolved path remains inside the requested repository.
@deal.ensure(_ANALYSIS_FILES_CHECKS[12], message="resolved source in scope")
# Preserve canonical native spelling for diagnostics.
@deal.ensure(_ANALYSIS_FILES_CHECKS[11], message="canonical source spelling")
# Returned entries identify regular files.
@deal.ensure(
    _ANALYSIS_FILES_CHECKS[6],
    message="returned entries identify regular files",
)
# All root Python files are analyzed.
@deal.ensure(
    _ANALYSIS_FILES_CHECKS[7], message="all root Python files are analyzed"
)
# All direct test Python files are analyzed.
@deal.ensure(
    _ANALYSIS_FILES_CHECKS[8],
    message="all direct test Python files are analyzed",
)
# Source names are not command options.
@deal.ensure(
    _ANALYSIS_FILES_CHECKS[9], message="source names are not command options"
)
# Read filesystem names only; do not write files or launch tools.
@deal.has("read", "global")
# Do not inspect generated dependency trees or build output as project code.
@deal.ensure(
    _ANALYSIS_FILES_CHECKS[5], message="no generated source directories"
)
# Every source is listed only once.
@deal.ensure(
    _ANALYSIS_FILES_CHECKS[4],
    message="every source is listed only once",
)
# Source paths are in deterministic sorted order.
@deal.ensure(
    _ANALYSIS_FILES_CHECKS[3],
    message="source paths are in deterministic sorted order",
)
# Paths have the analyzed Python file suffix.
@deal.ensure(
    _ANALYSIS_FILES_CHECKS[2],
    message="paths have the analyzed python file suffix",
)
# Paths are relative and project-local.
@deal.ensure(
    _ANALYSIS_FILES_CHECKS[1],
    message="paths are relative and project-local",
)
# Path arguments are actual strings.
@deal.ensure(
    _ANALYSIS_FILES_CHECKS[10], message="source arguments are strings"
)
# Return a list of source paths.
@deal.ensure(
    _ANALYSIS_FILES_CHECKS[0],
    message="return a list of source paths",
)
# Derive the deterministic source and test analysis scope from the repository.
def analysis_files() -> list[str]:
    """List the complete, deterministic source and test scope."""
    files: list[str] = []
    for directory, subdirs, names in ROOT.walk():
        subdirs[:] = sorted(set(subdirs) - GENERATED_DIRECTORIES)
        files.extend(
            str((directory / name).relative_to(ROOT))
            for name in names if name.endswith(".py")
        )
    files.sort()
    resolved = [(ROOT / path).resolve() for path in files]
    # Do not silently drop aliases or external targets: fail closed instead.
    root = ROOT.resolve()
    if any(not p.is_relative_to(root) for p in resolved):
        raise ValueError("Source path resolves outside the repository")
    if len(set(resolved)) != len(resolved):
        raise ValueError("Several source arguments resolve to the same path")
    if any(
        re.search(r"\A-|[\r\n]", name) is not None for name in files
    ):
        raise ValueError("Unsafe analyzer source argument")
    return files


class _RunAnalyzerSpec(TypedDict):
    """Deal argument namespace for run_analyzer."""

    analyzer: Analyzer
    files: list[str]
    line: int | None
    result: bool


_RUN_ANALYZER_CHECKS: tuple[Callable[[_RunAnalyzerSpec], bool], ...] = (
    # Require analyzer to be Analyzer.
    lambda _: isinstance(cast(object, _["analyzer"]), Analyzer),
    # Require files to be list.
    lambda _: isinstance(cast(object, _["files"]), list),
    # Callback location is absent or a positive source line.
    lambda _: (
        _["line"] is None or (is_(type(_["line"]), int) and _["line"] > 0)
    ),
    # A run requires at least one requested file.
    lambda _: bool(_["files"]),
    # Source arguments must be nonempty file names.
    lambda _: all(isinstance(cast(object, p), str) and p for p in _["files"]),
    # Analyzer module names must be importable identifiers.
    lambda _: _["analyzer"].name.isidentifier(),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # Analyzer uses a pinned configured command.
    lambda _: _["analyzer"] in ANALYZERS,
    # Invocation has no empty command options.
    lambda _: all(
        isinstance(cast(object, arg), str) and arg
        for arg in _["analyzer"].args
    ),
    # Invocation options have no NUL bytes.
    lambda _: all("\x00" not in arg for arg in _["analyzer"].args),
    # Source arguments cannot be command options.
    lambda _: all(not path.startswith("-") for path in _["files"]),
    # Source arguments contain no NUL byte.
    lambda _: all("\x00" not in path for path in _["files"]),
    # Source arguments are unique.
    lambda _: len(set(_["files"])) == len(_["files"]),
    # Source arguments remain project relative.
    lambda _: all(
        not Path(path).is_absolute() and ".." not in Path(path).parts
        for path in _["files"]
    ),
    # Every requested source is a Python file.
    lambda _: all(
        Path(path).suffix == ".py" and (ROOT / path).is_file()
        for path in _["files"]
    ),
)


# Analyzer uses a pinned configured command.
@deal.pre(
    _RUN_ANALYZER_CHECKS[7],
    message="analyzer uses a pinned configured command",
)
# Invocation has no empty command options.
@deal.pre(
    _RUN_ANALYZER_CHECKS[8], message="invocation has no empty command options"
)
# Invocation options have no NUL bytes.
@deal.pre(
    _RUN_ANALYZER_CHECKS[9], message="invocation options have no NUL bytes"
)
# Source arguments cannot be command options.
@deal.pre(
    _RUN_ANALYZER_CHECKS[10],
    message="source arguments cannot be command options",
)
# Source arguments contain no NUL byte.
@deal.pre(
    _RUN_ANALYZER_CHECKS[11], message="source arguments contain no NUL byte"
)
# Source arguments are unique.
@deal.pre(_RUN_ANALYZER_CHECKS[12], message="source arguments are unique")
# Source arguments remain project relative.
@deal.pre(
    _RUN_ANALYZER_CHECKS[13],
    message="source arguments remain project relative",
)
# Every requested source is a Python file.
@deal.pre(
    _RUN_ANALYZER_CHECKS[14], message="every requested source is a Python file"
)
# Permit subprocess execution, report output and interpreter state.
@deal.has("io", "global", "syscall")
# Return an actual Boolean.
@deal.ensure(
    _RUN_ANALYZER_CHECKS[6],
    message="return an actual boolean",
)
# Analyzer module names must be importable identifiers.
@deal.pre(
    _RUN_ANALYZER_CHECKS[5],
    message="analyzer module names must be importable identifiers",
)
# Source arguments must be nonempty file names.
@deal.pre(
    _RUN_ANALYZER_CHECKS[4],
    message="source arguments must be nonempty file names",
)
# A run requires at least one requested file.
@deal.pre(
    _RUN_ANALYZER_CHECKS[3],
    message="a run requires at least one requested file",
)
# Callback location is absent or a positive source line.
@deal.pre(
    _RUN_ANALYZER_CHECKS[2],
    message="callback location is absent or a positive source line",
)
# Require files to be list.
@deal.pre(
    _RUN_ANALYZER_CHECKS[1],
    message="require files to be list",
)
# Require analyzer to be Analyzer.
@deal.pre(
    _RUN_ANALYZER_CHECKS[0],
    message="require analyzer to be analyzer",
)
# Capture one tool's raw output and isolate failures from subsequent tools.
def run_analyzer(
    analyzer: Analyzer, files: list[str], line: int | None
) -> bool:
    """Run one analyzer and report its untouched output and gate result."""
    try:
        result = run_python_module(
            analyzer.name, (*analyzer.args, *files), ROOT,
            timeout=ANALYZER_TIMEOUT_SECONDS,
        )
    except ProcessTimeout as exc:
        # TimeoutExpired can carry bytes even for a text-mode invocation.
        # Preserve bytes in diagnostic reprs; do not parse a partial report.
        print(f"\n--- {analyzer.name} (execution timeout) ---")
        print(str(exc), file=sys.stderr)
        print(f"Partial stdout: {exc.stdout!r}")
        print(f"Partial stderr: {exc.stderr!r}", file=sys.stderr)
        return False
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
        if analyzer.name in ("bandit", "radon"):
            payload = report_value(
                cast(object, json.loads(
                    result.stdout, object_pairs_hook=unique_json_object
                )), ReportObject
            )
            if analyzer.name == "bandit":
                _ = bandit_evidence(payload, tuple(files))
            else:
                expected = {
                    path: radon_source_blocks(ast.parse(
                        (ROOT / path).read_bytes(), filename=path
                    ))
                    for path in files
                }
                _ = radon_evidence(payload, expected)
    except (
        TypeError, ValueError, KeyError, AttributeError, OSError, SyntaxError
    ) as exc:
        print(f"Unrecognized analyzer output: {exc}", file=sys.stderr)
        return False
    status_ok = result.returncode == (analyzer.finding_status if raw else 0)
    print(f"Raw: {raw}; approved: {accepted}; actionable: {raw - accepted}")
    return status_ok and raw == accepted


class GateResult(NamedTuple):
    """The actual analyzed files, callback location and tool outcomes."""

    files: tuple[str, ...]
    callback: int | None
    outcomes: tuple[tuple[str, bool], ...]
    exit_code: int


class _MainSpec(TypedDict):
    """Deal argument namespace for the completed quality gate."""

    result: GateResult


_MAIN_CHECKS: tuple[Callable[[_MainSpec], bool], ...] = (
    # The configured analyzer roster contains no duplicate names.
    lambda _: len(ANALYZERS) == len({a.name for a in ANALYZERS}),
    # The quality gate has analyzers configured.
    lambda _: bool(ANALYZERS),
    # The interpreter path is available for subprocess execution.
    lambda _: bool(sys.executable),
    # Exit status is an exact integer.
    lambda _: is_(type(_["result"].exit_code), int),
    # Exit status is a gate pass or failure.
    lambda _: _["result"].exit_code in (0, 1),
    # Return the observations rather than just an opaque integer.
    lambda _: isinstance(cast(object, _["result"]), GateResult),
    # Preserve the exact configured roster and its order, including failures.
    lambda _: tuple(name for name, _passed in _["result"].outcomes)
    == tuple(a.name for a in ANALYZERS),
    # Every outcome is a genuine Boolean; integer statuses are not outcomes.
    lambda _: all(isinstance(cast(object, passed), bool)
                  for _name, passed in _["result"].outcomes),
    # All passing tools must produce a successful process status.
    lambda _: not all(passed for _name, passed in _["result"].outcomes)
    or _["result"].exit_code == 0,
    # A failed tool cannot be hidden by subsequent passing tools.
    lambda _: all(passed for _name, passed in _["result"].outcomes)
    or _["result"].exit_code == 1,
    # Store the source inventory as an immutable tuple.
    lambda _: isinstance(cast(object, _["result"].files), tuple),
    # Include the specific file whose callback is validated.
    lambda _: "scratchpad_editor.py" in _["result"].files,
    # A source list must not have repeated command arguments.
    lambda _: len(_["result"].files) == len(set(_["result"].files)),
    # Callback absence is explicit; a discovered location is one-based.
    lambda _: _["result"].callback is None
    or is_(type(_["result"].callback), int) and _["result"].callback > 0,
    # An immutable result sequence records every tool's outcome.
    lambda _: isinstance(cast(object, _["result"].outcomes), tuple),
)


# Permit subprocess execution, report output and interpreter state.
@deal.has("io", "global", "syscall")
# Tool outcomes form an immutable sequence.
@deal.ensure(
    _MAIN_CHECKS[14], message="tool outcomes form an immutable sequence"
)
# Callback location is absent or one-based.
@deal.ensure(
    _MAIN_CHECKS[13], message="callback location is absent or one-based"
)
# Analyzed source arguments are unique.
@deal.ensure(_MAIN_CHECKS[12], message="analyzed source arguments are unique")
# Callback source is in analyzed inventory.
@deal.ensure(
    _MAIN_CHECKS[11], message="callback source is in analyzed inventory"
)
# Source inventory is immutable.
@deal.ensure(_MAIN_CHECKS[10], message="source inventory is immutable")
# Any failed tool fails the gate.
@deal.ensure(_MAIN_CHECKS[9], message="any failed tool fails the gate")
# All passing tools pass the gate.
@deal.ensure(_MAIN_CHECKS[8], message="all passing tools pass the gate")
# Tool outcomes are boolean.
@deal.ensure(_MAIN_CHECKS[7], message="tool outcomes are Boolean")
# Tool outcome names match configured order.
@deal.ensure(
    _MAIN_CHECKS[6], message="tool outcome names match configured order"
)
# Exit status is a gate pass or failure.
@deal.ensure(
    _MAIN_CHECKS[4],
    message="exit status is a gate pass or failure",
)
# Exit status is an exact integer.
@deal.ensure(
    _MAIN_CHECKS[3],
    message="exit status is an exact integer",
)
# Return complete gate result.
@deal.ensure(_MAIN_CHECKS[5], message="return complete gate result")
# The interpreter path is available for subprocess execution.
@deal.pre(
    _MAIN_CHECKS[2],
    message="the interpreter path is available for subprocess execution",
)
# The quality gate has analyzers configured.
@deal.pre(
    _MAIN_CHECKS[1],
    message="the quality gate has analyzers configured",
)
# The configured analyzer roster contains no duplicate names.
@deal.pre(
    _MAIN_CHECKS[0],
    message="the configured analyzer roster contains no duplicate names",
)
# Run the entire analyzer list before producing the aggregate pass or failure
# status.
def main() -> GateResult:
    """Run all tools; fail closed for unexpected diagnostics or tool errors."""
    files = analysis_files()
    line = callback_line(
        (ROOT / "scratchpad_editor.py").read_text(encoding="utf-8")
    )
    # Materialize every outcome before using all(); a generator would
    # short-circuit and silently skip tools after the first failure.
    outcomes = tuple(
        (analyzer.name, run_analyzer(analyzer, files, line))
        for analyzer in ANALYZERS
    )
    return GateResult(
        tuple(files), line, outcomes,
        0 if all(passed for _name, passed in outcomes) else 1,
    )


if __name__ == "__main__":
    raise SystemExit(main().exit_code)
