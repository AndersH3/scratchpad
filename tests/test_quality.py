# Developer gate report-schema, exception and subprocess failure tests.

"""Regression tests for the exact development-only diagnostic exception."""

import ast
import io
import json
import re
import unittest
from collections.abc import Callable
from contextlib import redirect_stderr, redirect_stdout
from operator import is_
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TypedDict, cast
from unittest.mock import patch

import deal as runtime_deal
from deal.introspection import Ensure

import scratchpad_contracts as deal
from scratchpad_process import ProcessResult, ProcessTimeout
from scratchpad_quality import (
    ANALYZER_TIMEOUT_SECONDS,
    ANALYZERS,
    NATIVE_QT_MODULES,
    analysis_files,
    approved_flake8,
    approved_pylint,
    callback_line,
    main,
    report_counts,
    run_analyzer,
)
from scratchpad_reports import (
    ProspectorEvidence,
    prospector_evidence,
    radon_count,
)
from tests.test_contracts import introspection_api, validate_result


# Build an independent fixture that represents the exact permitted raw
# diagnostic.
def pylint_callback(line: int) -> dict[str, object]:
    """Provide a representative raw record from the pinned Pylint."""
    return {
        "path": "scratchpad_editor.py",
        "obj": "Editor.eventFilter",
        "messageId": "C0103",
        "line": line,
        "type": "convention",
        "symbol": "invalid-name",
        "message": (
            'Method name "eventFilter" doesn\'t conform to snake_case '
            "naming style"
        ),
    }


class _RadonFixtureSpec(TypedDict):
    """The independently generated Radon fixture and requested source list."""

    files: list[str]
    result: dict[str, object]


_RADON_FIXTURE: tuple[Callable[[_RadonFixtureSpec], bool], ...] = (
    # Source paths come in a reusable list.
    lambda _: isinstance(cast(object, _["files"]), list),
    # Each requested source is an ordinary textual Python argument.
    lambda _: all(isinstance(cast(object, path), str)
                  and Path(path).suffix == ".py" for path in _["files"]),
    # Fixtures must not read outside the project.
    lambda _: all(not Path(path).is_absolute() and ".." not in Path(path).parts
                  for path in _["files"]),
    # Repeated arguments cannot manufacture additional scope.
    lambda _: len(_["files"]) == len(set(_["files"])),
    # No unrelated file may appear in the fixture.
    lambda _: set(_["result"]) <= set(_["files"]),
    # Native Radon omits paths with no outer blocks.
    lambda _: all(isinstance(group, list) and bool(cast(list[object], group))
                  for group in _["result"].values()),
    # Each source block is an object with the actual report fields.
    lambda _: all(set(block) == {
        "type", "name", "lineno", "col_offset", "rank", "complexity"
    } for group in _["result"].values()
        for block in cast(list[dict[str, object]], group)),
    # All fixture block identities have supported categories.
    lambda _: all(block["type"] in ("function", "class", "method")
                  for group in _["result"].values()
                  for block in cast(list[dict[str, object]], group)),
    # The test fixture always represents low-complexity A blocks.
    lambda _: all(block["rank"] == "A" for group in _["result"].values()
                  for block in cast(list[dict[str, object]], group)),
    # The independent clean numerical complexity is exactly one.
    lambda _: all(is_(type(block["complexity"]), int)
                  and block["complexity"] == 1
                  for group in _["result"].values()
                  for block in cast(list[dict[str, object]], group)),
    # Block names are actual Python identifiers.
    lambda _: all(isinstance(block["name"], str)
                  and block["name"].isidentifier()
                  for group in _["result"].values()
                  for block in cast(list[dict[str, object]], group)),
    # Source locations use positive one-based line numbers.
    lambda _: all(isinstance(block["lineno"], int) and block["lineno"] > 0
                  for group in _["result"].values()
                  for block in cast(list[dict[str, object]], group)),
    # Source columns use nonnegative zero-based offsets.
    lambda _: all(isinstance(block["col_offset"], int)
                  and block["col_offset"] >= 0
                  for group in _["result"].values()
                  for block in cast(list[dict[str, object]], group)),
    # Every outer block occurs once rather than being copied under its class.
    lambda _: all(len({
        (block["name"], block["lineno"], block["col_offset"], block["type"])
        for block in cast(list[dict[str, object]], group)
    }) == len(cast(list[object], group))
        for group in _["result"].values()),
)


