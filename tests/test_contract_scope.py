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
from scratchpad_contract_audit import contract_rows
from scratchpad_core import merge_ranges
from scratchpad_keys import enum_value
from scratchpad_quality import analysis_files
from tests.test_contracts import POST, PRE, introspection_api, validate_result
from tests.widget_fixture import WidgetTestCase

ROOT = Path(__file__).resolve().parents[1]

# Every shortfall has a measured floor and a specific semantic limitation.
# New functions are not permitted to join this list silently.
REMAINING = {
    # External Qt event loop; arbitrary session state and return codes cannot
    # be predicted.
    "scratchpad.main": 8,
    # Exact native enum conversion; no independent application policy.
    "scratchpad_key_helpers.enum_value": 8,
}

# Named policies required to meet at least fifteen direct contracts.
FIFTEEN = frozenset(
    {
        "scratchpad.start_application",
        "scratchpad_bandit.bandit_metrics",
        "scratchpad_bandit.bandit_evidence",
        "scratchpad_window.Scratchpad.__init__",
        "scratchpad_window.Scratchpad._activate_tab",
        "scratchpad_window.Scratchpad._build_toolbar",
        "scratchpad_window.Scratchpad._configure_tabs",
        "scratchpad_window.Scratchpad._create_tab",
        "scratchpad_window.Scratchpad._delete_tab",
        "scratchpad_window.Scratchpad._perform",
        "scratchpad_window.Scratchpad._rename_tab",
        "scratchpad_window.Scratchpad.perform",
        "scratchpad_window.Scratchpad.refresh_buttons",
        "scratchpad_window.Scratchpad.editor",
        "scratchpad_window.Scratchpad.set_shortcuts_enabled",
        "scratchpad_window.Scratchpad._toggle_always_on_top",
        "scratchpad_clipboard.observe_clipboard",
        "scratchpad_clipboard.clipboard_transfer",
        "scratchpad_clipboard.verified_text_write",
        "scratchpad_contract_audit.contract_rows",
        "scratchpad_core.complement",
        "scratchpad_core.merge_ranges",
        "scratchpad_core.normalize",
        "scratchpad_core.selection_bytes",
        "scratchpad_core.typing_carets",
        "scratchpad_core.union_ranges",
        "scratchpad_diagnostics.approved_flake8",
        "scratchpad_diagnostics.approved_pylint",
        "scratchpad_diagnostics.callback_line",
        "scratchpad_editor.Editor.__init__",
        "scratchpad_editor.Editor.contents",
        "scratchpad_editor.Editor._route_key_event",
        "scratchpad_editor.Editor.apply_palette",
        "scratchpad_editor.Editor.delete_character",
        "scratchpad_editor.Editor.eventFilter",
        "scratchpad_editor.Editor.length",
        "scratchpad_editor.Editor.move_cursor",
        "scratchpad_editor.Editor.ranges",
        "scratchpad_editor.Editor.raw_ranges",
        "scratchpad_editor.Editor.replace_ranges",
        "scratchpad_editor.Editor.set_ranges",
        "scratchpad_editor.Editor.type_text",
        "scratchpad_geometry_contracts.carets_in_document",
        "scratchpad_geometry_contracts.contains_inputs",
        "scratchpad_geometry_contracts.disjoint",
        "scratchpad_geometry_contracts.middle_segments",
        "scratchpad_geometry_contracts.no_fabricated_coverage",
        "scratchpad_json.unique_json_object",
        "scratchpad_key_helpers._shortcut",
        "scratchpad_keys.accepts_text",
        "scratchpad_keys.is_keypad_navigation",
        "scratchpad_keys.route_key",
        "scratchpad_native_contracts.within",
        "scratchpad_qt.native_enum_member",
        "scratchpad_process.run_python_module",
        "scratchpad_quality.analysis_files",
        "scratchpad_quality.run_analyzer",
        "scratchpad_quality.main",
        "scratchpad_radon.radon_source_blocks",
        "scratchpad_radon.radon_report_blocks",
        "scratchpad_radon.radon_evidence",
        "scratchpad_report_values.report_value",
        "scratchpad_report_values.first_record_issue",
        "scratchpad_reports.report_counts",
        "scratchpad_reports.prospector_evidence",
        "scratchpad_reports.radon_count",
        "scratchpad_reports.validate_summary",
        "scratchpad_summary.diagnostic_summary",
        "scratchpad_route_contracts.validate_route",
        "scratchpad_specifications.active",
        "scratchpad_specifications.body_matches",
        "scratchpad_specifications.content_lines",
        "scratchpad_specifications.range_check",
        "scratchpad_transactions._copy_selection",
        "scratchpad_transactions.observe_swap_target",
        "scratchpad_transactions._paste",
        "scratchpad_transactions.perform_selection_action",
        "scratchpad_transactions.swap",
        "scratchpad_zoom.change_zoom",
    }
)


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


# Enumerate individual Deal decorators once for both source audits.
def deal_decorators(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> list[ast.Call]:
    """Select only the supported individual Deal declarations."""
    return [
        dec for dec in node.decorator_list
        if isinstance(dec, ast.Call)
        and ast.unparse(dec.func) in DEAL_DECORATORS
    ]


# Extract literal diagnostic labels independently of decorator expressions.
def diagnostic_labels(decorators: list[ast.Call]) -> list[str]:
    """Collect the literal message keywords of these decorators."""
    return [
        kw.value.value
        for dec in decorators
        for kw in dec.keywords
        if kw.arg == "message"
        and isinstance(kw.value, ast.Constant)
        and isinstance(kw.value.value, str)
    ]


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
        yield ".".join(scope), len(deal_decorators(node))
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
                decorators = deal_decorators(node)
                expressions = [ast.dump(dec) for dec in decorators]
                messages = diagnostic_labels(decorators)
                with self.subTest(file=path.name, function=node.name):
                    self.assertEqual(len(expressions), len(set(expressions)))
                    self.assertEqual(len(messages), len(set(messages)))

    # Include test methods, nested callables and duplicate attachments.
    def test_project_contract_inventory(self) -> None:
        """A repeated decorator cannot satisfy the expanded minimum."""
        tree = ast.parse(dedent("""
            class Test:
                @deal.pre(condition)
                @deal.pre(condition)
                @deal.ensure(other, message="same")
                @deal.ensure(third, message="same")
                def test_one(self):
                    async def nested():
                        pass
            def helper():
                pass
        """))
        first, nested, helper = contract_rows(tree)
        self.assertEqual(
            [(row.name, row.missing) for row in (first, nested, helper)],
            [("test_one", 12), ("nested", 15), ("helper", 15)],
        )
        self.assertEqual(len(first.expressions), 4)
        self.assertEqual(len(set(first.expressions)), 3)
        self.assertEqual(len(set(first.labels)), 1)
        self.assertEqual(contract_rows(ast.parse("")), ())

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

    # Qt owns the current-page identity rather than an application closure.
    def test_native_tab_container_is_shared(self) -> None:
        """Both pages observe the same native tab container."""
        first = self.editor
        attribute = "_tab_container"
        self.assertIs(
            cast(object, getattr(first, attribute)), self.window.tabs
        )
        self.assertTrue(self.window.perform("create_tab"))
        self.assertIsNot(self.editor, first)
        self.assertIs(
            cast(object, getattr(self.editor, attribute)), self.window.tabs
        )
        self.assertIs(self.window.tabs.currentWidget(), self.editor)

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
