# Direct exercises for the previously exempt validation and report functions.
"""Check newly contracted functions independently of outer Deal validators."""

import unittest
from collections.abc import Callable
from typing import cast

import deal
from deal.introspection import Ensure

from scratchpad_geometry import TypingPlan
from scratchpad_geometry_contracts import (
    carets_in_document,
    contains_inputs,
    disjoint,
    middle_segments,
    no_fabricated_coverage,
)
from scratchpad_native_contracts import (
    application_exists,
    application_thread,
    utf8,
    within,
)
from scratchpad_reports import report_count, report_object
from scratchpad_specifications import (
    active,
    content_lines,
    exact_int,
    first_body,
    integers,
    last_body,
    middle_bodies,
    pairs,
    separate,
)
from tests.test_contract_scope import runtime_callable
from tests.test_contracts import introspection_api, validate_result
from tests.widget_fixture import WidgetTestCase


class SpecificationTests(unittest.TestCase):
    """Run the new contracts as independent runtime boundaries."""

    # Exercise the whole normalization specification, including failures.
    def test_byte_specifications(self) -> None:
        """Verify retained lines, indentation, blank lines and byte types."""
        data = b" \r\n a \r\n  b \r\n c\t\r\n\t"
        self.assertEqual(content_lines(data), [b" a ", b"  b ", b" c\t"])
        self.assertEqual(content_lines(b"\t\r\n "), [])
        self.assertTrue(first_body(data, b"a\n  b\n c"))
        self.assertFalse(first_body(data, b"z\n  b\n c"))
        self.assertTrue(last_body(data, b"a\n  b\n c"))
        self.assertFalse(last_body(data, b"a\n  b\nc"))
        self.assertTrue(middle_bodies(data, b"a\n  b\n c"))
        self.assertFalse(middle_bodies(data, b"a\nb\n c"))
        self.assertTrue(utf8("Åβ".encode()))
        self.assertFalse(utf8(b"\xff"))

    # Direct interval checks distinguish carets, direction and malformed data.
    def test_range_specifications(self) -> None:
        """Challenge pair shape, integer type and candidate geometry."""
        self.assertTrue(pairs(iter([(0, 1), (2, 3)])))
        self.assertFalse(pairs([(1, 2, 3)]))
        self.assertTrue(exact_int(1))
        self.assertFalse(exact_int(True))
        self.assertTrue(integers([(1, 2)]))
        self.assertFalse(integers([(True, 2)]))
        self.assertTrue(separate([(0, 1), (2, 3)]))
        self.assertFalse(separate([(0, 1), (1, 2)]))
        self.assertEqual(active([(4, 2), (0, 0)], False), [(2, 4)])
        self.assertTrue(contains_inputs([(3, 1)], False, [(0, 4)]))
        self.assertFalse(contains_inputs([(3, 1)], False, [(0, 2)]))
        self.assertTrue(no_fabricated_coverage(
            [(0, 2), (1, 3)], False, [(0, 3)]
        ))
        self.assertFalse(no_fabricated_coverage(
            [(0, 1), (2, 3)], False, [(0, 3)]
        ))
        self.assertTrue(disjoint([(0, 1)], [(1, 2)]))
        self.assertFalse(disjoint([(0, 2)], [(1, 3)]))
        self.assertTrue(within([(3, 1)], 3))
        self.assertFalse(within([(3, 1)], 3, ordered=True))
        self.assertFalse(within([(0, 4)], 3))
        self.assertFalse(within([(False, 2)], 3))
        self.assertTrue(carets_in_document(
            [(1, 2)], 2, 4, TypingPlan([(5, 5)], 5)
        ))
        self.assertFalse(carets_in_document(
            [(1, 2)], 2, 4, TypingPlan([(6, 6)], 5)
        ))
        self.assertTrue(middle_segments(
            b"abcdef", [(0, 1), (2, 3), (4, 5)], b"ace"
        ))
        self.assertFalse(middle_segments(
            b"abcdef", [(0, 1), (2, 3), (4, 5)], b"axe"
        ))

    # Invalid direct calls should raise Deal errors rather than silently run.
    def test_new_preconditions_reject_invalid_calls(self) -> None:
        """Test the real decorated boundaries with invalid input types."""
        cases = (
            (content_lines, ("not bytes",)),
            (contains_inputs, ([(1, 2)], False, [(3, 2)])),
            (within, ([(1, 2)], -1)),
            (disjoint, ([(0, 2), (1, 3)], [(4, 5)])),
        )
        for function, args in cases:
            with self.subTest(function=function.__name__):
                call = cast(Callable[..., object], function)
                with self.assertRaises(deal.PreContractError):
                    _ = call(*args)

    # Challenge actual runtime postconditions with intentionally wrong values.
    def test_new_postconditions_reject_false_results(self) -> None:
        """Demonstrate that the new geometry and decoder checks can fail."""
        cases = (
            (utf8, (b"ABC",), False, "ascii is always decodable utf-8"),
            (exact_int, (True,), True,
             "reject every noninteger type including bool"),
            (contains_inputs, ([(0, 3)], False, [(0, 1)]), True,
             "a positive answer covers each retained source"),
            (disjoint, ([(0, 2)], [(1, 3)]), True,
             "a positive answer excludes pairwise overlap"),
        )
        for function, args, result, message in cases:
            with self.subTest(message=message):
                matches = [
                    contract for contract in introspection_api.get_contracts(
                        cast(Callable[..., object], function)
                    )
                    if isinstance(contract, Ensure)
                    and contract.message == message
                ]
                self.assertEqual(len(matches), 1)
                with self.assertRaises(deal.PostContractError):
                    validate_result(matches[0], args, result)

    # Exercise the two report narrowing boundaries without a subprocess.
    def test_report_narrowing(self) -> None:
        """Preserve valid objects and reject malformed diagnostic counts."""
        value: dict[str, object] = {"messages": []}
        self.assertIs(report_object(value), value)
        with self.assertRaises(TypeError):
            _ = report_object([])
        self.assertEqual(report_count(2), 2)
        for bad in (False, -1, "2"):
            with self.assertRaises(ValueError):
                _ = report_count(bad)
        route = runtime_callable("scratchpad_keys._valid_route")
        self.assertTrue(route(("ignore", None)))
        self.assertFalse(route(("unknown", None)))
        self.assertFalse(route(("text",)))


class NativeSpecificationTests(WidgetTestCase):
    """Run native read-only validators on a real Qt application thread."""

    # Directly exercise the window validators on both tab modes.
    def test_native_specifications(self) -> None:
        """Validate native thread, controls and independently selected tabs."""
        self.assertTrue(application_exists())
        self.assertTrue(application_thread())
        modes = runtime_callable("scratchpad_window_contracts._tab_modes")
        selected = runtime_callable(
            "scratchpad_window_contracts._selection_buttons_match"
        )
        self.assertTrue(modes(self.window, True))
        self.assertFalse(modes(self.window, False))
        self.assertTrue(selected(self.window))
        self.window.set_shortcuts_enabled(False)
        self.assertTrue(modes(self.window, False))
        self.assertTrue(selected(self.window))