# The fixture independently reads and parses actual source files.
@deal.has("read", "import")
# No class-method duplicate may inflate the fixture's scope.
@deal.ensure(_RADON_FIXTURE[13], message="fixture unique outer identities")
# Columns are zero-based and nonnegative.
@deal.ensure(_RADON_FIXTURE[12], message="fixture source columns")
# Lines are one-based and positive.
@deal.ensure(_RADON_FIXTURE[11], message="fixture source lines")
# Actual block names are Python identifiers.
@deal.ensure(_RADON_FIXTURE[10], message="fixture block names")
# The clean fixture uses exact unit complexity.
@deal.ensure(_RADON_FIXTURE[9], message="fixture clean numerical complexity")
# The clean fixture uses grade A.
@deal.ensure(_RADON_FIXTURE[8], message="fixture clean rank")
# Outer block kind is one of the supported categories.
@deal.ensure(_RADON_FIXTURE[7], message="fixture supported block kinds")
# Report every required field for each source block.
@deal.ensure(_RADON_FIXTURE[6], message="fixture block field schema")
# No empty source block groups are emitted.
@deal.ensure(_RADON_FIXTURE[5], message="fixture nonempty block groups")
# Do not invent unrelated source paths.
@deal.ensure(_RADON_FIXTURE[4], message="fixture requested source paths")
# Reject repeated source arguments.
@deal.pre(_RADON_FIXTURE[3], message="fixture unique source arguments")
# Only project-local paths are allowed.
@deal.pre(_RADON_FIXTURE[2], message="fixture project relative sources")
# Require textual Python source arguments.
@deal.pre(_RADON_FIXTURE[1], message="fixture Python source arguments")
# The source sequence is reusable.
@deal.pre(_RADON_FIXTURE[0], message="fixture ordered source list")
# Build a clean fixture from the project's directly declared outer blocks.
def radon_fixture(files: list[str]) -> dict[str, object]:
    """Use AST declarations, independently of the report validator."""
    report: dict[str, object] = {}
    for name in files:
        tree = ast.parse(
            (Path(__file__).resolve().parents[1] / name).read_bytes()
        )
        blocks: list[tuple[
            str, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
        ]] = [
            ("function", node) for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                blocks.append(("class", node))
                blocks.extend(
                    ("method", child) for child in node.body
                    if isinstance(
                        child, (ast.FunctionDef, ast.AsyncFunctionDef)
                    )
                )
        if blocks:
            report[name] = [
                {"type": kind, "name": item.name, "lineno": item.lineno,
                 "col_offset": item.col_offset, "rank": "A", "complexity": 1}
                for kind, item in blocks
            ]
    return report


class _ReportFixtureSpec(TypedDict):
    """Inputs and the independent fixture's nine native output streams."""

    pylint_records: list[dict[str, object]]
    flake8: str
    result: tuple[str, ...]


_REPORT_FIXTURE: tuple[Callable[[_ReportFixtureSpec], bool], ...] = (
    # Diagnostic fixtures must retain their original ordered records.
    lambda _: isinstance(cast(object, _["pylint_records"]), list),
    # Every Pylint record is an object, not an arbitrary scalar.
    lambda _: all(isinstance(cast(object, item), dict)
                  for item in _["pylint_records"]),
    # Flake8 is supplied as native diagnostic text.
    lambda _: isinstance(cast(object, _["flake8"]), str),
    # All nine analyzers have one distinct output slot.
    lambda _: len(_["result"]) == 9,
    # Preserve the actual raw Pylint diagnostic objects.
    lambda _: cast(dict[str, object], json.loads(
        _["result"][0]
    ))["messages"] == _["pylint_records"],
    # Pylint's fixture describes the original convention count.
    lambda _: cast(dict[str, dict[str, dict[str, int]]], json.loads(
        _["result"][0]
    ))["statistics"]["messageTypeCount"]["convention"]
    == len(_["pylint_records"]),
    # Preserve the deliberately larger Pylint module tally.
    lambda _: cast(dict[str, dict[str, int]], json.loads(
        _["result"][0]
    ))["statistics"]["modulesLinted"] == len(analysis_files()) + 2,
    # Prospector's diagnostic array is empty.
    lambda _: cast(dict[str, object], json.loads(
        _["result"][1]
    ))["messages"] == [],
    # Prospector reports every configured component in its fixture.
    lambda _: cast(dict[str, dict[str, object]], json.loads(
        _["result"][1]
    ))["summary"]["tools"] == [
        "dodgy", "mccabe", "profile-validator",
        "pycodestyle", "pyflakes", "pylint",
    ],
    # BasedPyright includes zero diagnostics and the actual source tally.
    lambda _: cast(dict[str, object], json.loads(_["result"][2])) == {
        "generalDiagnostics": [],
        "summary": {"filesAnalyzed": len(analysis_files()), "errorCount": 0,
                    "warningCount": 0, "informationCount": 0},
    },
    # Ruff has its native empty list.
    lambda _: _["result"][3] == "[]",
    # Flake8 must preserve the exact supplied text.
    lambda _: _["result"][4] == _["flake8"],
    # Preserve the independent Radon fixture for the full source scope.
    lambda _: cast(object, json.loads(_["result"][5]))
    == radon_fixture(analysis_files()),
    # Vulture emits no text for a clean report.
    lambda _: _["result"][6] == "",
    # Bandit includes exactly one metrics object for every source and total.
    lambda _: set(cast(dict[str, dict[str, object]], json.loads(
        _["result"][7]
    ))["metrics"]) == set(analysis_files()) | {"_totals"},
    # Bandit has no errors or findings in the clean fixture.
    lambda _: cast(dict[str, object], json.loads(_["result"][7]))["errors"]
    == [] and cast(dict[str, object], json.loads(_["result"][7]))["results"]
    == [],
    # Pyflakes emits no text for a clean report.
    lambda _: _["result"][8] == "",
)


# The Radon fixture and scope inventory read project sources.
@deal.has("global", "read", "import")
# Preserve the native clean Pyflakes output.
@deal.ensure(_REPORT_FIXTURE[16], message="clean Pyflakes fixture")
# Preserve Bandit's clean findings and error lists.
@deal.ensure(_REPORT_FIXTURE[15], message="clean Bandit results and errors")
# Require exact Bandit file scope.
@deal.ensure(_REPORT_FIXTURE[14], message="complete Bandit metrics scope")
# Preserve clean Vulture output.
@deal.ensure(_REPORT_FIXTURE[13], message="clean Vulture fixture")
# Radon reflects actual source outer declarations.
@deal.ensure(_REPORT_FIXTURE[12], message="complete Radon fixture")
# Preserve Flake8 diagnostic text.
@deal.ensure(_REPORT_FIXTURE[11], message="observed Flake8 text")
# Ruff uses an empty array.
@deal.ensure(_REPORT_FIXTURE[10], message="clean Ruff fixture")
# BasedPyright includes its independent clean summary.
@deal.ensure(_REPORT_FIXTURE[9], message="complete BasedPyright fixture")
# Every Prospector component is represented.
@deal.ensure(_REPORT_FIXTURE[8], message="Prospector component roster")
# Prospector reports a clean diagnostic array.
@deal.ensure(_REPORT_FIXTURE[7], message="clean Prospector fixture")
# Pylint reports its larger module tally.
@deal.ensure(_REPORT_FIXTURE[6], message="Pylint fixture module scope")
# Pylint convention count matches the fixture inputs.
@deal.ensure(_REPORT_FIXTURE[5], message="Pylint fixture convention count")
# Retain every supplied record.
@deal.ensure(_REPORT_FIXTURE[4], message="Pylint original fixture records")
# Return all nine fixture streams.
@deal.ensure(_REPORT_FIXTURE[3], message="nine fixture streams")
# Text diagnostics must be textual.
@deal.pre(_REPORT_FIXTURE[2], message="Flake8 fixture text")
# Every Pylint diagnostic is a mapping.
@deal.pre(_REPORT_FIXTURE[1], message="Pylint fixture record domain")
# Preserve a reusable ordered diagnostic list.
@deal.pre(_REPORT_FIXTURE[0], message="ordered Pylint fixture input")
# Construct the pinned tool summary shapes without relying on the production
# parser.
def valid_reports(
    pylint_records: list[dict[str, object]], flake8: str = ""
) -> tuple[str, ...]:
    """Independent fixture for each pinned tool's required report fields."""
    files = len(analysis_files())
    # Independent complete metrics fixture, including suppression counters.
    metrics = {
        "SEVERITY.HIGH": 0, "SEVERITY.MEDIUM": 0,
        "SEVERITY.LOW": 0, "SEVERITY.UNDEFINED": 0,
        "CONFIDENCE.HIGH": 0, "CONFIDENCE.MEDIUM": 0,
        "CONFIDENCE.LOW": 0, "CONFIDENCE.UNDEFINED": 0,
        "loc": 0, "nosec": 0, "skipped_tests": 0,
    }
    return (
        json.dumps(
            {
                "messages": pylint_records,
                "statistics": {
                    "messageTypeCount": {
                        "fatal": 0,
                        "error": 0,
                        "warning": 0,
                        "refactor": 0,
                        "convention": len(pylint_records),
                        "info": 0,
                    },
                    "modulesLinted": files + 2,
                },
            }
        ),
        json.dumps(
            {
                "messages": [],
                "summary": {
                    "message_count": 0,
                    "tools": [
                        "dodgy", "mccabe", "profile-validator",
                        "pycodestyle", "pyflakes", "pylint",
                    ],
                },
                "profile": {
                    "pylint": {
                        "options": {
                            "extension-pkg-allow-list": (
                                "PyQt5.QtCore,PyQt5.QtGui,PyQt5.QtWidgets,"
                                "PyQt5.Qsci,PyQt5.sip,PyQt5.QtTest,"
                                "PyQt6.QtCore,PyQt6.QtGui,PyQt6.QtWidgets,"
                                "PyQt6.Qsci,PyQt6.sip,PyQt6.QtTest"
                            ),
                        }
                    }
                },
            }
        ),
        json.dumps(
            {
                "generalDiagnostics": [],
                "summary": {
                    "filesAnalyzed": files,
                    "errorCount": 0,
                    "warningCount": 0,
                    "informationCount": 0,
                },
            }
        ),
        "[]",
        flake8,
        json.dumps(radon_fixture(analysis_files())),
        "",
        json.dumps(
            {
                "results": [],
                "errors": [],
                "metrics": {
                    **{path: dict(metrics) for path in analysis_files()},
                    "_totals": dict(metrics),
                },
            }
        ),
        "",
    )


class _ScopeTestSpec(TypedDict):
    """Actual observed inventory from the recursive-scope regression."""

    self: "QualityTests"
    result: None


_SCOPE_TEST: tuple[Callable[[_ScopeTestSpec], bool], ...] = (
    # An ordinary top-level application module must appear.
    lambda _: "module.py" in _["self"].scope_observed,
    # Authored package modules must not disappear below one directory.
    lambda _: str(Path("pkg/deeper/module.py")) in _["self"].scope_observed,
    # Nested tests are subject to the same analysis as root tests.
    lambda _: str(Path("tests/nested/test_module.py"))
    in _["self"].scope_observed,
    # Hidden project automation is authored code, not a generated cache.
    lambda _: str(Path(".github/tools/check.py"))
    in _["self"].scope_observed,
    # A local Linux Python environment contains third-party dependencies.
    lambda _: str(Path(".venv/lib/dependency.py"))
    not in _["self"].scope_observed,
    # A local Windows Python environment contains third-party dependencies.
    lambda _: str(Path(".venv-windows/lib/dependency.py"))
    not in _["self"].scope_observed,
    # An executable build directory may contain generated Python.
    lambda _: str(Path("build-windows/build.py"))
    not in _["self"].scope_observed,
    # A distribution directory may contain copied dependency code.
    lambda _: str(Path("dist-windows/package.py"))
    not in _["self"].scope_observed,
    # Nested bytecode caches are not authored source.
    lambda _: str(Path("pkg/__pycache__/generated.py"))
    not in _["self"].scope_observed,
    # Pytest-generated cache files are not project code.
    lambda _: str(Path(".pytest_cache/generated.py"))
    not in _["self"].scope_observed,
    # Ruff-generated cache files are not project code.
    lambda _: str(Path(".ruff_cache/generated.py"))
    not in _["self"].scope_observed,
    # Plain non-Python input data is outside the Python analyzer roster.
    lambda _: "notes.txt" not in _["self"].scope_observed,
    # Repeated source arguments are not allowed.
    lambda _: len(_["self"].scope_observed)
    == len(set(_["self"].scope_observed)),
    # Deterministic traversal order is part of the observable audit.
    lambda _: list(_["self"].scope_observed)
    == sorted(_["self"].scope_observed),
    # No fabricated path may appear in the isolated fixture.
    lambda _: len(_["self"].scope_observed) == 4,
)


class QualityTests(unittest.TestCase):
    """Check that unrelated diagnostics can never count as accepted."""

    scope_observed: tuple[str, ...] = ()

    # Exercise actual root inventory rather than an artificial result.
    def test_analysis_files_rejects_resolved_aliases(self) -> None:
        """Reject external symlinks and duplicate resolved source paths."""
        with TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            root = base / "repo"
            root.mkdir()
            (root / "tests").mkdir()
            (root / "module.py").touch()
            (root / "tests" / "test_module.py").touch()
            with patch("scratchpad_quality.ROOT", root):
                self.assertEqual(
                    analysis_files(),
                    ["module.py", str(Path("tests/test_module.py"))],
                )
                alias = root / "alias.py"
                try:
                    alias.symlink_to(root / "module.py")
                except OSError:
                    self.skipTest("Host does not support creating symlinks")
                with self.assertRaises(ValueError):
                    _ = analysis_files()
                alias.unlink()
                outside = base / "external.py"
                outside.touch()
                alias.symlink_to(outside)
                with self.assertRaises(ValueError):
                    _ = analysis_files()

    # The measured inventory has exactly four files.
    @deal.ensure(_SCOPE_TEST[14], message="exact observed scope count")
    # The measured inventory is sorted.
    @deal.ensure(_SCOPE_TEST[13], message="deterministic source ordering")
    # The measured inventory has no duplicates.
    @deal.ensure(_SCOPE_TEST[12], message="no repeated paths")
    # Non-Python input is not Python source.
    @deal.ensure(_SCOPE_TEST[11], message="non-Python file excluded")
    # Ruff cache artifacts are excluded.
    @deal.ensure(_SCOPE_TEST[10], message="Ruff cache excluded")
    # Pytest cache artifacts are excluded.
    @deal.ensure(_SCOPE_TEST[9], message="pytest cache excluded")
    # Nested cache artifacts are excluded.
    @deal.ensure(_SCOPE_TEST[8], message="nested bytecode cache excluded")
    # Generated distribution output is excluded.
    @deal.ensure(_SCOPE_TEST[7], message="distribution output excluded")
    # Generated build output is excluded.
    @deal.ensure(_SCOPE_TEST[6], message="build output excluded")
    # Generated Windows dependencies are excluded.
    @deal.ensure(_SCOPE_TEST[5], message="Windows dependencies excluded")
    # Generated Linux dependencies are excluded.
    @deal.ensure(_SCOPE_TEST[4], message="Linux dependencies excluded")
    # Hidden authored automation must participate.
    @deal.ensure(_SCOPE_TEST[3], message="hidden automation included")
    # Nested test functions must participate.
    @deal.ensure(_SCOPE_TEST[2], message="nested tests included")
    # Nested application modules must participate.
    @deal.ensure(_SCOPE_TEST[1], message="nested package included")
    # Root source must participate in the analysis.
    @deal.ensure(_SCOPE_TEST[0], message="root source included")
    # Include future nested source and tests, excluding generated artifacts.
    def test_analysis_files_recursive_scope(self) -> None:
        """Discover authored Python files at arbitrary project depth."""
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            for name in (
                "pkg/deeper/module.py", "tests/nested/test_module.py",
                ".github/tools/check.py", "module.py",
                ".venv/lib/dependency.py", ".venv-windows/lib/dependency.py",
                "build-windows/build.py", "dist-windows/package.py",
                "pkg/__pycache__/generated.py", ".pytest_cache/generated.py",
                ".ruff_cache/generated.py", "notes.txt",
            ):
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.touch()
            with patch("scratchpad_quality.ROOT", root):
                self.scope_observed = tuple(analysis_files())
                self.assertEqual(list(self.scope_observed), sorted(
                    str(Path(name)) for name in (
                        "pkg/deeper/module.py", "tests/nested/test_module.py",
                        ".github/tools/check.py", "module.py",
                    )
                ))

    # Command-option names and line separators cannot become tool arguments.
    def test_analysis_files_rejects_unsafe_names(self) -> None:
        """Fail closed for a source filename that is a command option."""
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "tests").mkdir()
            (root / "-bad.py").touch()
            with (
                patch("scratchpad_quality.ROOT", root),
                self.assertRaises(ValueError),
            ):
                _ = analysis_files()

    # Check that source shifts work but similarly named methods cannot acquire
    # the exception.
    def test_callback_exception_requires_expected_class_and_override(
        self,
    ) -> None:
        """Find the intended method only, including after line movement."""
        outside = (
            "class Other:\n    @override\n    def eventFilter(self): ...\n"
        )
        no_override = "class Editor:\n    def eventFilter(self): ...\n"
        source = (
            "class Editor:\n    @override\n    def eventFilter(self): ...\n"
        )
        self.assertIsNone(callback_line(outside))
        self.assertIsNone(callback_line(no_override))
        self.assertEqual(callback_line(source), 3)
        self.assertEqual(callback_line("\n\n" + source), 5)
        for ambiguous in (
            source + source,
            source + "    def eventFilter(self): ...\n",
            source.replace("def eventFilter", "async def eventFilter"),
            source.replace("@override", "@override\n    @override"),
            source.replace("@override", "@typing.override"),
        ):
            with self.subTest(source=ambiguous):
                self.assertIsNone(callback_line(ambiguous))

    # Mutate raw diagnostic identity fields individually to test narrow
    # acceptance.
    def test_only_exact_pylint_diagnostic_is_accepted(self) -> None:
        """Reject wrong object, source path, diagnostic code or line."""
        good = pylint_callback(305)
        self.assertTrue(approved_pylint(good, 305))
        self.assertFalse(approved_pylint(good, None))
        for key, wrong in (
            ("path", "other.py"),
            ("obj", "Other.eventFilter"),
            ("messageId", "E0103"),
            ("line", 304),
            ("symbol", "other"),
            ("type", "error"),
            ("message", "A different naming finding"),
        ):
            with self.subTest(key=key):
                self.assertFalse(approved_pylint({**good, key: wrong}, 305))

    # JSON Boolean values compare equal to the integers zero and one in Python.
    def test_pylint_line_must_be_exact_integer(self) -> None:
        """Never approve a Boolean masquerading as a diagnostic line."""
        self.assertTrue(approved_pylint(pylint_callback(1), 1))
        self.assertFalse(
            approved_pylint({**pylint_callback(1), "line": True}, 1)
        )

    # Challenge location, text and duplicate handling without weakening the
    # approved exception.
    def test_only_exact_flake8_diagnostic_is_accepted(self) -> None:
        """Reject another file, line, diagnostic or method."""
        good = (
            "scratchpad_editor.py:305:10: N802 "
            "function name 'eventFilter' should be lowercase"
        )
        self.assertTrue(approved_flake8(good, 305))
        self.assertFalse(approved_flake8(good, None))
        for old, new in (
            ("scratchpad_editor.py", "tests/test_example.py"),
            ("305", "306"),
            ("N802", "E802"),
            ("eventFilter", "keyPressEvent"),
        ):
            with self.subTest(old=old):
                self.assertFalse(approved_flake8(good.replace(old, new), 305))
        for column in ("0", "01", "-1", "+1", "١", "zero", "10\n"):
            with self.subTest(column=column):
                self.assertFalse(
                    approved_flake8(good.replace(":10:", f":{column}:"), 305)
                )
        self.assertFalse(approved_flake8("junk " + good, 305))
        self.assertFalse(approved_flake8(good + "\n", 305))
        self.assertEqual(
            report_counts(ANALYZERS[4], good + "\nextra finding", 305),
            (2, 1),
        )
        # Never accept several instances for a single approved method.
        self.assertEqual(
            report_counts(ANALYZERS[4], good + "\n" + good, 305),
            (2, 1),
        )

    # Pass malformed JSON and wrong object shapes to the real report parser.
    def test_invalid_report_is_not_treated_as_empty(self) -> None:
        """Malformed tool reports fail instead of reporting zero findings."""
        with self.assertRaises(ValueError):
            _ = report_counts(ANALYZERS[0], "not JSON", 305)
        with self.assertRaises(KeyError):
            _ = report_counts(ANALYZERS[0], "{}", 305)
        with self.assertRaises(TypeError):
            _ = report_counts(ANALYZERS[0], '{"messages": {}}', 305)

    # Simulate a failing analyzer in every position and verify later tools run.
    def test_gate_fails_closed_on_tool_failure(self) -> None:
        """Even with empty JSON, failed tools cannot yield a passing gate."""
        # Simulate all nine tool outputs. A nonzero exit with an empty
        # diagnostic list must be treated as a tool failure, not a pass.
        outputs = valid_reports([])
        for index, analyzer in enumerate(ANALYZERS):
            with self.subTest(tool=analyzer.name):
                reports = [
                    ProcessResult(
                        (entry.name,),
                        2 if i == index else 0,
                        output,
                        "",
                    )
                    for i, (entry, output) in enumerate(
                        zip(ANALYZERS, outputs, strict=True)
                    )
                ]
                with (
                    patch(
                        "scratchpad_quality.run_python_module",
                        side_effect=reports,
                    ) as runner,
                    redirect_stdout(io.StringIO()),
                    redirect_stderr(io.StringIO()),
                ):
                    result = main()
                    self.assertEqual(result.exit_code, 1)
                    self.assertEqual(
                        result.outcomes,
                        tuple((entry.name, i != index)
                              for i, entry in enumerate(ANALYZERS)),
                    )
                    self.assertEqual(result.files, tuple(analysis_files()))
                    self.assertEqual(runner.call_count, len(ANALYZERS))

    # Check that the approved raw diagnostic remains visible and duplicates
    # still fail.
    def test_gate_reports_raw_and_actionable_counts(self) -> None:
        """An approved diagnostic stays in raw counts; another one fails."""
        line = 305
        item = pylint_callback(line)
        flake8 = (
            f"scratchpad_editor.py:{line}:10: N802 "
            "function name 'eventFilter' should be lowercase"
        )
        for extra in (False, True):
            outputs = valid_reports([item, item] if extra else [item], flake8)
            reports = [
                ProcessResult(
                    (entry.name,),
                    entry.finding_status if raw else 0,
                    output,
                    "",
                )
                for entry, output, raw in zip(
                    ANALYZERS, outputs, (1, 0, 0, 0, 1, 0, 0, 0, 0),
                    strict=True
                )
            ]
            out = io.StringIO()
            with (
                self.subTest(extra=extra),
                patch("scratchpad_quality.callback_line", return_value=line),
                patch(
                    "scratchpad_quality.run_python_module", side_effect=reports
                ),
                redirect_stdout(out),
            ):
                self.assertEqual(main().exit_code, int(extra))
                expected = (
                    f"Raw: {1 + int(extra)}; approved: 1; "
                    + f"actionable: {int(extra)}"
                )
                self.assertIn(expected, out.getvalue())
                self.assertIn(outputs[0], out.getvalue())

    # Ensure an empty diagnostic list alone cannot establish a valid complete
    # report.
    def test_clean_report_requires_complete_summary(self) -> None:
        """Reject incomplete otherwise clean JSON for summary-based tools."""
        for analyzer, key in zip(
            ANALYZERS[:3],
            ("messages", "messages", "generalDiagnostics"),
            strict=True,
        ):
            with self.subTest(tool=analyzer.name), self.assertRaises(KeyError):
                _ = report_counts(analyzer, json.dumps({key: []}), None)

    # Inject nonzero summaries against clean lists to prevent inconsistent
    # false passes.
    def test_summaries_must_match_diagnostic_counts(self) -> None:
        """A valid empty list cannot hide the summary's nonzero count."""
        outputs = valid_reports([])
        for analyzer, old, new, output in zip(
            ANALYZERS[:3],
            ('"error": 0', '"message_count": 0', '"warningCount": 0'),
            ('"error": 1', '"message_count": 1', '"warningCount": 1'),
            outputs[:3],
            strict=True,
        ):
            with (
                self.subTest(tool=analyzer.name),
                self.assertRaises(ValueError),
            ):
                _ = report_counts(analyzer, output.replace(old, new), None)

    # Challenge invalid and insufficient scope tallies with representative
    # report fixtures.
    def test_summaries_reject_bad_counts_and_incomplete_scope(self) -> None:
        """Negative, non-integer and too-small file tallies fail closed."""
        outputs = valid_reports([])
        for analyzer, field, output in (
            (ANALYZERS[0], "modulesLinted", outputs[0]),
            (ANALYZERS[2], "filesAnalyzed", outputs[2]),
        ):
            # Replace the actual reported file count without relying on a
            # specific current source tree size.
            for wrong in ("-1", "true", '"5"', "0", "1.5"):
                changed = re.sub(
                    f'"{field}": [0-9]+', f'"{field}": {wrong}', output
                )
                with (
                    self.subTest(tool=analyzer.name, count=wrong),
                    self.assertRaises(ValueError),
                ):
                    _ = report_counts(analyzer, changed, None, 2)

    # Remove a required tool or alter the effective Qt list to exercise profile
    # drift detection.
    def test_prospector_requires_tools_and_native_allowlist(self) -> None:
        """Detect an omitted tool or drift in the effective Qt allow-list."""
        output = valid_reports([])[1]
        for old, new in (
            ('"pyflakes", ', ""),
            ("PyQt6.QtTest", "PyQt6.QtUnknown"),
            (",".join(NATIVE_QT_MODULES), "*"),
        ):
            with self.subTest(old=old), self.assertRaises(ValueError):
                _ = report_counts(ANALYZERS[1], output.replace(old, new), None)

    # Exercise non-object diagnostics through the per-tool execution failure
    # boundary.
    def test_direct_tool_run_rejects_malformed_record(self) -> None:
        """A non-object Ruff diagnostic is not interpreted as clean."""
        result = ProcessResult(("ruff",), 0, "[null]", "")
        with (
            patch("scratchpad_quality.run_python_module", return_value=result),
            redirect_stdout(io.StringIO()) as out,
            redirect_stderr(io.StringIO()) as err,
        ):
            self.assertFalse(
                run_analyzer(ANALYZERS[3], analysis_files(), None)
            )
            self.assertIn("[null]", out.getvalue())
            self.assertIn("Expected diagnostic objects", err.getvalue())

    # Distinguish complexity review blocks from the nested method copies.
    def test_radon_counts_complexity_and_rejects_invalid_reports(self) -> None:
        """Check the full report and its grade C boundary."""
        analyzer = ANALYZERS[5]
        method = {"rank": "C", "complexity": 11}
        output = json.dumps({
            "module.py": [
                {"rank": "B", "complexity": 10, "methods": [method]},
                method,
                {"rank": "F", "complexity": 50},
            ]
        })
        self.assertEqual(report_counts(analyzer, output, None), (2, 0))
        for invalid in (
            '{"module.py": {"error": "parse failed"}}',
            '{"module.py": [{"rank": "A", "complexity": 11}]}',
            '{"module.py": [{"rank": "Z", "complexity": 3}]}',
        ):
            with (
                self.subTest(output=invalid),
                self.assertRaises((TypeError, ValueError)),
            ):
                _ = report_counts(analyzer, invalid, None)

    # Challenge the extracted Radon counter directly, including false
    # counts and malformed individual records.
    def test_radon_counter_evidence_and_negative_controls(self) -> None:
        """Check review-boundary counts and malformed record data."""
        valid: list[dict[str, object]] = [
            {"rank": "B", "complexity": 10},
            {"rank": "C", "complexity": 11},
            {"rank": "F", "complexity": 40},
        ]
        self.assertEqual(radon_count(valid), 2)
        self.assertEqual(radon_count([]), 0)
        invalid: tuple[dict[str, object], ...] = (
            {"rank": "AB", "complexity": 3},
            {"rank": "C", "complexity": 10},
            {"rank": "B", "complexity": 11},
            {"rank": "A", "complexity": True},
            {"rank": "A", "complexity": -1},
        )
        for bad in invalid:
            with (
                self.subTest(record=bad),
                self.assertRaises(ValueError),
            ):
                _ = radon_count([bad])
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(radon_count)
            if isinstance(item, Ensure)
        }
        for name in ("rank review count", "complexity complement count"):
            with (
                self.subTest(contract=name),
                self.assertRaises(runtime_deal.PostContractError),
            ):
                validate_result(checks[name], (valid,), 1)

    # Verify Prospector evidence against the independently constructed JSON
    # fixture, and falsify each of the observed result fields.
    def test_prospector_evidence_preserves_observed_fields(self) -> None:
        """Require actual summary count, sequence and Qt profile evidence."""
        payload = cast(dict[str, object], json.loads(valid_reports([])[1]))
        evidence = prospector_evidence(payload)
        self.assertEqual(evidence.message_count, 0)
        self.assertEqual(
            evidence.extension_allowlist, ",".join(NATIVE_QT_MODULES)
        )
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(prospector_evidence)
            if isinstance(item, Ensure)
        }
        for name, bad in (
            ("observed message count", evidence._replace(message_count=1)),
            ("observed tool sequence", evidence._replace(tools=())),
            ("observed Pylint options", ProspectorEvidence(0, (), "other")),
        ):
            with (
                self.subTest(contract=name),
                self.assertRaises(runtime_deal.PostContractError),
            ):
                validate_result(checks[name], (payload,), bad)

    # Fail closed when Bandit omits scanned files, errors, or severity counts.
    def test_bandit_requires_complete_results_and_metrics(self) -> None:
        """Validate count, coverage and absence of analysis errors."""
        analyzer = ANALYZERS[7]
        totals = {
            "SEVERITY.HIGH": 0, "SEVERITY.MEDIUM": 0,
            "SEVERITY.LOW": 1, "SEVERITY.UNDEFINED": 0,
        }
        report: dict[str, object] = {
            "results": [{"test_id": "B404"}],
            "errors": [],
            "metrics": {
                "module.py": {},
                "_totals": totals,
            },
        }
        self.assertEqual(
            report_counts(analyzer, json.dumps(report), None, 1), (1, 0)
        )
        invalid_reports: tuple[dict[str, object], ...] = (
            {**report, "errors": [{"reason": "parse failed"}]},
            {**report, "results": []},
            {**report, "metrics": {"_totals": totals}},
        )
        for changed in invalid_reports:
            with (
                self.subTest(report=changed),
                self.assertRaises(ValueError),
            ):
                _ = report_counts(analyzer, json.dumps(changed), None, 1)

    # Check that text diagnostics have no new owner-approved exemptions.
    def test_vulture_and_pyflakes_findings_remain_unapproved(self) -> None:
        """Both text reports count every finding, including Qt names."""
        output = "scratchpad_editor.py:1: unused method 'eventFilter'"
        for analyzer in (ANALYZERS[6], ANALYZERS[8]):
            with self.subTest(tool=analyzer.name):
                self.assertEqual(report_counts(analyzer, output, 1), (1, 0))
                self.assertEqual(report_counts(analyzer, "", 1), (0, 0))


