# Independently verify Radon's source inventory and exact complexity grades.
"""Reconcile the pinned Radon report with Python source declarations."""

import ast
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple, TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_report_values import ReportRecords, report_value

DECLARATIONS = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
GRADE_LIMITS = (5, 10, 20, 30, 40)


class SourceBlock(NamedTuple):
    """A declaration's exact identity as reported by the pinned CLI."""

    kind: str
    name: str
    line: int
    column: int


class RadonBlock(NamedTuple):
    """One measured top-level Radon score and its source identity."""

    path: str
    identity: SourceBlock
    complexity: int
    grade: str


class RadonEvidence(NamedTuple):
    """Complete observed scope and counted review findings."""

    paths: tuple[str, ...]
    blocks: tuple[RadonBlock, ...]
    findings: int


class _SourceSpec(TypedDict):
    """Contract namespace for independently parsed declarations."""

    tree: ast.Module
    result: tuple[SourceBlock, ...]


_SOURCE_CHECKS: tuple[Callable[[_SourceSpec], bool], ...] = (
    # The input is a parsed Python module, not an arbitrary subtree.
    lambda _: isinstance(cast(object, _["tree"]), ast.Module),
    # Keep immutable identities for subsequent independent reconciliation.
    lambda _: isinstance(cast(object, _["result"]), tuple),
    # Retain named identities rather than opaque declaration counts.
    lambda _: all(
        isinstance(cast(object, b), SourceBlock) for b in _["result"]
    ),
    # Only the CLI's reported outer block categories belong in this inventory.
    lambda _: all(
        b.kind in ("function", "class", "method") for b in _["result"]
    ),
    # Declaration names are valid Python identifiers.
    lambda _: all(b.name.isidentifier() for b in _["result"]),
    # Locations have one-based line numbers.
    lambda _: all(b.line > 0 for b in _["result"]),
    # Python AST columns are zero-based.
    lambda _: all(b.column >= 0 for b in _["result"]),
    # A declaration cannot appear twice at the same source position.
    lambda _: len({(b.line, b.column) for b in _["result"]})
    == len(_["result"]),
    # Stable order permits deterministic comparisons regardless of CLI order.
    lambda _: tuple(sorted(_["result"])) == _["result"],
    # Every observed identity is backed by a named declaration in the AST.
    lambda _: {(b.name, b.line, b.column) for b in _["result"]} <= {
        (n.name, n.lineno, n.col_offset) for n in ast.walk(_["tree"])
        if isinstance(n, DECLARATIONS)
    },
    # Every direct module function is covered, including async functions.
    lambda _: {
        SourceBlock("function", n.name, n.lineno, n.col_offset)
        for n in _["tree"].body if isinstance(n, FUNCTIONS)
    } <= set(_["result"]),
    # Every direct module class is covered.
    lambda _: {
        SourceBlock("class", n.name, n.lineno, n.col_offset)
        for n in _["tree"].body if isinstance(n, ast.ClassDef)
    } <= set(_["result"]),
    # Every direct method of a module class is covered.
    lambda _: {
        SourceBlock("method", m.name, m.lineno, m.col_offset)
        for n in _["tree"].body if isinstance(n, ast.ClassDef)
        for m in n.body if isinstance(m, FUNCTIONS)
    } <= set(_["result"]),
    # Functions nested in function bodies are not outer CLI blocks.
    lambda _: not {(b.line, b.column) for b in _["result"]} & {
        (child.lineno, child.col_offset)
        for n in ast.walk(_["tree"]) if isinstance(n, FUNCTIONS)
        for child in ast.walk(n) if child is not n
        and isinstance(child, DECLARATIONS)
    },
)


