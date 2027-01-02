# Radon coverage verification against actual source and malformed reports.
"""Exercise independent AST inventories and pinned CLI report evidence."""

import ast
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent
from typing import cast
from unittest.mock import patch

import deal
from deal.introspection import Ensure

from scratchpad_process import ProcessResult, run_python_module
from scratchpad_quality import ANALYZERS, run_analyzer
from scratchpad_radon import (
    RadonBlock,
    RadonEvidence,
    SourceBlock,
    radon_evidence,
    radon_report_blocks,
    radon_source_blocks,
)
from scratchpad_report_values import ReportObject, ReportRecords, report_value
from tests.test_contracts import introspection_api, validate_result

SOURCE = dedent("""\
    def outer():
        def inner():
            pass
        return inner
    if True:
        async def conditional():
            pass
    class Container:
        def method(self):
            pass
        if True:
            def conditional_method(self):
                pass
        class Inner:
            def hidden(self):
                pass
    """)
EXPECTED = tuple(sorted((
    SourceBlock("function", "outer", 1, 0),
    SourceBlock("function", "conditional", 6, 4),
    SourceBlock("class", "Container", 8, 0),
    SourceBlock("method", "method", 9, 4),
    SourceBlock("method", "conditional_method", 12, 8),
)))


# Build raw CLI-shaped measurements independently of the source verifier.
def sample_report(score: int = 1, rank: str = "A") -> dict[str, object]:
    """A complete synthetic report with a chosen complexity and grade."""
    return {
        "sample.py": [
            {
                "name": b.name, "type": b.kind,
                "lineno": b.line, "col_offset": b.column,
                "complexity": score, "rank": rank,
            }
            for b in EXPECTED
        ]
    }


