# Direct exercises for the previously exempt validation and report functions.
"""Check newly contracted functions independently of outer Deal validators."""

import unittest
from collections.abc import Callable
from typing import cast

import deal
from deal.introspection import Ensure

from scratchpad import S
from scratchpad_geometry import TypingPlan
from scratchpad_geometry_contracts import (
    carets_in_document,
    contains_inputs,
    disjoint,
    middle_segments,
    no_fabricated_coverage,
)
from scratchpad_key_helpers import NATIVE_COMMANDS, SHORTCUTS
from scratchpad_native_contracts import (
    utf8,
    within,
)
from scratchpad_reports import report_count, report_object
from scratchpad_route_contracts import validate_route
from scratchpad_specifications import (
    active,
    body_matches,
    content_lines,
    integers,
    pairs,
    separate,
)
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
        self.assertTrue(body_matches(data, b"a\n  b\n c", "first"))
        self.assertFalse(body_matches(data, b"z\n  b\n c", "first"))
        self.assertTrue(body_matches(data, b"a\n  b\n c", "last"))
        self.assertFalse(body_matches(data, b"a\n  b\nc", "last"))
        self.assertTrue(body_matches(data, b"a\n  b\n c", "middle"))
        self.assertFalse(body_matches(data, b"a\nb\n c", "middle"))
        self.assertTrue(utf8("Åβ".encode()))
        self.assertFalse(utf8(b"\xff"))

    # Direct interval checks distinguish carets, direction and malformed data.
    def test_range_specifications(self) -> None:
        """Challenge pair shape, integer type and candidate geometry."""
        self.assertTrue(pairs(iter([(0, 1), (2, 3)])))
        self.assertFalse(pairs([(1, 2, 3)]))
        self.assertTrue(integers([(1, 2)]))
        self.assertFalse(integers([(True, 2)]))
        self.assertTrue(separate([(0, 1), (2, 3)]))
        self.assertFalse(separate([(0, 1), (1, 2)]))
        self.assertEqual(active([(4, 2), (0, 0)], False), [(2, 4)])
        self.assertTrue(contains_inputs([(3, 1)], False, [(0, 4)]))
        self.assertFalse(contains_inputs([(3, 1)], False, [(0, 2)]))
        self.assertTrue(
            no_fabricated_coverage([(0, 2), (1, 3)], False, [(0, 3)])
        )
        self.assertFalse(
            no_fabricated_coverage([(0, 1), (2, 3)], False, [(0, 3)])
        )
        self.assertTrue(disjoint([(0, 1)], [(1, 2)]))
        self.assertFalse(disjoint([(0, 2)], [(1, 3)]))
        self.assertTrue(within([(3, 1)], 3))
        self.assertFalse(within([(3, 1)], 3, ordered=True))
        self.assertFalse(within([(0, 4)], 3))
        self.assertFalse(within([(False, 2)], 3))
        self.assertTrue(
            carets_in_document([(1, 2)], 2, 4, TypingPlan([(5, 5)], 5))
        )
        self.assertFalse(
            carets_in_document([(1, 2)], 2, 4, TypingPlan([(6, 6)], 5))
        )
        self.assertTrue(
            middle_segments(b"abcdef", [(0, 1), (2, 3), (4, 5)], b"ace")
        )
        self.assertFalse(
            middle_segments(b"abcdef", [(0, 1), (2, 3), (4, 5)], b"axe")
        )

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
            (
                active, ([(4, 2), (0, 0)], True), [(1, 4), (0, 0)],
                "ordered lower endpoints preserved",
            ),
            (
                active, ([(4, 2), (0, 0)], True), [(2, 5), (0, 0)],
                "ordered upper endpoints preserved",
            ),
            (
                integers,
                ([(True, 2)],),
                True,
                "a malformed numeric coordinate must fail",
            ),
            (
                contains_inputs,
                ([(0, 3)], False, [(0, 1)]),
                True,
                "a positive answer covers each retained source",
            ),
            (
                disjoint,
                ([(0, 2)], [(1, 3)]),
                True,
                "a positive answer excludes pairwise overlap",
            ),
        )
        for function, args, result, message in cases:
            with self.subTest(message=message):
                matches = [
                    contract
                    for contract in introspection_api.get_contracts(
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
        route = validate_route
        self.assertTrue(route(("ignore", None)))
        self.assertFalse(route(("unknown", None)))
        self.assertFalse(route(("text",)))

    # Every payload type is tested independently from the keyboard policy.
    def test_route_payload_validation(self) -> None:
        """Reject valid tags paired with invalid executable payloads."""
        for tag, payload in (
            ("action", next(iter(SHORTCUTS.values()))),
            ("native", next(iter(NATIVE_COMMANDS.values()))),
            ("text", "Åβ"),
            ("ignore", None),
        ):
            self.assertTrue(validate_route((tag, payload)))
        empty: list[object] = []
        invalid: tuple[object, ...] = (
            ("action", "save"), ("action", 0), ("action", empty),
            ("native", -1), ("native", True), ("native", "2300"),
            ("text", ""), ("text", 0), ("text", "\n"),
            ("text", "\ud800"), ("ignore", 1), ("ignore", empty),
            ("unknown", None), ("ignore",), ["ignore", None],
        )
        for candidate in invalid:
            with self.subTest(candidate=repr(candidate)):
                self.assertFalse(validate_route(candidate))


class NativeSpecificationTests(WidgetTestCase):
    """Run native read-only validators on a real Qt application thread."""

    # Directly exercise the window validators on both tab modes.
    def test_native_specifications(self) -> None:
        """Validate native thread, controls and independently selected tabs."""
        self.assertIs(self.window.editor, self.editor)
        first = self.editor
        self.assertTrue(self.window.perform("create_tab"))
        setter = self.window.set_shortcuts_enabled
        setter(False)
        self.assertFalse(first.shortcuts_enabled)
        self.assertFalse(self.editor.shortcuts_enabled)
        modes = next(
            item for item in introspection_api.get_contracts(setter)
            if isinstance(item, Ensure)
            and item.message
            == "every native editor has the requested shortcut state"
        )
        first.shortcuts_enabled = True
        with self.assertRaises(deal.PostContractError):
            validate_result(modes, (self.window, False), None)
        first.shortcuts_enabled = False
        setter(True)
        self.assertTrue(first.shortcuts_enabled)
        self.assertTrue(self.editor.shortcuts_enabled)

    # Each selection button has its own independent native witness.
    def test_selection_button_postconditions(self) -> None:
        """A single incorrectly enabled control fails its own contract."""
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(
                self.window.refresh_buttons
            )
            if isinstance(item, Ensure)
        }
        for name in ("cut", "copy", "delete_selected", "swap_selected"):
            key = (
                name.replace("_", " ")
                + " availability reflects active selection"
            )
            button = self.window.buttons[name]
            self.assertFalse(button.isEnabled())
            button.setEnabled(True)
            with self.assertRaises(deal.PostContractError):
                validate_result(checks[key], (self.window,), None)
            button.setEnabled(False)
        self.document(b"abcd", [(1, 3)])
        for name in ("cut", "copy", "delete_selected", "swap_selected"):
            self.assertTrue(self.window.buttons[name].isEnabled())

    # Verify exact native EOF and palette state, including trailing lines.
    def test_native_eof_and_display_style(self) -> None:
        """Native UTF-8 byte length and actual style zero match the spec."""
        for data in (b"", b"a\r\nb", b"a\n", b"a\x00b", "Åβ".encode()):
            self.document(data)
            self.assertEqual(self.editor.length(), len(data))
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(
                self.editor.apply_palette
            )
            if isinstance(item, Ensure)
        }
        current = self.editor.SendScintilla(S.SCI_STYLEGETFORE, 0)
        _ = self.editor.SendScintilla(S.SCI_STYLESETFORE, 0, current ^ 1)
        with self.assertRaises(deal.PostContractError):
            validate_result(
                checks["displayed style uses desktop foreground"],
                (self.editor,), None,
            )
        self.editor.apply_palette()
