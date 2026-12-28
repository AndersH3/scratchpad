# Enforce an explicit contract-scope decision for every production function.

"""Source coverage and contract-scope regression tests.

The runtime predicate audit tests the actual contracts. This companion
checks every executable named production and development function:
the fifteen-contract target and individually recorded unresolved shortfalls.
"""

import ast
import unittest
from collections.abc import Callable, Iterator
from importlib import import_module
from pathlib import Path
from textwrap import dedent
from typing import cast
from unittest.mock import patch

import deal
from deal.introspection import Ensure

from scratchpad import Editor, Key, QtWidgets
from scratchpad_core import merge_ranges
from scratchpad_keys import enum_value
from scratchpad_quality import analysis_files
from tests.test_contracts import POST, PRE, introspection_api, validate_result
from tests.widget_fixture import WidgetTestCase

ROOT = Path(__file__).resolve().parents[1]

# Every shortfall has a measured floor and a specific semantic limitation.
# New functions are not permitted to join this list silently.
REMAINING = {
    # One native current-widget lookup; only identity, liveness and
    # thread checks.
    "scratchpad.Scratchpad.editor": 5,
    # One page identity comparison; no independent data or state
    # transition.
    "scratchpad.Scratchpad._create_tab.is_active": 5,
    # Qt clicked(bool) adapter; direct partial passes an extra argument.
    "scratchpad.Scratchpad._button_action": 5,
    # Qt clicked(bool) adapter; the native editor owns movement
    # semantics.
    "scratchpad.Scratchpad._button_arrow": 5,
    # Only selection and tab-deletion enablement are changed; further
    # checks would constrain unrelated state.
    "scratchpad.Scratchpad.refresh_buttons": 14,
    # External Qt event loop; arbitrary session state and return codes
    # cannot be predicted.
    "scratchpad.main": 5,
    # Native palette getter with exact RGB result; no additional
    # independent color policy.
    "scratchpad_editor.palette_color": 6,
    # One native clipboard acquisition; no clipboard payload is read.
    "scratchpad_editor.Clipboard.__init__": 5,
    # External clipboard may change; rereading it would create a race.
    "scratchpad_editor.Clipboard.read": 5,
    # External clipboard write and verification; subsequent reads may
    # race with owners.
    "scratchpad_editor.Clipboard.write": 6,
    # Native foreground/background settings; unrelated editor state is
    # not color semantics.
    "scratchpad_editor.Editor.apply_palette": 11,
    # One byte-count getter; no independent mutation or prestate.
    "scratchpad_editor.Editor.length": 12,
    # Native byte snapshot; arbitrary valid bytes cannot be restricted
    # further.
    "scratchpad_editor.Editor.contents": 8,
    # Canonical range snapshot; remaining checks would repeat coverage
    # and geometry.
    "scratchpad_editor.Editor.ranges": 9,
    # Exact native enum conversion; no independent application policy.
    "scratchpad_key_helpers.enum_value": 5,
    # One text-membership decision, including control-character cases.
    "scratchpad_key_helpers._ordinary_text": 6,
    # Two input characters and one case-insensitive ASCII comparison.
    "scratchpad_key_helpers._same_ascii_letter": 7,
    # One lookup of a declared keyboard binding; no separate output
    # fields.
    "scratchpad_key_helpers._shortcut": 6,
    # Small tagged-result shape predicate; extra checks would repeat tag
    # and payload tests.
    "scratchpad_keys._valid_route": 6,
    # One bitmask extraction; constraining unknown future bits is
    # unsafe.
    "scratchpad_keys.KeyEvent.modifier_flags": 5,
    # One native decoding validity decision; no restrictions on valid
    # Unicode beyond actual encoding.
    "scratchpad_native_contracts.utf8": 7,
    # Qt5/Qt6 compatibility lookup; arbitrary extra enum constraints are
    # unjustified.
    "scratchpad_qt.native_enum_member": 5,
    # File inventory has ordering, extension and scope checks;
    # additional filters risk omitting files.
    "scratchpad_quality.analysis_files": 11,
    # External analyzer orchestration and reporting; subprocess outcomes
    # are not predictable.
    "scratchpad_quality.main": 6,
    # One AST lookup of the mandatory callback; no independent results
    # beyond location.
    "scratchpad_reports.callback_line": 9,
    # Exact diagnostic text and location; no second independent result.
    "scratchpad_reports.approved_flake8": 8,
    # Runtime narrowing of an arbitrary report to an object; no domain
    # fields guaranteed.
    "scratchpad_reports.report_object": 5,
    # Counts cannot admit fabricated diagnostic data; only report shape
    # and count are observable.
    "scratchpad_reports.report_count": 6,
    # First line body transformation; no independent data outside the
    # line.
    "scratchpad_specifications.first_body": 6,
    # Last line body transformation; no independent data outside the
    # line.
    "scratchpad_specifications.last_body": 6,
    # Interior line transformation; preserves line ordering without
    # extra policy.
    "scratchpad_specifications.middle_bodies": 6,
    # One structural predicate for endpoint pairs; no semantics for
    # unrelated objects.
    "scratchpad_specifications.pairs": 5,
    # One exact-type predicate on endpoints; no numeric bounds implied.
    "scratchpad_specifications.integers": 7,
    # Ordered interval-separation predicate; no independent extra data.
    "scratchpad_specifications.separate": 9,
    # Filter nonempty intervals only; no sorting or normalization
    # requirement.
    "scratchpad_specifications.active": 8,
    # Window mode agreement predicate across native tabs; no extra
    # mutation.
    "scratchpad_window_contracts._tab_modes": 7,
    # One enablement agreement predicate; other toolbar state is
    # separate.
    "scratchpad_window_contracts._selection_buttons_match": 6,
}