# Source inventory is pure AST computation.
@deal.has("import")
# Exclude inner declarations that the CLI keeps in nested records only.
@deal.ensure(
    _SOURCE_CHECKS[13], message="Radon excludes function-local declarations"
)
# Every directly declared method is included.
@deal.ensure(_SOURCE_CHECKS[12], message="Radon covers direct class methods")
# Every directly declared class is included.
@deal.ensure(_SOURCE_CHECKS[11], message="Radon covers direct module classes")
# Every directly declared function is included.
@deal.ensure(
    _SOURCE_CHECKS[10], message="Radon covers direct module functions"
)
# Every inventory item corresponds to source syntax.
@deal.ensure(_SOURCE_CHECKS[9], message="Radon identities backed by source")
# Reconciliation does not depend on CLI ordering.
@deal.ensure(_SOURCE_CHECKS[8], message="Radon source inventory sorted")
# Do not silently duplicate a declaration.
@deal.ensure(_SOURCE_CHECKS[7], message="Radon source positions unique")
# Preserve legal zero-based columns.
@deal.ensure(_SOURCE_CHECKS[6], message="Radon source columns nonnegative")
# Preserve legal one-based lines.
@deal.ensure(_SOURCE_CHECKS[5], message="Radon source lines positive")
# Preserve Python declaration names.
@deal.ensure(_SOURCE_CHECKS[4], message="Radon declaration names valid")
# Retain the three supported outer block categories.
@deal.ensure(_SOURCE_CHECKS[3], message="Radon source block categories")
# Return actual typed block identities.
@deal.ensure(_SOURCE_CHECKS[2], message="Radon source identities typed")
# The returned independent inventory is immutable.
@deal.ensure(_SOURCE_CHECKS[1], message="Radon source inventory immutable")
# Start with the complete parsed module.
@deal.pre(_SOURCE_CHECKS[0], message="Radon source is a parsed module")
# Derive outer blocks by declaration depth, including conditional definitions.
def radon_source_blocks(tree: ast.Module) -> tuple[SourceBlock, ...]:
    """Identify outer functions/classes/methods, excluding nested copies."""
    pending: list[tuple[ast.AST, str]] = [(tree, "function")]
    blocks: list[SourceBlock] = []
    while pending:
        node, kind = pending.pop()
        if isinstance(node, FUNCTIONS):
            blocks.append(
                SourceBlock(kind, node.name, node.lineno, node.col_offset)
            )
        elif isinstance(node, ast.ClassDef):
            if kind == "function":
                blocks.append(SourceBlock(
                    "class", node.name, node.lineno, node.col_offset
                ))
                pending.extend((child, "method") for child in node.body)
        else:
            pending.extend(
                (child, kind) for child in ast.iter_child_nodes(node)
            )
    return tuple(sorted(blocks))


class _RecordsSpec(TypedDict):
    """Original JSON report and its immutable measured block records."""

    payload: dict[str, object]
    result: tuple[RadonBlock, ...]


_RECORDS_CHECKS: tuple[Callable[[_RecordsSpec], bool], ...] = (
    # The report contains file groups.
    lambda _: isinstance(cast(object, _["payload"]), dict),
    # Keep an immutable sequence of measurements.
    lambda _: isinstance(cast(object, _["result"]), tuple),
    # Every outer report entry has a corresponding result.
    lambda _: len(_["result"]) == sum(
        len(report_value(rows, ReportRecords))
        for rows in _["payload"].values()
    ),
    # Preserve the actual path for every record, including order.
    lambda _: tuple(b.path for b in _["result"]) == tuple(
        str(Path(p)) for p, rows in _["payload"].items()
        for _row in report_value(rows, ReportRecords)
    ),
    # Preserve each recorded declaration kind.
    lambda _: tuple(b.identity.kind for b in _["result"]) == tuple(
        report_value(row["type"], str) for rows in _["payload"].values()
        for row in report_value(rows, ReportRecords)
    ),
    # Preserve each recorded declaration name.
    lambda _: tuple(b.identity.name for b in _["result"]) == tuple(
        report_value(row["name"], str) for rows in _["payload"].values()
        for row in report_value(rows, ReportRecords)
    ),
    # Preserve the original line number.
    lambda _: tuple(b.identity.line for b in _["result"]) == tuple(
        report_value(row["lineno"], int) for rows in _["payload"].values()
        for row in report_value(rows, ReportRecords)
    ),
    # Preserve the original column number.
    lambda _: tuple(b.identity.column for b in _["result"]) == tuple(
        report_value(row["col_offset"], int)
        for rows in _["payload"].values()
        for row in report_value(rows, ReportRecords)
    ),
    # Preserve every actual numeric score.
    lambda _: tuple(b.complexity for b in _["result"]) == tuple(
        report_value(row["complexity"], int) for rows in _["payload"].values()
        for row in report_value(rows, ReportRecords)
    ),
    # Preserve every actual letter grade.
    lambda _: tuple(b.grade for b in _["result"]) == tuple(
        report_value(row["rank"], str) for rows in _["payload"].values()
        for row in report_value(rows, ReportRecords)
    ),
    # Only known outer categories are measurements.
    lambda _: all(
        b.identity.kind in ("class", "method", "function")
        for b in _["result"]
    ),
    # The reported declaration name is an identifier.
    lambda _: all(b.identity.name.isidentifier() for b in _["result"]),
    # The line must identify a real source line.
    lambda _: all(b.identity.line > 0 for b in _["result"]),
    # A block has at least unit complexity.
    lambda _: all(b.complexity > 0 for b in _["result"]),
    # Complete grade boundaries, not merely above/below ten.
    lambda _: all(
        b.grade == "ABCDEF"[sum(b.complexity > x for x in GRADE_LIMITS)]
        for b in _["result"]
    ),
)


