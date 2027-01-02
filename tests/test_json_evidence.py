# Verify that JSON duplicate members cannot erase analyzer diagnostics.
"""Exercise the shared decoder hook and the live quality-gate boundary."""

import io
import json
import unittest
from collections.abc import Callable
from contextlib import redirect_stderr, redirect_stdout
from typing import cast
from unittest.mock import patch

import deal
from deal.introspection import Ensure, Reason

from scratchpad_json import unique_json_object
from scratchpad_process import ProcessResult
from scratchpad_quality import ANALYZERS, main, report_counts, run_analyzer
from tests.test_contracts import introspection_api, validate_result
from tests.test_quality import pylint_callback, valid_reports


class JsonMemberTests(unittest.TestCase):
    """Retain unique decoded members; reject ambiguity at every depth."""

    # Check dictionary type, insertion order and original nested objects.
    def test_unique_members_are_preserved(self) -> None:
        """A successful hook must not sort or copy the decoded members."""
        nested: list[object] = [None, False, 1, 1.5, {"x": "å"}]
        pairs: list[tuple[str, object]] = [("z", nested), ("a", {})]
        result = unique_json_object(pairs)
        self.assertIs(type(result), dict)
        self.assertEqual(list(result), ["z", "a"])
        self.assertIs(result["z"], nested)
        self.assertIs(result["a"], pairs[1][1])
        self.assertEqual(unique_json_object([]), {})
        self.assertEqual(pairs, [("z", nested), ("a", {})])

    # Reject repeated names even if both values are identical.
    def test_duplicate_member_names(self) -> None:
        """Neither identical nor contradictory values excuse repetition."""
        for second in (1, 2, None):
            with self.subTest(second=second), self.assertRaisesRegex(
                ValueError, "Duplicate JSON object member"
            ):
                _ = unique_json_object([("x", 1), ("x", second)])
        # The behavior is enforced by the body even without Deal.
        with self.assertRaisesRegex(ValueError, "Duplicate JSON object"):
            _ = introspection_api.unwrap(unique_json_object)(
                [("x", 1), ("x", 2)]
            )

    # Exercise different root shapes, nested arrays and escaped names.
    def test_duplicate_names_at_any_depth(self) -> None:
        """The JSON decoder invokes the hook for every nested object."""
        for source in (
            '{"x":1,"x":2}',
            '[{"x":1,"x":1}]',
            '{"outer":[{"inner":{"x":1,"x":2}}]}',
            r'{"x":1,"\u0078":2}',
            r'{"\u0061":1,"a":2}',
            '{"":true,"":false}',
        ):
            with self.subTest(source=source), self.assertRaisesRegex(
                ValueError, "Duplicate JSON object member"
            ):
                _ = cast(object, json.loads(
                    source, object_pairs_hook=unique_json_object
                ))

    # Separate objects may reuse names; Unicode normalization is not implied.
    def test_distinct_names_and_objects_remain_valid(self) -> None:
        """Reject only identical decoded names within the same object."""
        source = r'[{"x":1},{"x":2},{"\u00e9":1,"e\u0301":2}]'
        self.assertEqual(
            json.loads(source, object_pairs_hook=unique_json_object),
            json.loads(source),
        )

    # Every contracted input shape has an independent malformed witness.
    def test_member_precondition_witnesses(self) -> None:
        """Check the actual Deal preconditions, not just decoder behavior."""
        cases: tuple[tuple[str, object], ...] = (
            ("ordered member list", (("x", 1),)),
            ("tuple members", [["x", 1]]),
            ("name and value pair", [("x",)]),
            ("textual member names", [(1, 2)]),
            ("JSON member value domain", [("x", object())]),
        )
        for label, bad in cases:
            with self.subTest(label=label), self.assertRaisesRegex(
                deal.PreContractError, label
            ):
                _ = unique_json_object(cast(list[tuple[str, object]], bad))

    # Challenge each postcondition with a deliberately false reconstruction.
    def test_member_postcondition_witnesses(self) -> None:
        """The direct contract predicates reject corrupted object evidence."""
        nested: list[object] = [1]
        pairs: list[tuple[str, object]] = [("z", nested), ("a", 2)]
        checks = {
            check.message: check
            for check in introspection_api.get_contracts(unique_json_object)
            if isinstance(check, Ensure)
        }
        cases: tuple[tuple[str, object, object], ...] = (
            ("plain JSON object", pairs, [("z", nested), ("a", 2)]),
            ("exact member count", pairs, {"z": nested}),
            ("every source member retained", pairs, {"z": nested, "b": 2}),
            ("no fabricated member", pairs, {"z": nested, "a": 2, "b": 3}),
            ("source member order", pairs, {"a": 2, "z": nested}),
            ("original member values", pairs, {"z": [1], "a": 2}),
            ("unique source names", [("z", 1), ("z", 2)], {"z": 2}),
        )
        for label, source, bad in cases:
            with self.subTest(label=label), self.assertRaises(
                deal.PostContractError
            ):
                validate_result(checks[label], (source,), bad)

    # The documented exception must not be raised for unique member names.
    def test_duplicate_exception_reason(self) -> None:
        """The actual Deal exception reason discriminates unique names."""
        reasons = [
            cast(Callable[..., None], check.validate)
            for check in introspection_api.get_contracts(unique_json_object)
            if isinstance(check, Reason)
        ]
        self.assertEqual(len(reasons), 1)
        reasons[0]([("x", 1), ("x", 2)])
        with self.assertRaises(deal.ReasonContractError):
            reasons[0]([("x", 1), ("y", 2)])

    # Reproduce duplicate diagnostics using the real report gate and exit 16.
    def test_approved_pylint_cannot_hide_duplicate_messages(self) -> None:
        """A last-wins report previously masked an unapproved diagnostic."""
        valid = valid_reports([pylint_callback(827)])[0]
        duplicate = (
            '{"messages":[{"type":"error","message":"hidden"}],'
            + valid[1:]
        )
        for output, expected in ((valid, True), (duplicate, False)):
            with (
                self.subTest(expected=expected),
                patch("scratchpad_quality.run_python_module",
                      return_value=ProcessResult((), 16, output, "")),
                redirect_stdout(io.StringIO()) as out,
                redirect_stderr(io.StringIO()) as err,
            ):
                self.assertEqual(run_analyzer(
                    ANALYZERS[0], ["scratchpad_editor.py"], 827
                ), expected)
                self.assertIn(output, out.getvalue())
                if not expected:
                    self.assertIn("Duplicate JSON object member",
                                  err.getvalue())
                    self.assertNotIn("Raw: 1; approved: 1", out.getvalue())

    # Reject even ambiguous metadata, not just the primary diagnostics key.
    def test_every_json_analyzer_rejects_duplicates(self) -> None:
        """All six structured formats pass through the same decoder hook."""
        reports = valid_reports([])
        for analyzer, source in zip(ANALYZERS, reports, strict=True):
            if analyzer.name in ("flake8", "vulture", "pyflakes"):
                continue
            if source.startswith("["):
                output = '[{"extra":{"x":1,"x":2}}]'
            else:
                output = '{"extra":{"x":1,"x":2},' + source[1:]
            with (
                self.subTest(analyzer=analyzer.name),
                self.assertRaisesRegex(ValueError, "Duplicate JSON object"),
            ):
                _ = report_counts(analyzer, output, None)

    # Prove that a rejected structured report does not short-circuit the gate.
    def test_duplicate_report_does_not_skip_later_tools(self) -> None:
        """Preserve the raw report, reject it and execute all nine tools."""
        reports = list(valid_reports([]))
        reports[0] = '{"messages":[{"type":"error"}],' + reports[0][1:]
        receipts = [
            ProcessResult((), 0, source, "") for source in reports
        ]
        with (
            patch("scratchpad_quality.run_python_module",
                  side_effect=receipts) as runner,
            redirect_stdout(io.StringIO()) as out,
            redirect_stderr(io.StringIO()) as err,
        ):
            result = main()
        self.assertEqual(result.exit_code, 1)
        self.assertEqual(result.outcomes, tuple(
            (analyzer.name, index != 0)
            for index, analyzer in enumerate(ANALYZERS)
        ))
        self.assertEqual(runner.call_count, len(ANALYZERS))
        self.assertIn(reports[0], out.getvalue())
        self.assertIn("Duplicate JSON object member", err.getvalue())
