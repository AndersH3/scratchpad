# Enforce an explicit contract-scope decision for every production function.

"""Source coverage and contract-scope regression tests.

The runtime predicate audit tests the actual contracts. This companion
checks that every named production function is explicitly classified:
a new helper cannot silently fall outside the contract policy.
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

# Exemptions must be named, not inferred from an underscore or a module
# wildcard. Each group states why its functions are not independently
# contracted application policies. Tests and anonymous predicate lambdas
# are covered by the separate verification/specification exception.
EXEMPTIONS = {
    "scratchpad": {
        "page callback result validators": (
            "Scratchpad._create_tab.active_result",
            "Scratchpad._create_tab.active_boolean",
        ),
    },
    "scratchpad_contracts": {
        "Deal protocol and forwarding machinery": (
            "_PredicateAPI.pre",
            "_PredicateAPI.ensure",
            "_require_predicate_api",
            "pre",
            "ensure",
        ),
    },
    "scratchpad_core": {
        "contract specification predicates only": (
            "_content_lines",
            "_first_body",
            "_last_body",
            "_middle_bodies",
            "_pairs",
            "_exact_int",
            "_integers",
            "_separate",
            "_contains_inputs",
            "_no_fabricated_coverage",
            "_disjoint",
            "_carets_in_document",
            "_middle_segments",
        ),
    },
    "scratchpad_keys": {
        "contract-only route shape validator": ("_valid_route",),
    },
    "scratchpad_native_contracts": {
        "reusable native predicate implementations and typed interface": (
            "application_exists",
            "application_thread",
            "utf8",
            "within",
            "ClipboardState.qt",
            "ClipboardAccess.read", "ClipboardAccess.write",
        ),
    },
    "scratchpad_window_contracts": {
        "read-only window validators and protocol declarations": (
            "_tab_modes",
            "_selection_buttons_match",
            "_WindowState.tabs",
            "_WindowState.shortcut_toggle",
            "_EditorState.length", "_EditorState.raw_ranges",
        ),
    },
    "scratchpad_quality": {
        "development-only verification and subprocess orchestration": (
            "callback_line",
            "approved_pylint",
            "approved_flake8",
            "report_object",
            "report_count",
            "validate_summary",
            "report_counts",
            "analysis_files",
            "run_analyzer",
            "main",
        ),
    },
}

# Every applicable smaller function is named explicitly. Its minimum must
# be visible as individual Deal decorators, not hidden behind an alias.
FIVE = {
    "scratchpad_editor": (
        "palette_color",
        "Clipboard.__init__",
        "Clipboard.read",
        "Clipboard.write",
        "Editor.__init__",
        "Editor.apply_palette",
        "Editor.length",
        "Editor.contents",
        "Editor.raw_ranges",
        "Editor.ranges",
        "Editor.set_ranges",
        "Editor.replace_ranges",
        "Editor.delete_character",
        "Editor.type_text",
        "Editor.move_cursor",
        "Editor.eventFilter",
        "Editor._route_key_event",
    ),
    "scratchpad": (
        "Scratchpad.__init__",
        "Scratchpad.editor",
        "Scratchpad._configure_tabs",
        "Scratchpad._build_toolbar",
        "Scratchpad._create_tab",
        "Scratchpad._create_tab.is_active",
        "Scratchpad._delete_tab",
        "Scratchpad._activate_tab",
        "Scratchpad._button_action",
        "Scratchpad._button_arrow",
        "Scratchpad.set_shortcuts_enabled",
        "Scratchpad.refresh_buttons",
        "Scratchpad.perform",
        "Scratchpad._perform",
        "Scratchpad._perform_selection_action",
        "Scratchpad._copy_selection",
        "Scratchpad._paste",
        "Scratchpad._swap",
        "main",
    ),
    "scratchpad_core": ("_active", "merge_ranges"),
    "scratchpad_keys": ("KeyEvent.modifier_flags",),
    "scratchpad_key_helpers": (
        "enum_value", "_ordinary_text", "_same_ascii_letter",
        "_shortcut", "_native_navigation", "_native_edit",
    ),
    "scratchpad_qt": ("native_enum_member",),
}
CLOSURE = "scratchpad.Scratchpad._create_tab.is_active"


# Only these individual Deal decorators qualify for either minimum.
DEAL_DECORATORS = frozenset({
    "deal.pre", "deal.ensure", "deal.has", "deal.raises",
})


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
    """Guard both the five- and fifteen-contract production tiers."""

    # Reject additions that are not in the runtime inventory or a named
    # exception. This checks production code even when no wrapper exists.
    def test_every_production_function_has_an_explicit_scope(self) -> None:
        """Require 15+ or 5+ as classified; reject unclassified helpers."""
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
        required = {f"{func.__module__}.{func.__qualname__}" for func in PRE}
        self.assertEqual(set(PRE), set(POST))
        exempt_names = [
            f"{module}.{name}"
            for module, groups in EXEMPTIONS.items()
            for names in groups.values()
            for name in names
        ]
        exempt = set(exempt_names)
        self.assertEqual(len(exempt), len(exempt_names))
        five_entries = [
            f"{module}.{name}"
            for module, names in FIVE.items()
            for name in names
        ]
        five = set(five_entries)
        self.assertEqual(len(five), len(five_entries))
        self.assertTrue(required.isdisjoint(exempt | five))
        self.assertTrue(five.isdisjoint(exempt))
        self.assertEqual(set(declared), required | five | exempt)
        for name in sorted(required | five):
            with self.subTest(function=name):
                self.assertGreaterEqual(
                    declared[name], 15 if name in required else 5
                )
                if name != CLOSURE:
                    contracts = list(
                        introspection_api.get_contracts(runtime_callable(name))
                    )
                    self.assertEqual(len(contracts), declared[name])
        for name in sorted(exempt):
            with self.subTest(exemption=name):
                self.assertEqual(declared[name], 0)

    # Prevent future grouped or unrelated aliases from satisfying the count.
    def test_only_individual_deal_decorators_count(self) -> None:
        """Reject a grouped wrapper or arbitrary Deal-prefixed call."""
        sample = ast.parse(dedent("""
            @grouped_contracts
            @deal.chain(deal.pre(check))
            @deal.unrelated()
            @deal.pre(check)
            @deal.ensure(check)
            def example(): pass
        """))
        self.assertEqual(list(declarations(sample)), [("example", 2)])

    # Verify the earlier source-comment coverage at future edit boundaries,
    # including test methods and the contract dictionary's anonymous helpers.
    def test_all_python_declarations_have_comments(self) -> None:
        """Require purpose headers and adjacent function/decorator comments."""
        paths = sorted((*ROOT.glob("*.py"), *(ROOT / "tests").glob("*.py")))
        self.assertEqual(
            analysis_files(), [str(path.relative_to(ROOT)) for path in paths]
        )
        for path in paths:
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
                    if isinstance(node, ast.Call) and ast.unparse(
                        node.func
                    ) in DEAL_DECORATORS:
                        self.assertTrue(
                            lines[node.lineno - 2].lstrip().startswith("#"),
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
            (self.window.buttons,
             "toolbar contains only the declared command names"),
            (self.window.arrow_buttons,
             "arrow controls cover all four directions"),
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
                    args, None,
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