# Parse supplied JSON without side effects.
@deal.has()
# Malformed records must fail, even without independent scope evidence.
@deal.raises(TypeError, ValueError, KeyError)
# All exact grade boundaries are checked.
@deal.ensure(_RECORDS_CHECKS[14], message="Radon record exact grade")
# All block complexity scores are positive.
@deal.ensure(_RECORDS_CHECKS[13], message="Radon record positive score")
# Preserve usable source line coordinates.
@deal.ensure(_RECORDS_CHECKS[12], message="Radon record positive line")
# Every name is syntactically valid.
@deal.ensure(_RECORDS_CHECKS[11], message="Radon record valid name")
# Retain only named outer categories.
@deal.ensure(_RECORDS_CHECKS[10], message="Radon record valid kind")
# Preserve actual report grades.
@deal.ensure(_RECORDS_CHECKS[9], message="Radon record observed grade")
# Preserve actual numeric measurements.
@deal.ensure(_RECORDS_CHECKS[8], message="Radon record observed score")
# Retain native source columns.
@deal.ensure(_RECORDS_CHECKS[7], message="Radon record observed column")
# Retain one-based source lines.
@deal.ensure(_RECORDS_CHECKS[6], message="Radon record observed line")
# Retain declaration names.
@deal.ensure(_RECORDS_CHECKS[5], message="Radon record observed name")
# Retain declaration categories.
@deal.ensure(_RECORDS_CHECKS[4], message="Radon record observed kind")
# Retain normalized file identities for every record.
@deal.ensure(_RECORDS_CHECKS[3], message="Radon record observed path")
# Account for every outer record.
@deal.ensure(_RECORDS_CHECKS[2], message="Radon record count")
# Keep immutable measurement evidence.
@deal.ensure(_RECORDS_CHECKS[1], message="Radon record immutable sequence")
# Require a valid JSON report root.
@deal.pre(_RECORDS_CHECKS[0], message="Radon records from JSON object")
# Read all outer records without counting class-method copies.
def radon_report_blocks(payload: dict[str, object]) -> tuple[RadonBlock, ...]:
    """Read named scores and require their exact pinned grade interval."""
    blocks = tuple(
        RadonBlock(
            str(Path(p)), SourceBlock(
                report_value(row["type"], str), report_value(row["name"], str),
                report_value(row["lineno"], int),
                report_value(row["col_offset"], int),
            ),
            report_value(row["complexity"], int),
            report_value(row["rank"], str),
        )
        for p, records in payload.items()
        for row in report_value(records, ReportRecords)
    )
    if any(
        b.complexity < 1 or b.identity.line < 1
        or b.identity.kind not in ("class", "function", "method")
        or not b.identity.name.isidentifier()
        or b.grade != "ABCDEF"[sum(b.complexity > x for x in GRADE_LIMITS)]
        for b in blocks
    ):
        raise ValueError("Radon invalid block identity or exact grade")
    return blocks


class _EvidenceSpec(TypedDict):
    """Raw measurements, independent expected identities and receipt."""

    payload: dict[str, object]
    expected: dict[str, tuple[SourceBlock, ...]]
    result: RadonEvidence