class QualityExecutionTests(unittest.TestCase):
    """Verify bounded execution and continuation after child failures."""

    # Simulate launch and decoding failures to verify subsequent subprocess
    # calls still occur.
    def test_execution_failure_still_runs_other_analyzers(self) -> None:
        """A launch or decoding failure never skips subsequent tools."""
        reports = [
            ProcessResult((entry.name,), 0, output, "")
            for entry, output in zip(ANALYZERS, valid_reports([]), strict=True)
        ]
        for failure in (
            OSError("Cannot launch analyzer"),
            UnicodeError("Cannot decode output"),
        ):
            with (
                self.subTest(error=failure),
                patch(
                    "scratchpad_quality.run_python_module",
                    side_effect=[failure, *reports[1:]],
                ) as runner,
                redirect_stdout(io.StringIO()) as out,
                redirect_stderr(io.StringIO()) as err,
            ):
                self.assertEqual(main().exit_code, 1)
                self.assertEqual(runner.call_count, len(ANALYZERS))
                self.assertIn("execution failure", out.getvalue())
                self.assertIn(str(failure), err.getvalue())

    # A timeout is failed execution, never a clean report or an early exit.
    def test_analyzer_timeout_preserves_evidence_and_continues(self) -> None:
        """All nine tools get a deadline and the timeout fails the gate."""
        reports = [
            ProcessResult((entry.name,), 0, output, "")
            for entry, output in zip(ANALYZERS, valid_reports([]), strict=True)
        ]
        failure = ProcessTimeout(
            ["python", "-I", "-m", ANALYZERS[0].name],
            ANALYZER_TIMEOUT_SECONDS,
            output=b"partial stdout",
            stderr=b"partial stderr",
        )
        with (
            patch(
                "scratchpad_quality.run_python_module",
                side_effect=[failure, *reports[1:]],
            ) as runner,
            redirect_stdout(io.StringIO()) as out,
            redirect_stderr(io.StringIO()) as err,
        ):
            result = main()
            self.assertEqual(result.exit_code, 1)
            self.assertEqual(
                result.outcomes,
                tuple((entry.name, i != 0)
                      for i, entry in enumerate(ANALYZERS)),
            )
            self.assertEqual(runner.call_count, len(ANALYZERS))
            for call in runner.call_args_list:
                self.assertEqual(
                    call.kwargs["timeout"], ANALYZER_TIMEOUT_SECONDS
                )
            self.assertIn("execution timeout", out.getvalue())
            self.assertIn("Partial stdout: b'partial stdout'", out.getvalue())
            self.assertIn("Partial stderr: b'partial stderr'", err.getvalue())
            self.assertEqual(out.getvalue().count("Raw:"), len(ANALYZERS) - 1)
