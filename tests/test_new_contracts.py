# Direct exercises for the previously exempt validation and report functions.
"""Check newly contracted functions independently of outer Deal validators."""

import unicodedata
import unittest
from collections.abc import Callable
from typing import cast

import deal
from deal.introspection import Ensure

from scratchpad import Editor, Key, Mod, QtGui, S, Scratchpad
from scratchpad_clipboard import (
    ClipboardRequest,
    ClipboardResult,
    clipboard_transfer,
)
from scratchpad_geometry import TypingPlan
from scratchpad_geometry_contracts import (
    carets_in_document,
    contains_inputs,
    disjoint,
    middle_segments,
    no_fabricated_coverage,
)
from scratchpad_key_helpers import (
    ACTIONS,
    INSERTABLE_TEXT,
    NATIVE_COMMANDS,
    SHORTCUTS,
    _shortcut,
)
from scratchpad_keys import ModifierFlags, accepts_text
from scratchpad_native_contracts import within
from scratchpad_quality import ANALYZERS, GateResult, main
from scratchpad_report_values import (
    ReportObject,
    ReportRecordIssue,
    ReportRecords,
    first_record_issue,
    report_value,
)
from scratchpad_route_contracts import validate_route
from scratchpad_specifications import (
    active,
    body_matches,
    content_lines,
    range_check,
)
from tests.test_contract_scope import runtime_callable
from tests.test_contracts import introspection_api, validate_result
from tests.widget_fixture import WidgetTestCase