# Named policies required to meet at least fifteen direct contracts.
FIFTEEN = frozenset(
    {
        "scratchpad.Scratchpad.__init__",
        "scratchpad.Scratchpad._configure_tabs",
        "scratchpad.Scratchpad._build_toolbar",
        "scratchpad.Scratchpad._create_tab",
        "scratchpad.Scratchpad._delete_tab",
        "scratchpad.Scratchpad._activate_tab",
        "scratchpad.Scratchpad.set_shortcuts_enabled",
        "scratchpad.Scratchpad.perform",
        "scratchpad.Scratchpad._perform",
        "scratchpad_core.normalize",
        "scratchpad_core.union_ranges",
        "scratchpad_core.merge_ranges",
        "scratchpad_core.complement",
        "scratchpad_core.selection_bytes",
        "scratchpad_core.typing_carets",
        "scratchpad_editor.Editor.__init__",
        "scratchpad_editor.Editor.raw_ranges",
        "scratchpad_editor.Editor.set_ranges",
        "scratchpad_editor.Editor.replace_ranges",
        "scratchpad_editor.Editor.delete_character",
        "scratchpad_editor.Editor.type_text",
        "scratchpad_editor.Editor.move_cursor",
        "scratchpad_editor.Editor.eventFilter",
        "scratchpad_editor.Editor._route_key_event",
        "scratchpad_geometry_contracts.contains_inputs",
        "scratchpad_geometry_contracts.no_fabricated_coverage",
        "scratchpad_geometry_contracts.disjoint",
        "scratchpad_geometry_contracts.carets_in_document",
        "scratchpad_geometry_contracts.middle_segments",
        "scratchpad_keys.accepts_text",
        "scratchpad_keys.is_keypad_navigation",
        "scratchpad_keys.route_key",
        "scratchpad_native_contracts.within",
        "scratchpad_quality.run_analyzer",
        "scratchpad_reports.approved_pylint",
        "scratchpad_reports.validate_summary",
        "scratchpad_reports.report_counts",
        "scratchpad_specifications.content_lines",
        "scratchpad_transactions.perform_selection_action",
        "scratchpad_transactions._copy_selection",
        "scratchpad_transactions._paste",
        "scratchpad_transactions.swap",
    }
)

