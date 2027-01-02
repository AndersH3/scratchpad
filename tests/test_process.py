# Verify the shared shell-free Python process boundary and its Deal contracts.
"""Exercise the process receipt and challenge each input/output predicate."""

import json
import os
import sys
import unittest
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent
from types import SimpleNamespace
from typing import cast
from unittest.mock import patch

import deal
from deal.introspection import Ensure

from scratchpad_process import (
    DEVELOPMENT_MODULES,
    ProcessResult,
    ProcessTimeout,
    run_python_module,
)
from scratchpad_quality import ANALYZERS, report_counts
from tests.test_contracts import introspection_api, validate_result

ROOT = Path(__file__).resolve().parents[1]


class ProcessTests(unittest.TestCase):
    """Protect exact argv, output capture and the trusted module roster."""

    # The launcher must cover all nine analyzers and only the startup test.
    def test_module_roster_matches_gate_and_startup(self) -> None:
        """Detect accidental module additions or omissions."""
        self.assertEqual(
            DEVELOPMENT_MODULES,
            {entry.name for entry in ANALYZERS} | {"tests.test_startup"},
        )

    # Verify the actual subprocess invocation and receipt, including a
    # filename with spaces and punctuation, without invoking a shell.
    def test_exact_arguments_and_independent_outputs(self) -> None:
        """Keep CLI arguments, environment, timeout and errors independent."""
        args = ("check", "source file;name.py")
        argv = (sys.executable, "-I", "-m", "ruff", *args)
        env = {"QT_QPA_PLATFORM": "offscreen"}
        child = SimpleNamespace(
            args=list(argv), returncode=3, stdout="out", stderr="err"
        )
        with patch(
            "scratchpad_process.subprocess.run", return_value=child
        ) as run:
            result = run_python_module("ruff", args, ROOT, env, 30)
            run.assert_called_once_with(
                list(argv), cwd=ROOT, env=env, timeout=30,
                capture_output=True, text=True, check=False, shell=False,
            )
        self.assertEqual(result, ProcessResult(argv, 3, "out", "err"))

    # Exercise a real installed analyzer against an adversarial same-named
    # source module in both the working directory and PYTHONPATH.
    def test_analyzer_cannot_import_shadow_module(self) -> None:
        """Isolated Python must prefer the actual installed analyzer."""
        with TemporaryDirectory() as directory:
            root = Path(directory)
            shadow = root / "ruff.py"
            _ = shadow.write_text(
                'raise RuntimeError("shadow module executed")\n',
                encoding="utf-8",
            )
            env = {**os.environ, "PYTHONPATH": str(root)}
            result = run_python_module("ruff", ("--version",), root, env, 30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("ruff ", result.stdout)
            self.assertNotIn("shadow module executed", result.stderr)

    # The allowlist is executable policy, independent of optional contracts.
    def test_unwrapped_launcher_rejects_foreign_module(self) -> None:
        """A disabled Deal runtime cannot permit arbitrary module selection."""
        invoke = introspection_api.unwrap(run_python_module)
        with (
            patch("scratchpad_process.subprocess.run") as run,
            self.assertRaisesRegex(
                ValueError, "Unsupported development module"
            ),
        ):
            _ = invoke("foreign", (), ROOT)
        run.assert_not_called()

    # Reject a missing or relative interpreter independently of Deal.
    def test_unwrapped_launcher_rejects_relative_executable(self) -> None:
        """Do not search PATH or the child directory for an interpreter."""
        invoke = introspection_api.unwrap(run_python_module)
        for executable in ("", "python"):
            with (
                self.subTest(executable=executable),
                patch("scratchpad_process.sys.executable", executable),
                patch("scratchpad_process.subprocess.run") as run,
                self.assertRaisesRegex(OSError, "absolute path"),
            ):
                _ = invoke("ruff", (), ROOT)
            run.assert_not_called()

    # Exercise a real child with an incomplete report and a bounded lifetime.
    def test_real_child_timeout_preserves_partial_output(self) -> None:
        """Propagate timeout evidence instead of returning a normal receipt."""
        with TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "tests"
            package.mkdir()
            _ = (package / "__init__.py").write_text("", encoding="utf-8")
            _ = (package / "test_startup.py").write_text(
                dedent("""\
                    import sys
                    import time
                    print('partial out', flush=True)
                    print('partial err', file=sys.stderr, flush=True)
                    time.sleep(60)
                    """),
                encoding="utf-8",
            )
            with self.assertRaises(ProcessTimeout) as captured:
                _ = run_python_module(
                    "tests.test_startup", (), root, timeout=3
                )
            self.assertEqual(captured.exception.timeout, 3)
            self.assertIn(b"partial out", captured.exception.stdout or b"")
            self.assertIn(b"partial err", captured.exception.stderr or b"")

    # Bandit's quiet mode must retain complete clean and nonempty JSON.
    def test_bandit_quiet_keeps_reports_and_exit_status(self) -> None:
        """The progress-output option must not suppress security findings."""
        analyzer = next(tool for tool in ANALYZERS if tool.name == "bandit")
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "sample.py"
            for code, expected in (("pass\n", 0), ("import subprocess\n", 1)):
                _ = source.write_text(code, encoding="utf-8")
                original = run_python_module(
                    "bandit", ("-f", "json", source.name), root, timeout=30
                )
                quiet = run_python_module(
                    "bandit", (*analyzer.args, source.name), root, timeout=30
                )
                self.assertEqual(quiet.returncode, original.returncode)
                self.assertEqual(quiet.returncode, expected)
                self.assertEqual(
                    report_counts(analyzer, quiet.stdout, None), (expected, 0)
                )
                original_report = cast(dict[str, object], json.loads(
                    original.stdout
                ))
                quiet_report = cast(
                    dict[str, object], json.loads(quiet.stdout)
                )
                _ = original_report.pop("generated_at")
                _ = quiet_report.pop("generated_at")
                self.assertEqual(original_report, quiet_report)

    # Each malformed argument is rejected at the Deal boundary before the
    # process implementation can be called.
    def test_each_input_contract_rejects_invalid_arguments(self) -> None:
        """Independently challenge all twelve invocation preconditions."""
        invoke = cast(Callable[..., ProcessResult], run_python_module)
        cases: tuple[tuple[str, tuple[object, ...]], ...] = (
            ("known development module", ("foreign", (), ROOT, None, None)),
            ("immutable argument vector", ("ruff", [], ROOT, None, None)),
            ("arguments are text", ("ruff", (1,), ROOT, None, None)),
            ("arguments contain no NUL",
             ("ruff", ("\x00",), ROOT, None, None)),
            ("concrete working directory", ("ruff", (), ".", None, None)),
            ("absolute working directory",
             ("ruff", (), Path("."), None, None)),
            ("environment mapping or inherited", ("ruff", (), ROOT, [], None)),
            ("environment names are text", ("ruff", (), ROOT, {1: "v"}, None)),
            ("environment values are text",
             ("ruff", (), ROOT, {"k": 1}, None)),
            ("environment names contain no NUL",
             ("ruff", (), ROOT, {"\x00": "v"}, None)),
            ("environment values contain no NUL",
             ("ruff", (), ROOT, {"k": "\x00"}, None)),
            ("positive whole-second timeout", ("ruff", (), ROOT, None, True)),
        )
        with patch("scratchpad_process.subprocess.run") as run:
            for message, args in cases:
                with (
                    self.subTest(message=message),
                    self.assertRaisesRegex(deal.PreContractError, message),
                ):
                    _ = invoke(*args)
            run.assert_not_called()

    # Supply deliberately false receipts to every output postcondition
    # without starting a child that could actually return malformed evidence.
    def test_every_output_contract_rejects_false_receipt(self) -> None:
        """Challenge argv, native status, stdout and stderr independently."""
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(run_python_module)
            if isinstance(item, Ensure)
        }
        args = ("ruff", ("check",), ROOT, None, None)
        argv = (sys.executable, "-I", "-m", "ruff", "check")
        result = ProcessResult(argv, 0, "", "")
        for name, incorrect in (
            ("exact executed argv", result._replace(argv=("other",))),
            ("native integer status", result._replace(returncode=True)),
            ("captured standard output",
             result._replace(stdout=cast(str, cast(object, 1)))),
            ("captured standard error",
             result._replace(stderr=cast(str, cast(object, 1)))),
        ):
            with (
                self.subTest(name=name),
                self.assertRaises(deal.PostContractError),
            ):
                validate_result(checks[name], args, incorrect)