class SpecificationTests(unittest.TestCase):
    """Run the new contracts as independent runtime boundaries."""

    # Directly falsify the aggregate gate's outcome and source evidence.
    def test_gate_result_witnesses(self) -> None:
        """A gate cannot omit failure evidence or claim the wrong status."""
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(main)
            if isinstance(item, Ensure)
        }
        result = GateResult(
            ("scratchpad_editor.py",), 42,
            tuple((a.name, True) for a in ANALYZERS), 0,
        )
        for name, incorrect in (
            ("tool outcome names match configured order",
             result._replace(outcomes=result.outcomes[:-1])),
            ("all passing tools pass the gate", result._replace(exit_code=1)),
            ("any failed tool fails the gate",
             result._replace(
                 outcomes=((ANALYZERS[0].name, False), *result.outcomes[1:])
             )),
            ("callback location is absent or one-based",
             result._replace(callback=0)),
            ("callback source is in analyzed inventory",
             result._replace(files=("other.py",))),
            ("analyzed source arguments are unique",
             result._replace(files=result.files * 2)),
        ):
            with self.subTest(name=name), self.assertRaises(
                deal.PostContractError
            ):
                validate_result(checks[name], (), incorrect)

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

    # Direct interval checks distinguish carets, direction and malformed data.
    def test_range_specifications(self) -> None:
        """Challenge pair shape, integer type and candidate geometry."""
        self.assertTrue(range_check(iter([(0, 1), (2, 3)]), "pairs"))
        self.assertFalse(range_check([(1, 2, 3)], "pairs"))
        self.assertTrue(range_check([(1, 2)], "integers"))
        self.assertFalse(range_check([(True, 2)], "integers"))
        self.assertTrue(range_check([(0, 1), (2, 3)], "separate"))
        self.assertFalse(range_check([(0, 1), (1, 2)], "separate"))
        self.assertTrue(range_check([("x", None)], "pairs"))
        self.assertFalse(range_check([(0, False)], "integers"))
        self.assertFalse(range_check([(0,)], "integers"))
        self.assertFalse(range_check([(0, 2), (1, 3)], "separate"))
        self.assertFalse(range_check([("x", 1)], "separate"))
        self.assertTrue(range_check([], "separate"))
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
            (
                active, ([(4, 2), (0, 0)], True), [(1, 4), (0, 0)],
                "ordered lower endpoints preserved",
            ),
            (
                active, ([(4, 2), (0, 0)], True), [(2, 5), (0, 0)],
                "ordered upper endpoints preserved",
            ),
            (
                range_check,
                ([(True, 2)], "integers"),
                True,
                "numeric starts are exact integers",
            ),
            (
                range_check,
                ([(2, False)], "integers"),
                True,
                "numeric ends are exact integers",
            ),
            (
                range_check,
                ([(0, 1), (1, 2)], "separate"),
                True,
                "touching neighbors fail",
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

    # Exercise every typed report shape without a subprocess.
    def test_report_narrowing(self) -> None:
        """Preserve valid objects and reject malformed diagnostic counts."""
        value: dict[str, object] = {"messages": []}
        self.assertIs(report_value(value, ReportObject), value)
        with self.assertRaises(TypeError):
            _ = report_value([], ReportObject)
        self.assertEqual(report_value(2, int), 2)
        for bad in (False, -1, "2"):
            with self.assertRaises(ValueError):
                _ = report_value(bad, int)
        records = [{"code": "X"}]
        self.assertIs(report_value(records, ReportRecords), records)
        self.assertEqual(report_value("config", str), "config")
        empty: dict[str, object] = {}
        for bad in ([empty, 1], [{1: "not a JSON key"}]):
            with self.assertRaises(TypeError):
                _ = report_value(bad, ReportRecords)
        with self.assertRaises(TypeError):
            _ = report_value({1: "not a JSON key"}, ReportObject)
        with self.assertRaises(ValueError):
            _ = report_value(" \t", str)
        route = validate_route
        self.assertTrue(route(("ignore", None)))
        self.assertFalse(route(("unknown", None)))
        self.assertFalse(route(("text",)))

    # Record and key coordinates are real first-failure witnesses, not
    # merely an invalid-report flag.
    def test_report_record_issue_locations(self) -> None:
        """Find the first failure and keep original mappings untouched."""
        good = {"ok": 1}
        bad = {"ok": 2, 3: "bad", 5: "later"}
        self.assertIsNone(first_record_issue([good, {}]))
        self.assertEqual(
            first_record_issue([good, bad, False]),
            ReportRecordIssue(1, 1),
        )
        self.assertEqual(
            first_record_issue([good, False, bad]),
            ReportRecordIssue(1, None),
        )
        self.assertEqual(tuple(bad), ("ok", 3, 5))
        with self.assertRaisesRegex(
            TypeError, r"record=1, key=1"
        ):
            _ = report_value([good, bad, False], ReportRecords)
        with self.assertRaisesRegex(
            TypeError, r"record=0, key=1"
        ):
            _ = report_value(bad, ReportObject)
        with self.assertRaisesRegex(
            deal.PreContractError, "report records are a list"
        ):
            _ = first_record_issue(cast(list[object], cast(object, ())))

    # Every postcondition of the precise failure witness is challenged
    # independently, including both integer-coordinate contracts.
    def test_report_record_issue_negative_witnesses(self) -> None:
        """Reject false success, wrong coordinates and later violations."""
        cases: tuple[tuple[str, list[object], object], ...] = (
            ("record issue or no failure", [], False),
            ("valid report records mappings", [0], None),
            ("valid report keys textual", [{1: 0}], None),
            (
                "reported record index integer", [0],
                ReportRecordIssue(True, None),
            ),
            (
                "reported record index in bounds", [0],
                ReportRecordIssue(1, None),
            ),
            (
                "earlier records are mappings", [0, 1],
                ReportRecordIssue(1, None),
            ),
            (
                "earlier record keys textual", [{1: 0}, 0],
                ReportRecordIssue(1, None),
            ),
            ("record issue is nonmapping", [{}], ReportRecordIssue(0, None)),
            ("key issue belongs to mapping", [0], ReportRecordIssue(0, 0)),
            (
                "reported key index integer", [{1: 0}],
                ReportRecordIssue(0, False),
            ),
            (
                "reported key index in bounds", [{1: 0}],
                ReportRecordIssue(0, 1),
            ),
            (
                "reported key is nontextual", [{"ok": 0}],
                ReportRecordIssue(0, 0),
            ),
            (
                "earlier keys are textual", [{1: 0, 2: 0}],
                ReportRecordIssue(0, 1),
            ),
        )
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(first_record_issue)
            if isinstance(item, Ensure)
        }
        self.assertEqual(set(checks), {label for label, _, _ in cases})
        for label, records, result in cases:
            with self.subTest(label=label), self.assertRaises(
                deal.PostContractError
            ):
                validate_result(checks[label], (records,), result)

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

    # Compare every code point to the independent Unicode category oracle.
    def test_insertable_text_library_equivalence(self) -> None:
        """The regex must match precisely the old Cc/Cs exclusion policy."""
        mismatch = next(
            (
                code
                for code in range(0x110000)
                if (INSERTABLE_TEXT.fullmatch(chr(code)) is not None)
                != (unicodedata.category(chr(code)) not in {"Cc", "Cs"})
            ),
            None,
        )
        self.assertIsNone(mismatch)
        self.assertIsNone(INSERTABLE_TEXT.fullmatch(""))
        self.assertIsNone(INSERTABLE_TEXT.fullmatch("a\x00b"))
        self.assertIsNotNone(INSERTABLE_TEXT.fullmatch("a\u200db"))
        altgr = cast(ModifierFlags, Mod.ControlModifier | Mod.AltModifier)
        # These characters casefold to ASCII despite having non-ASCII code
        # points; the prior keyboard policy rejects the matching key.
        self.assertFalse(accepts_text("K", int(Key.Key_K), altgr))
        self.assertFalse(accepts_text("ſ", int(Key.Key_S), altgr))
        self.assertTrue(accepts_text("K", int(Key.Key_X), altgr))

    # Challenge each new exact-command predicate independently of the table.
    def test_shortcut_contract_witnesses(self) -> None:
        """A missing or misrouted shortcut must fail its own contract."""
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(_shortcut)
            if isinstance(item, Ensure)
        }
        for action, _, key, modifiers, _hint in ACTIONS:
            if key is None or modifiers is None:
                continue
            with self.subTest(action=action):
                self.assertEqual(_shortcut(int(key), modifiers), action)
                name = action.replace("_", " ") + " shortcut is exact"
                with self.assertRaises(deal.PostContractError):
                    validate_result(checks[name], (int(key), modifiers), None)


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

    # Challenge the real clipboard codec pre/postconditions without rereads
    # inside validators; replacement characters are valid if supplied as text.
    def test_clipboard_codec_boundary(self) -> None:
        """Reject invalid UTF-8 without changing the existing clipboard."""
        data = "Åβ�".encode()
        self.assertTrue(clipboard_transfer(data).verified)
        self.assertEqual(clipboard_transfer().payload, data)
        with self.assertRaises(deal.PreContractError):
            _ = clipboard_transfer(b"\xff")
        # Deliberately cross the typed boundary for a negative runtime check.
        invalid = cast(ClipboardRequest, cast(object, "unsupported"))
        with self.assertRaises(deal.PreContractError):
            _ = clipboard_transfer(invalid)
        self.assertEqual(clipboard_transfer().payload, data)
        check = next(
            item for item in introspection_api.get_contracts(
                clipboard_transfer
            )
            if isinstance(item, Ensure)
            and item.message == "textual clipboard data is valid UTF-8"
        )
        with self.assertRaises(deal.PostContractError):
            validate_result(
                check, (),
                ClipboardResult(True, True, b"\xff", None, False),
            )

    # Challenge the transfer contracts with inconsistent native evidence.
    def test_clipboard_observation_witnesses(self) -> None:
        """A claimed success must be consistent with the observed MIME data."""
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(clipboard_transfer)
            if isinstance(item, Ensure)
        }
        for message, data, incorrect in (
            ("empty clipboard yields empty bytes", None,
             ClipboardResult(False, False, None, None, False)),
            ("nontext MIME data yields sentinel", None,
             ClipboardResult(True, False, b"", None, False)),
            ("read has no write verification", None,
             ClipboardResult(True, True, b"a", True, False)),
            ("exact write verification succeeds", b"a",
             ClipboardResult(True, True, b"a", False, False)),
            ("reject differing non-Windows write", b"a",
             ClipboardResult(True, True, b"b", True, False)),
            ("Windows newline verification", b"a",
             ClipboardResult(True, True, b"b", True, True)),
            ("exact write verification succeeds", b"",
             ClipboardResult(True, True, b"", False, False)),
            ("clear removes all MIME formats", "clear",
             ClipboardResult(True, True, b"", True, False)),
        ):
            with self.subTest(message=message), self.assertRaises(
                deal.PostContractError
            ):
                validate_result(checks[message], (data,), incorrect)

    # Reject foreign/stale pages and unsafe editor configuration.
    def test_active_page_witnesses(self) -> None:
        """Check native index, widget ownership and editable configuration."""
        prop = Scratchpad.editor.fget
        if prop is None:
            self.fail("No active page getter")
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(prop)
            if isinstance(item, Ensure)
        }
        foreign = Editor(self.window.perform, None)
        try:
            for message in (
                "active page occupies the native selected index",
                "active page belongs to the tab widget subtree",
            ):
                with self.subTest(message=message), self.assertRaises(
                    deal.PostContractError
                ):
                    validate_result(checks[message], (self.window,), foreign)
        finally:
            foreign.deleteLater()
        current_page = self.editor
        _ = current_page.SendScintilla(S.SCI_SETREADONLY, 1)
        try:
            with self.assertRaises(deal.PostContractError):
                validate_result(checks["active scratchpad page is writable"],
                                (self.window,), current_page)
        finally:
            _ = current_page.SendScintilla(S.SCI_SETREADONLY, 0)

    # Independently challenge actual title-result predicates.
    def test_rename_native_title_contracts(self) -> None:
        """An accepted name cannot be blank or expose a Qt mnemonic."""
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(
                runtime_callable("scratchpad.Scratchpad._rename_tab")
            )
            if isinstance(item, Ensure)
        }
        tabs = self.window.tabs
        original = tabs.tabText(0)
        try:
            for invalid, message in (
                ("", "renamed title is nonblank"),
                (" title ", "renamed title has trimmed boundaries"),
                ("bad\nname", "renamed title excludes control characters"),
                ("&Notes", "renamed title has no mnemonic"),
            ):
                tabs.setTabText(0, invalid)
                with self.subTest(title=invalid), self.assertRaises(
                    deal.PostContractError
                ):
                    validate_result(checks[message], (self.window,), True)
        finally:
            tabs.setTabText(0, original)

    # Asymmetric colours detect red/blue swaps in native QColor conversion.
    def test_native_qcolor_conversion(self) -> None:
        """QScintilla's colour overload preserves all three channels."""
        palette = self.editor.palette()
        role = QtGui.QPalette.ColorRole
        palette.setColor(role.Text, QtGui.QColor(13, 57, 201))
        palette.setColor(role.Base, QtGui.QColor(87, 23, 149))
        self.editor.setPalette(palette)
        self.editor.apply_palette()
        for msg, expected in (
            (S.SCI_STYLEGETFORE, bytes((13, 57, 201))),
            (S.SCI_STYLEGETBACK, bytes((87, 23, 149))),
        ):
            self.assertEqual(
                self.editor.SendScintilla(msg, 0),
                int.from_bytes(expected, "little"),
            )