CLOSURE = "scratchpad.Scratchpad._create_tab.is_active"


# Only these individual Deal decorators qualify for either minimum.
DEAL_DECORATORS = frozenset(
    {
        "deal.pre",
        "deal.ensure",
        "deal.has",
        "deal.raises",
        "deal.reason",
    }
)


# Resolve the declared Python object instead of assuming source annotation
# counts imply actual runtime contracts; unwrap a property's getter.
def runtime_callable(name: str) -> Callable[..., object]:
    """Resolve a module-level function or method from its qualified name."""
    module, *parts = name.split(".")
    value: object = import_module(module)
    for part in parts:
        value = cast(object, getattr(value, part))
    if isinstance(value, property):
        value = value.fget
    if not callable(value):
        raise TypeError(f"No runtime callable for {name}")
    return cast(Callable[..., object], value)


# Recursively enumerate lexical function names, including nested adapters
# and class methods, using the standard AST traversal rather than regexes.
def declarations(
    node: ast.AST,
    scope: tuple[str, ...] = (),
) -> Iterator[tuple[str, int]]:
    """Yield qualified function names with their Deal decorator counts."""
    if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        scope = (*scope, node.name)
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        count = sum(
            isinstance(dec, ast.Call)
            and ast.unparse(dec.func) in DEAL_DECORATORS
            for dec in node.decorator_list
        )
        yield ".".join(scope), count
    for child in ast.iter_child_nodes(node):
        yield from declarations(child, scope)