_EVIDENCE_CHECKS: tuple[Callable[[_EvidenceSpec], bool], ...] = (
    # The raw report root is a JSON object.
    lambda _: isinstance(cast(object, _["payload"]), dict),
    # Independent expected scope is a mapping of source paths.
    lambda _: isinstance(cast(object, _["expected"]), dict),
    # A nonempty requested scope is required even if there are no blocks.
    lambda _: bool(_["expected"]),
    # The exact source path keys are native relative Python filenames.
    lambda _: all(
        str(Path(p)) == p and Path(p).suffix == ".py"
        and not Path(p).is_absolute() and ".." not in Path(p).parts
        for p in _["expected"]
    ),
    # Retain reported source paths and order, not invented path counts.
    lambda _: _["result"].paths == tuple(str(Path(p)) for p in _["payload"]),
    # Only files with outer declaration blocks appear in pinned Radon JSON.
    lambda _: set(_["result"].paths) == {
        p for p, blocks in _["expected"].items() if blocks
    },
    # Reject duplicate normalized path aliases.
    lambda _: len(set(_["result"].paths)) == len(_["result"].paths),
    # Preserve the original number of outer records.
    lambda _: len(_["result"].blocks) == sum(
        len(report_value(records, ReportRecords))
        for records in _["payload"].values()
    ),
    # Exact path, name, line, column and category inventory is independent.
    lambda _: Counter((b.path, b.identity) for b in _["result"].blocks)
    == Counter((p, b) for p, blocks in _["expected"].items() for b in blocks),
    # Preserve all of the original reported complexity scores.
    lambda _: tuple(b.complexity for b in _["result"].blocks) == tuple(
        report_value(record["complexity"], int)
        for records in _["payload"].values()
        for record in report_value(records, ReportRecords)
    ),
    # Preserve the reported letter grades in CLI order.
    lambda _: tuple(b.grade for b in _["result"].blocks) == tuple(
        report_value(record["rank"], str)
        for records in _["payload"].values()
        for record in report_value(records, ReportRecords)
    ),
    # Complexity scores for source blocks must be positive.
    lambda _: all(b.complexity > 0 for b in _["result"].blocks),
    # Every exact grade corresponds to the pinned numeric intervals.
    lambda _: all(
        b.grade == "ABCDEF"[sum(b.complexity > x for x in GRADE_LIMITS)]
        for b in _["result"].blocks
    ),
    # Count the original C-F review policy, not the number of files.
    lambda _: _["result"].findings == sum(
        b.grade in "CDEF" for b in _["result"].blocks
    ),
    # Independently count the numerical complexity threshold.
    lambda _: _["result"].findings == sum(
        b.complexity > 10 for b in _["result"].blocks
    ),
)


# Validate supplied evidence using pure operations.
@deal.has()
# Reject invalid JSON schema, coverage or score values.
@deal.raises(TypeError, ValueError, KeyError)
# Preserve the previous numerical review boundary.
@deal.ensure(_EVIDENCE_CHECKS[14], message="Radon numerical review count")
# Count C-F outer blocks without nested duplication.
@deal.ensure(_EVIDENCE_CHECKS[13], message="Radon grade review count")
# Verify all exact grade intervals.
@deal.ensure(_EVIDENCE_CHECKS[12], message="Radon exact grade intervals")
# Zero or negative complexity cannot describe a block.
@deal.ensure(_EVIDENCE_CHECKS[11], message="Radon positive complexity")
# Preserve observed raw grades.
@deal.ensure(_EVIDENCE_CHECKS[10], message="Radon grades observed")
# Preserve observed raw complexity values.
@deal.ensure(_EVIDENCE_CHECKS[9], message="Radon scores observed")
# Independently verify every declaration identity.
@deal.ensure(_EVIDENCE_CHECKS[8], message="Radon exact block inventory")
# Do not collapse or add reported records.
@deal.ensure(_EVIDENCE_CHECKS[7], message="Radon outer record count")
# Each normalized report path must be unique.
@deal.ensure(_EVIDENCE_CHECKS[6], message="Radon paths unique")
# Verify the precise expected nonempty scope.
@deal.ensure(_EVIDENCE_CHECKS[5], message="Radon exact file coverage")
# Retain reported normalized paths in order.
@deal.ensure(_EVIDENCE_CHECKS[4], message="Radon report paths observed")
# Expected filenames are canonical source paths.
@deal.pre(_EVIDENCE_CHECKS[3], message="Radon canonical requested paths")
# A report cannot establish coverage without requested files.
@deal.pre(_EVIDENCE_CHECKS[2], message="Radon requested files nonempty")
# Independent source evidence is provided as a mapping.
@deal.pre(_EVIDENCE_CHECKS[1], message="Radon expected inventory mapping")
# The report root is a JSON object.
@deal.pre(_EVIDENCE_CHECKS[0], message="Radon JSON object")
# Reconcile the analyzer's actual scores with a separate source inventory.
def radon_evidence(
    payload: dict[str, object], expected: dict[str, tuple[SourceBlock, ...]]
) -> RadonEvidence:
    """Reject omitted, substituted or duplicate declarations and bad grades."""
    paths = tuple(str(Path(p)) for p in payload)
    nonempty = {p for p, blocks in expected.items() if blocks}
    if Counter(paths) != Counter(nonempty):
        raise ValueError("Radon does not cover exact requested files")
    blocks = radon_report_blocks(payload)
    if Counter((b.path, b.identity) for b in blocks) != Counter(
        (p, b) for p, entries in expected.items() for b in entries
    ):
        raise ValueError("Radon does not cover exact source declarations")
    return RadonEvidence(paths, blocks, sum(b.complexity > 10 for b in blocks))
