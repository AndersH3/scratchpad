# Audit direct Deal declarations in every authored Python source and test.
"""Report all named executable function shortfalls, with a strict exit code."""

import ast
from collections.abc import Callable
from typing import NamedTuple, TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_quality import ROOT, analysis_files

MINIMUM = 15
DIRECT = frozenset({
    "deal.pre", "deal.ensure", "deal.has", "deal.raises", "deal.reason",
})


class FunctionContracts(NamedTuple):
    """Source location, actual direct declarations and remaining deficit."""

    line: int
    name: str
    expressions: tuple[str, ...]
    labels: tuple[str, ...]
    missing: int


class _InventorySpec(TypedDict):
    """Original module and observed function inventory."""

    tree: ast.Module
    result: tuple[FunctionContracts, ...]


_INVENTORY: tuple[Callable[[_InventorySpec], bool], ...] = (
    # The inventory is based on one parsed Python module.
    lambda _: isinstance(cast(object, _["tree"]), ast.Module),
    # Return immutable observations.
    lambda _: isinstance(cast(object, _["result"]), tuple),
    # Each entry exposes source position and direct contract evidence.
    lambda _: all(isinstance(cast(object, row), FunctionContracts)
                  for row in _["result"]),
    # Preserve the complete named declaration count, including nested tests.
    lambda _: len(_["result"]) == sum(
        isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        for node in ast.walk(_["tree"])
    ),
    # Record the actual one-based source positions.
    lambda _: all(row.line > 0 for row in _["result"]),
    # Preserve the actual Python names rather than inventing categories.
    lambda _: all(row.name.isidentifier() for row in _["result"]),
    # Return source order, including class methods and nested declarations.
    lambda _: [row.line for row in _["result"]]
    == sorted(row.line for row in _["result"]),
    # Each reported identity must match an actual named declaration.
    lambda _: {(row.line, row.name) for row in _["result"]} == {
        (node.lineno, node.name) for node in ast.walk(_["tree"])
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    },
    # Direct declaration evidence remains immutable and textual.
    lambda _: all(isinstance(cast(object, row.expressions), tuple)
                  and all(isinstance(cast(object, item), str)
                          for item in row.expressions)
                  for row in _["result"]),
    # Source diagnostic labels remain immutable and textual.
    lambda _: all(isinstance(cast(object, row.labels), tuple)
                  and all(isinstance(cast(object, label), str)
                          for label in row.labels)
                  for row in _["result"]),
    # No result may contain more message labels than direct decorators.
    lambda _: all(len(row.labels) <= len(row.expressions)
                  for row in _["result"]),
    # The gap is bounded by the full minimum, even for uncontracted tests.
    lambda _: all(0 <= row.missing <= MINIMUM for row in _["result"]),
    # Repeated identical declarations cannot fill the required count.
    lambda _: all(row.missing == max(
        0, MINIMUM - len(set(row.expressions))
    ) for row in _["result"]),
    # Independently reconcile the number of supported direct declarations.
    lambda _: sum(len(row.expressions) for row in _["result"]) == sum(
        isinstance(dec, ast.Call) and ast.unparse(dec.func) in DIRECT
        for node in ast.walk(_["tree"])
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        for dec in node.decorator_list
    ),
)


# The standard AST traversal may internally import helper modules.
@deal.has("import")
# Reconcile the actual supported direct declaration count.
@deal.ensure(_INVENTORY[13], message="exact direct declaration count")
# Count only distinct direct attachments toward fifteen.
@deal.ensure(_INVENTORY[12], message="distinct contract gap")
# Every gap is in the valid interval.
@deal.ensure(_INVENTORY[11], message="bounded contract gap")
# A declaration cannot supply several diagnostic labels.
@deal.ensure(_INVENTORY[10], message="label count bounded by attachments")
# Preserve immutable textual diagnostic labels.
@deal.ensure(_INVENTORY[9], message="immutable labels")
# Preserve immutable textual declarations.
@deal.ensure(_INVENTORY[8], message="immutable declaration evidence")
# All identity pairs must correspond to actual source declarations.
@deal.ensure(_INVENTORY[7], message="exact declaration identities")
# Preserve source order.
@deal.ensure(_INVENTORY[6], message="source order")
# Names must be Python identifiers.
@deal.ensure(_INVENTORY[5], message="actual function identifiers")
# Locations are positive source lines.
@deal.ensure(_INVENTORY[4], message="positive source locations")
# Every named declaration appears exactly once.
@deal.ensure(_INVENTORY[3], message="complete named function count")
# Every entry is a typed source observation.
@deal.ensure(_INVENTORY[2], message="typed function observations")
# Return an immutable inventory.
@deal.ensure(_INVENTORY[1], message="immutable inventory")
# Receive a parsed source module, not an imported application object.
@deal.pre(_INVENTORY[0], message="parsed source module")
# Count every named function without executing any of the audited tests.
def contract_rows(tree: ast.Module) -> tuple[FunctionContracts, ...]:
    """Inventory direct Deal attachments and gaps, including nested names."""
    rows: list[FunctionContracts] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        decorators = [
            dec for dec in node.decorator_list
            if isinstance(dec, ast.Call) and ast.unparse(dec.func) in DIRECT
        ]
        expressions = tuple(ast.dump(dec) for dec in decorators)
        labels = tuple(
            ast.unparse(kw.value)
            for dec in decorators for kw in dec.keywords if kw.arg == "message"
        )
        rows.append(FunctionContracts(
            node.lineno, node.name, expressions, labels,
            max(0, MINIMUM - len(set(expressions))),
        ))
    return tuple(sorted(rows))


if __name__ == "__main__":
    # The audit is intentionally separate from unittest: known shortfalls
    # must fail this gate, not turn otherwise passing behavior tests red.
    files = analysis_files()
    total = qualified = missing = attachments = duplicates = 0
    for source in files:
        for row in contract_rows(ast.parse((ROOT / source).read_bytes())):
            total += 1
            attachments += len(row.expressions)
            missing += row.missing
            repeated = (
                len(row.expressions) != len(set(row.expressions))
                or len(row.labels) != len(set(row.labels))
            )
            duplicates += int(repeated)
            qualified += int(not row.missing and not repeated)
            print(
                f"{source}:{row.line}: {row.name}: "
                + f"{len(set(row.expressions))} direct; "
                + f"missing {row.missing}; duplicate={repeated}"
            )
    print(f"Python files audited: {len(files)}")
    print(f"Named functions: {total}; 15+: {qualified}; "
          + f"below target or repeated declarations: {total - qualified}")
    print(f"Direct attachments: {attachments}; missing: {missing}; "
          + f"functions with repeated declarations or labels: {duplicates}")
    raise SystemExit(int(qualified != total or not total))