class RadonScopeTests(unittest.TestCase):
    """A clean report must cover every applicable outer declaration."""

    # Confirm conditional declarations and nested-scope exclusions.
    def test_ast_inventory(self) -> None:
        """Module functions and class methods are observed independently."""
        self.assertEqual(radon_source_blocks(ast.parse(SOURCE)), EXPECTED)
        self.assertEqual(radon_source_blocks(ast.parse("pass\n")), ())

    # Verify the real pinned tool rather than only synthetic JSON.
    def test_live_cli_and_conditional_source(self) -> None:
        """The CLI and independent inventory agree for outer blocks."""
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            _ = (root / "sample.py").write_text(SOURCE, encoding="utf-8")
            _ = (root / "empty.py").write_text("pass\n", encoding="utf-8")
            receipt = run_python_module(
                "radon", ("cc", "-s", "-j", "sample.py", "empty.py"), root,
                timeout=30,
            )
            self.assertEqual(receipt.returncode, 0, receipt.stderr)
            evidence = radon_evidence(
                report_value(
                    cast(object, json.loads(receipt.stdout)), ReportObject
                ),
                {"sample.py": EXPECTED, "empty.py": ()},
            )
            self.assertEqual(evidence.paths, ("sample.py",))
            self.assertEqual(len(evidence.blocks), len(EXPECTED))

    # Radon omits files with no outer blocks, not files with declarations.
    def test_empty_nonempty_and_substituted_scope(self) -> None:
        """Reject omissions, extra files and normalized path aliases."""
        self.assertEqual(
            radon_evidence({}, {"empty.py": ()}),
            RadonEvidence((), (), 0),
        )
        expected = {"sample.py": EXPECTED, "empty.py": ()}
        malformed: tuple[dict[str, object], ...] = (
            {},
            {"other.py": sample_report()["sample.py"]},
            {**sample_report(), "empty.py": []},
            {**sample_report(), "./sample.py": sample_report()["sample.py"]},
        )
        for payload in malformed:
            with (
                self.subTest(payload=payload),
                self.assertRaisesRegex(ValueError, "exact requested files"),
            ):
                _ = radon_evidence(payload, expected)

    # Keep exact identities and multiplicities, not just record counts.
    def test_missing_duplicate_and_substituted_declarations(self) -> None:
        """Reject renamed methods, altered positions and duplicated records."""
        for field, replacement in (
            ("name", "different"), ("lineno", 99), ("col_offset", 99),
            ("type", "method"), ("omit", None), ("duplicate", None),
        ):
            payload = sample_report()
            rows = report_value(payload["sample.py"], ReportRecords)
            if field == "omit":
                _ = rows.pop()
            elif field == "duplicate":
                rows[-1] = dict(rows[0])
            else:
                rows[0][field] = replacement
            with (
                self.subTest(field=field),
                self.assertRaisesRegex(
                    ValueError, "exact source declarations"
                ),
            ):
                _ = radon_evidence(payload, {"sample.py": EXPECTED})

    # Exact grade boundaries reject misclassified scores within C-F or A-B.
    def test_grade_intervals(self) -> None:
        """Check both ends of each interval and reject invalid labels."""
        for score, grade in (
            (1, "A"), (5, "A"), (6, "B"), (10, "B"), (11, "C"),
            (20, "C"), (21, "D"), (30, "D"), (31, "E"), (40, "E"),
            (41, "F"), (100, "F"),
        ):
            evidence = radon_evidence(
                sample_report(score, grade), {"sample.py": EXPECTED}
            )
            self.assertEqual(evidence.findings, len(EXPECTED) * (score > 10))
        for score, grade in ((0, "A"), (5, "B"), (20, "D"), (40, "F")):
            with (
                self.subTest(score=score, grade=grade),
                self.assertRaisesRegex(ValueError, "exact grade"),
            ):
                _ = radon_report_blocks(sample_report(score, grade))

    # The gate must use the independently parsed actual source file.
    def test_gate_rejects_equal_count_forgery(self) -> None:
        """A complete-looking report with a renamed block fails the gate."""
        analyzer = next(a for a in ANALYZERS if a.name == "radon")
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            _ = (root / "sample.py").write_text(SOURCE, encoding="utf-8")
            payload = sample_report()
            for forged in (False, True):
                if forged:
                    report_value(payload["sample.py"], ReportRecords)[0][
                        "name"
                    ] = "foreign"
                receipt = ProcessResult((), 0, json.dumps(payload), "")
                with (
                    patch("scratchpad_quality.ROOT", root),
                    patch("scratchpad_quality.run_python_module",
                          return_value=receipt),
                    redirect_stdout(io.StringIO()),
                    redirect_stderr(io.StringIO()),
                ):
                    self.assertEqual(
                        run_analyzer(analyzer, ["sample.py"], None), not forged
                    )

    # Test independent source inventory postconditions with false observations.
    def test_source_inventory_negative_witnesses(self) -> None:
        """A correct source cannot lose a direct definition or gain a fake."""
        tree = ast.parse(SOURCE)
        checks = {
            c.message: c for c in introspection_api.get_contracts(
                radon_source_blocks
            ) if isinstance(c, Ensure)
        }
        cases = (
            ("Radon covers direct module functions",
             tuple(b for b in EXPECTED if b.name != "outer")),
            ("Radon covers direct module classes",
             tuple(b for b in EXPECTED if b.name != "Container")),
            ("Radon covers direct class methods",
             tuple(b for b in EXPECTED if b.name != "method")),
            ("Radon identities backed by source",
             (*EXPECTED, SourceBlock("function", "fake", 99, 0))),
            ("Radon excludes function-local declarations",
             (*EXPECTED, SourceBlock("function", "inner", 2, 4))),
            ("Radon source positions unique", (*EXPECTED, EXPECTED[0])),
        )
        for label, bad in cases:
            with self.subTest(label=label), self.assertRaises(
                deal.PostContractError
            ):
                validate_result(checks[label], (tree,), bad)

    # Challenge the exact observed fields and the grade-check independently.
    def test_record_negative_witnesses(self) -> None:
        """A fabricated score or coordinate violates its own contract."""
        payload = sample_report()
        blocks = radon_report_blocks(payload)
        first = blocks[0]
        checks = {
            c.message: c for c in introspection_api.get_contracts(
                radon_report_blocks
            ) if isinstance(c, Ensure)
        }
        cases = (
            ("Radon record observed score", first._replace(complexity=2)),
            ("Radon record observed grade", first._replace(grade="B")),
            ("Radon record exact grade", first._replace(grade="B")),
            ("Radon record observed path", first._replace(path="other.py")),
            ("Radon record observed name", first._replace(
                identity=first.identity._replace(name="different")
            )),
            ("Radon record observed line", first._replace(
                identity=first.identity._replace(line=99)
            )),
            ("Radon record observed column", first._replace(
                identity=first.identity._replace(column=99)
            )),
        )
        for label, bad in cases:
            with self.subTest(label=label), self.assertRaises(
                deal.PostContractError
            ):
                validate_result(checks[label], (payload,), (bad, *blocks[1:]))

    # Verify the aggregate receipt using deliberately inconsistent evidence.
    def test_evidence_negative_witnesses(self) -> None:
        """Miscounts and substituted identity receipts are not accepted."""
        payload, expected = sample_report(11, "C"), {"sample.py": EXPECTED}
        result = radon_evidence(payload, expected)
        first = result.blocks[0]
        forged = RadonBlock(
            first.path, first.identity._replace(line=99),
            first.complexity, first.grade,
        )
        checks = {
            c.message: c for c in introspection_api.get_contracts(
                radon_evidence
            ) if isinstance(c, Ensure)
        }
        for label, bad in (
            ("Radon exact block inventory",
             result._replace(blocks=(forged, *result.blocks[1:]))),
            ("Radon exact file coverage",
             result._replace(paths=("other.py",))),
            ("Radon numerical review count", result._replace(findings=0)),
            ("Radon grade review count", result._replace(findings=0)),
        ):
            with self.subTest(label=label), self.assertRaises(
                deal.PostContractError
            ):
                validate_result(checks[label], (payload, expected), bad)
