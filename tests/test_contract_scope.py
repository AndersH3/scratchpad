# Enforce an explicit contract-scope decision for every production function.

"""Source coverage and contract-scope regression tests.

The runtime predicate audit tests the actual contracts. This companion
checks that every named production function is explicitly classified:
a new helper cannot silently fall outside the contract policy.
"""

import ast
import unittest
from collections.abc import Iterator
from pathlib import Path

from scratchpad_quality import analysis_files
from tests.test_contracts import POST, PRE

ROOT = Path(__file__).resolve().parents[1]

# Exemptions must be named, not inferred from an underscore or a module
# wildcard. Each group states why its functions are not independently
# contracted application policies. Tests and anonymous predicate lambdas
# are covered by the separate verification/specification exception.
EXEMPTIONS = {
    "scratchpad": {
        "Qt clipboard interface declarations": (
            "ClipboardAccess.read", "ClipboardAccess.write",
        ),
        "native clipboard API and verified I/O": (
            "Clipboard.__init__", "Clipboard.read", "Clipboard.write",
        ),
        "native widget configuration and palette mapping": (
            "Editor.__init__", "Editor.apply_palette",
            "Editor.apply_palette.color",
        ),
        "native byte-document and selection access": (
            "Editor.length", "Editor.contents", "Editor.raw_ranges",
            "Editor.ranges", "Editor.set_ranges",
        ),
        "native editing and routing adapters": (
            "Editor.replace_ranges", "Editor.delete_character",
            "Editor.type_text", "Editor.move_cursor", "Editor.eventFilter",
            "Editor._route_key_event",
        ),
        "native Qt ownership, controls and command orchestration": (
            "Scratchpad.__init__", "Scratchpad.editor",
            "Scratchpad._configure_tabs", "Scratchpad._build_toolbar",
            "Scratchpad._create_tab", "Scratchpad._create_tab.is_active",
            "Scratchpad._delete_tab", "Scratchpad._activate_tab",
            "Scratchpad._button_action", "Scratchpad._button_arrow",
            "Scratchpad.set_shortcuts_enabled", "Scratchpad.refresh_buttons",
            "Scratchpad.perform", "Scratchpad._perform",
            "Scratchpad._perform_selection_action",
        ),
        "clipboard I/O ordering and active-page checks": (
            "Scratchpad._copy_selection", "Scratchpad._paste",
            "Scratchpad._swap",
        ),
        "Qt event-loop bootstrap": ("main",),
    },
    "scratchpad_contracts": {
        "Deal protocol and forwarding boundary": (
            "_PredicateAPI.pre", "_PredicateAPI.ensure",
            "_require_predicate_api", "pre", "ensure",
        ),
    },
    "scratchpad_core": {
        "contract specification and reusable validation predicates": (
            "_content_lines", "_first_body", "_last_body", "_middle_bodies",
            "_pairs", "_exact_int", "_integers", "_separate", "_active",
            "_contains_inputs", "_no_fabricated_coverage", "_disjoint",
            "_carets_in_document", "_middle_segments",
        ),
        "snapshot adapter to contracted union": ("merge_ranges",),
    },
    "scratchpad_keys": {
        "native compatibility adapters": (
            "enum_value", "KeyEvent.modifier_flags",
        ),
        "shared contract predicates and native command lookup": (
            "_ordinary_text", "_same_ascii_letter", "_shortcut",
            "_native_navigation", "_native_edit", "_valid_route",
        ),
    },
    "scratchpad_qt": {
        "native enum lookup and type validation": ("native_enum_member",),
    },
    "scratchpad_quality": {
        "development-only verification and subprocess orchestration": (
            "callback_line", "approved_pylint", "approved_flake8",
            "report_object", "report_count", "validate_summary",
            "report_counts", "analysis_files", "run_analyzer", "main",
        ),
    },
}


# Recursively enumerate lexical function names, including nested adapters
# and class methods, using the standard AST traversal rather than regexes.
def declarations(
    node: ast.AST, scope: tuple[str, ...] = (),
) -> Iterator[tuple[str, int]]:
    """Yield qualified function names with their Deal decorator counts."""
    if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        scope = (*scope, node.name)
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        count = sum(
            isinstance(dec, ast.Call)
            and ast.unparse(dec.func).startswith("deal.")
            for dec in node.decorator_list
        )
        yield ".".join(scope), count
    for child in ast.iter_child_nodes(node):
        yield from declarations(child, scope)


class ContractScopeTests(unittest.TestCase):
    """Guard the previously approved application-policy contract scope."""

    # Reject additions that are not in the runtime inventory or a named
    # exception. This checks production code even when no wrapper exists.
    def test_every_production_function_has_an_explicit_scope(self) -> None:
        """Require 15+ on applicable functions; reject unclassified helpers."""
        entries = [
            (f"{path.stem}.{name}", count)
            for path in ROOT.glob("*.py")
            for name, count in declarations(ast.parse(
                path.read_text(encoding="utf-8")
            ))
        ]
        declared = dict(entries)
        # Refuse a duplicate lexical name instead of silently replacing
        # its contract count in the dictionary.
        self.assertEqual(len(entries), len(declared))
        required = {
            f"{func.__module__}.{func.__qualname__}" for func in PRE
        }
        self.assertEqual(set(PRE), set(POST))
        exempt_names = [
            f"{module}.{name}"
            for module, groups in EXEMPTIONS.items()
            for names in groups.values()
            for name in names
        ]
        exempt = set(exempt_names)
        self.assertEqual(len(exempt), len(exempt_names))
        self.assertTrue(required.isdisjoint(exempt))
        self.assertEqual(set(declared), required | exempt)
        for name in sorted(required):
            with self.subTest(function=name):
                self.assertGreaterEqual(declared[name], 15)
        for name in sorted(exempt):
            with self.subTest(exemption=name):
                # If a function becomes a contracted policy, move it from
                # this manifest to the runtime audit instead of hiding it.
                self.assertEqual(declared[name], 0)

    # Verify the earlier source-comment coverage at future edit boundaries,
    # including test methods and the contract dictionary's anonymous helpers.
    def test_all_python_declarations_have_comments(self) -> None:
        """Require purpose headers and adjacent function/decorator comments."""
        paths = sorted(
            (*ROOT.glob("*.py"), *(ROOT / "tests").glob("*.py"))
        )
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
                        node, (ast.FunctionDef, ast.AsyncFunctionDef,
                               ast.Lambda),
                    ):
                        self.assertTrue(
                            lines[node.lineno - 2].lstrip().startswith("#"),
                            f"{path.name}:{node.lineno}",
                        )
                    if isinstance(
                        node, (ast.FunctionDef, ast.AsyncFunctionDef)
                    ):
                        for dec in node.decorator_list:
                            if (
                                isinstance(dec, ast.Call)
                                and ast.unparse(dec.func).startswith("deal.")
                            ):
                                self.assertTrue(
                                    lines[dec.lineno - 2].lstrip().startswith(
                                        "#"
                                    ),
                                    f"{path.name}:{dec.lineno}",
                                )

    # Include the authored non-Python project files without treating the
    # standardized legal text as a file that may be annotated.
    def test_nonpython_file_purpose_headers(self) -> None:
        """Check initial comments for documentation and configuration files."""
        for pattern, marker in (
            ("*.md", "<!--"),
            ("*.yaml", "#"),
            ("requirements*.txt", "#"),
            (".gitignore", "#"),
        ):
            for path in ROOT.glob(pattern):
                with self.subTest(file=path.name):
                    self.assertTrue(
                        path.read_text(encoding="utf-8").startswith(marker)
                    )