class ContractScopeTests(unittest.TestCase):
    """Guard the fifteen-contract target and measured remaining shortfalls."""

    # Reject unclassified additions and reductions in documented coverage.
    # Neither internal validators nor development helpers may be exempt.
    def test_every_production_function_has_an_explicit_scope(self) -> None:
        """Require 15+ or a recorded shortfall; audit every named function."""
        entries = [
            (f"{path.stem}.{name}", count)
            for path in ROOT.glob("*.py")
            for name, count in declarations(
                ast.parse(path.read_text(encoding="utf-8"))
            )
        ]
        declared = dict(entries)
        # Refuse a duplicate lexical name instead of silently replacing
        # its contract count in the dictionary.
        self.assertEqual(len(entries), len(declared))
        original = {f"{func.__module__}.{func.__qualname__}" for func in PRE}
        self.assertEqual(set(PRE), set(POST))
        self.assertTrue(original <= FIFTEEN)
        self.assertTrue(FIFTEEN.isdisjoint(REMAINING))
        self.assertEqual(set(declared), FIFTEEN | REMAINING.keys())
        for name in sorted(declared):
            with self.subTest(function=name):
                self.assertGreaterEqual(
                    declared[name], REMAINING.get(name, 15)
                )
                if name in REMAINING:
                    self.assertLess(declared[name], 15)
                if name != CLOSURE:
                    contracts = list(
                        introspection_api.get_contracts(runtime_callable(name))
                    )
                    self.assertEqual(len(contracts), declared[name])

    # Exact repeated decorators or repeated messages cannot inflate counts.
    # Distinct syntax is not a proof of semantic independence.
    def test_no_exact_duplicate_deal_decorators(self) -> None:
        """Reject repeated predicate declarations or diagnostic labels."""
        for path in ROOT.glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if not isinstance(
                    node, (ast.FunctionDef, ast.AsyncFunctionDef)
                ):
                    continue
                decorators = [
                    dec
                    for dec in node.decorator_list
                    if isinstance(dec, ast.Call)
                    and ast.unparse(dec.func) in DEAL_DECORATORS
                ]
                expressions = [ast.dump(dec) for dec in decorators]
                messages = [
                    kw.value.value
                    for dec in decorators
                    for kw in dec.keywords
                    if kw.arg == "message"
                    and isinstance(kw.value, ast.Constant)
                    and isinstance(kw.value.value, str)
                ]
                with self.subTest(file=path.name, function=node.name):
                    self.assertEqual(len(expressions), len(set(expressions)))
                    self.assertEqual(len(messages), len(set(messages)))

    # Challenge actual new union-snapshot contract with a fabricated gap.
    def test_merge_rejects_fabricated_source_coverage(self) -> None:
        """Reject a false merging of a gap between disjoint source ranges."""
        contracts = {
            item.message: item
            for item in introspection_api.get_contracts(merge_ranges)
            if isinstance(item, Ensure)
        }
        with self.assertRaises(deal.PostContractError):
            validate_result(
                contracts["reusable source has no fabricated coverage"],
                ([(0, 2), (4, 6)],),
                [(0, 6)],
            )

    # Prevent future grouped or unrelated aliases from satisfying the count.
    def test_only_individual_deal_decorators_count(self) -> None:
        """Reject a grouped wrapper or arbitrary Deal-prefixed call."""
        sample = ast.parse(
            dedent("""
            @grouped_contracts
            @deal.chain(deal.pre(check))
            @deal.unrelated()
            @deal.pre(check)
            @deal.ensure(check)
            def example(): pass
        """)
        )
        self.assertEqual(list(declarations(sample)), [("example", 2)])

    # Verify the earlier source-comment coverage at future edit boundaries,
    # including test methods and the contract dictionary's anonymous helpers.
    def test_all_python_declarations_have_comments(self) -> None:
        """Require purpose headers and adjacent function/decorator comments."""
        paths = sorted((*ROOT.glob("*.py"), *(ROOT / "tests").glob("*.py")))
        self.assertEqual(
            analysis_files(), [str(path.relative_to(ROOT)) for path in paths]
        )
        for path in (*paths, *sorted(ROOT.glob("*.pyi"))):
            source = path.read_text(encoding="utf-8")
            lines = source.splitlines()
            with self.subTest(file=path.name):
                self.assertTrue(lines[0].startswith("#"))
                for node in ast.walk(ast.parse(source)):
                    if isinstance(
                        node,
                        (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda),
                    ):
                        self.assertTrue(
                            lines[node.lineno - 2].lstrip().startswith("#"),
                            f"{path.name}:{node.lineno}",
                        )
                    if (
                        isinstance(node, ast.Call)
                        and ast.unparse(node.func) in DEAL_DECORATORS
                    ):
                        self.assertTrue(
                            lines[node.lineno - 2].lstrip().startswith("#"),
                            f"{path.name}:{node.lineno}",
                        )

    # A type-only declaration cannot conceal executable implementation code.
    def test_stubs_contain_declarations_not_exempt_functions(self) -> None:
        """Every stub signature has an ellipsis rather than a function body."""
        for path in ROOT.glob("*.pyi"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.assertEqual(
                        ast.dump(ast.Module(body=node.body, type_ignores=[])),
                        ast.dump(ast.parse("...")),
                        f"{path.name}:{node.lineno}",
                    )

    # Include the authored non-Python project files without treating the
    # standardized legal text as a file that may be annotated.
    def test_nonpython_file_purpose_headers(self) -> None:
        """Check initial comments for documentation and configuration files."""
        for pattern, marker in (
            ("*.md", "<!--"),
            ("*.yaml", "#"),
            (".github/workflows/*.yml", "#"),
            ("*.cmd", "@rem"),
            ("requirements*.txt", "#"),
            (".gitignore", "#"),
        ):
            for path in ROOT.glob(pattern):
                with self.subTest(file=path.name):
                    self.assertTrue(
                        path.read_text(encoding="utf-8").startswith(marker)
                    )


class NativeBoundaryContractTests(WidgetTestCase):
    """Challenge native boundaries without invalid Qt events."""

    # A concrete page-local closure needs an actual widget to introspect.
    def test_page_callback_has_five_contracts(self) -> None:
        """Audit each created page's independent real Deal callback."""
        callback_name = "_is_active"
        first = cast(object, getattr(self.editor, callback_name))
        self.assertTrue(callable(first))
        callback = cast(Callable[[], bool], first)
        self.assertGreaterEqual(
            len(list(introspection_api.get_contracts(callback))), 5
        )
        self.assertTrue(callback())
        self.assertTrue(self.window.perform("create_tab"))
        self.assertFalse(callback())
        second = cast(object, getattr(self.editor, callback_name))
        self.assertIsNot(second, first)
        self.assertGreaterEqual(
            len(
                list(
                    introspection_api.get_contracts(
                        cast(Callable[[], bool], second)
                    )
                )
            ),
            5,
        )

    # Challenge the real toolbar precondition before its body can run.
    def test_toolbar_rejects_horizontal_layout(self) -> None:
        """A toolbar requires a vertical layout, not a horizontal one."""
        builder = runtime_callable("scratchpad.Scratchpad._build_toolbar")
        original = self.window.buttons.copy()
        with self.assertRaisesRegex(deal.PreContractError, "vertical Qt"):
            _ = builder(self.window, QtWidgets.QHBoxLayout())
        self.assertEqual(self.window.buttons, original)

    # Mutate only test-window state to challenge the actual toolbar ensures.
    def test_toolbar_postconditions_reject_missing_controls(self) -> None:
        """Each toolbar-specific result predicate rejects its own bad state."""
        builder = runtime_callable("scratchpad.Scratchpad._build_toolbar")
        contracts = {
            item.message: item
            for item in introspection_api.get_contracts(builder)
            if isinstance(item, Ensure)
        }
        args = (self.window, QtWidgets.QVBoxLayout())
        for controls, message in (
            (
                self.window.buttons,
                "toolbar contains only the declared command names",
            ),
            (
                self.window.arrow_buttons,
                "arrow controls cover all four directions",
            ),
        ):
            with (
                self.subTest(message=message),
                patch.dict(controls, clear=True),
                self.assertRaises(deal.PostContractError),
            ):
                validate_result(contracts[message], args, None)
        toggle = self.window.shortcut_toggle
        toggle.setCheckable(False)
        try:
            with self.assertRaises(deal.PostContractError):
                validate_result(
                    contracts["shortcut control supports a toggle state"],
                    args,
                    None,
                )
        finally:
            toggle.setCheckable(True)
            toggle.setChecked(True)

    # The checks must reject invalid direct calls before native mutation.
    def test_native_invalid_inputs_are_rejected(self) -> None:
        """Verify edit geometry, cursor keys and toggle input guards."""
        self.document(b"abc")
        with self.assertRaisesRegex(deal.PreContractError, "byte positions"):
            self.editor.set_ranges([(0, 4)])
        with self.assertRaisesRegex(deal.PreContractError, "disjoint"):
            self.editor.replace_ranges([(0, 2), (1, 3)], b"")
        with self.assertRaisesRegex(deal.PreContractError, "navigation key"):
            self.editor.move_cursor(Key.Key_A)
        with self.assertRaisesRegex(deal.PreContractError, "explicit Boolean"):
            self.window.set_shortcuts_enabled(cast(bool, cast(object, 1)))
        self.assertEqual(self.editor.contents(), b"abc")
        self.assertTrue(self.window.shortcut_toggle.isChecked())

    # Challenge pure adapter preconditions without consuming native state.
    def test_small_adapter_preconditions(self) -> None:
        """Ensure runtime checks reject unsupported adapter inputs."""
        with self.assertRaisesRegex(deal.PreContractError, "iterable"):
            _ = merge_ranges(cast(list[tuple[int, int]], cast(object, 3)))
        with self.assertRaisesRegex(deal.PreContractError, "native flag"):
            _ = enum_value(cast(int, cast(object, "not a key")))

    # Verify real native result contracts using a deliberate malformed value,
    # not a detached duplicate of their logic.
    def test_native_length_postcondition(self) -> None:
        """Challenge the actual native-length postcondition wrapper."""
        contract = next(
            item
            for item in introspection_api.get_contracts(Editor.length)
            if isinstance(item, Ensure)
            and item.message == "native document length is nonnegative"
        )
        with self.assertRaises(deal.PostContractError):
            validate_result(contract, (self.editor,), -1)
