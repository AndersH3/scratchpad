# Exact source identity and previously approved Qt naming diagnostics.

"""Keep callback lookup and diagnostic classification separate from reports."""

import ast
import re
from collections.abc import Callable
from operator import is_
from typing import TypedDict, cast

import scratchpad_contracts as deal


class _CallbackLineSpec(TypedDict):
    """Arguments and AST-derived location of the approved callback."""

    source: str
    result: int | None


_CALLBACK_LINE_CHECKS: tuple[Callable[[_CallbackLineSpec], bool], ...] = (
    # Source is text, never an arbitrary compiled object.
    lambda _: isinstance(cast(object, _["source"]), str),
    # A location is an exact integer or the absent sentinel.
    lambda _: _["result"] is None or is_(type(_["result"]), int),
    # A returned location is inside the supplied source.
    lambda _: (
        _["result"] is None
        or 1 <= _["result"] <= len(_["source"].splitlines())
    ),
    # No top-level Editor class means no approved callback.
    lambda _: (
        _["result"] is None
        or any(
            isinstance(node, ast.ClassDef) and node.name == "Editor"
            for node in ast.parse(_["source"]).body
        )
    ),
    # Multiple top-level Editor classes make the location ambiguous.
    lambda _: (
        _["result"] is None
        or sum(
            isinstance(node, ast.ClassDef) and node.name == "Editor"
            for node in ast.parse(_["source"]).body
        )
        <= 1
    ),
    # The matching name must be a direct class member, not a nested function.
    lambda _: (
        _["result"] is None
        or any(
            isinstance(method, ast.FunctionDef)
            and method.name == "eventFilter"
            for node in ast.parse(_["source"]).body
            if isinstance(node, ast.ClassDef) and node.name == "Editor"
            for method in node.body
        )
    ),
    # No overloaded or redeclared callback may share the exception.
    lambda _: (
        _["result"] is None
        or all(
            sum(
                isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef))
                and method.name == "eventFilter"
                for method in node.body
            )
            == 1
            for node in ast.parse(_["source"]).body
            if isinstance(node, ast.ClassDef) and node.name == "Editor"
        )
    ),
    # The exact bare override decorator must belong to this direct method.
    lambda _: (
        _["result"] is None
        or any(
            isinstance(method, ast.FunctionDef)
            and method.name == "eventFilter"
            and any(
                isinstance(dec, ast.Name) and dec.id == "override"
                for dec in method.decorator_list
            )
            for node in ast.parse(_["source"]).body
            if isinstance(node, ast.ClassDef) and node.name == "Editor"
            for method in node.body
        )
    ),
    # The reported location is the method definition, not a decorator.
    lambda _: (
        _["result"] is None
        or any(
            isinstance(method, ast.FunctionDef)
            and method.name == "eventFilter"
            and method.lineno == _["result"]
            for node in ast.parse(_["source"]).body
            if isinstance(node, ast.ClassDef) and node.name == "Editor"
            for method in node.body
        )
    ),
    # An unambiguous direct overridden sync callback must be located.
    lambda _: (
        len(
            classes := [
                node
                for node in ast.parse(_["source"]).body
                if isinstance(node, ast.ClassDef) and node.name == "Editor"
            ]
        )
        != 1
        or len(
            methods := [
                method
                for method in classes[0].body
                if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef))
                and method.name == "eventFilter"
            ]
        )
        != 1
        or not isinstance(methods[0], ast.FunctionDef)
        or sum(
            isinstance(dec, ast.Name) and dec.id == "override"
            for dec in methods[0].decorator_list
        )
        != 1
        or _["result"] == methods[0].lineno
    ),
    # Empty source or a comment-only module cannot define a callback.
    lambda _: bool(ast.parse(_["source"]).body) or _["result"] is None,
    # A synchronous definition is required; an async replacement is not Qt's
    # hook.
    lambda _: (
        _["result"] is None
        or not any(
            isinstance(method, ast.AsyncFunctionDef)
            and method.name == "eventFilter"
            for node in ast.parse(_["source"]).body
            if isinstance(node, ast.ClassDef) and node.name == "Editor"
            for method in node.body
        )
    ),
    # A successful callback has exactly one explicit override decorator.
    lambda _: (
        _["result"] is None
        or all(
            sum(
                isinstance(dec, ast.Name) and dec.id == "override"
                for dec in method.decorator_list
            )
            == 1
            for node in ast.parse(_["source"]).body
            if isinstance(node, ast.ClassDef) and node.name == "Editor"
            for method in node.body
            if isinstance(method, ast.FunctionDef)
            and method.name == "eventFilter"
        )
    ),
)


# Parsing is pure; no file lookup or execution of the source is performed.
@deal.has()
# Invalid Python input reports its normal parser failure.
@deal.raises(SyntaxError, ValueError)
# Duplicate override decorators make the naming exception ambiguous.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[12], message="exactly one override decorator"
)
# async callback is not the Qt hook.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[11], message="async callback is not the Qt hook"
)
# empty AST has no callback.
@deal.ensure(_CALLBACK_LINE_CHECKS[10], message="empty AST has no callback")
# unambiguous overridden callback is located.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[9],
    message="unambiguous overridden callback is located",
)
# location is the definition line.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[8], message="location is the definition line"
)
# exact override belongs to callback.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[7], message="exact override belongs to callback"
)
# duplicate callback declarations are ambiguous.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[6],
    message="duplicate callback declarations are ambiguous",
)
# callback is a direct class member.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[5], message="callback is a direct class member"
)
# multiple Editor classes are ambiguous.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[4], message="multiple Editor classes are ambiguous"
)
# no Editor class means no callback.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[3], message="no Editor class means no callback"
)
# callback location is within source.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[2], message="callback location is within source"
)
# callback location is exact integer or absent.
@deal.ensure(
    _CALLBACK_LINE_CHECKS[1],
    message="callback location is exact integer or absent",
)
# Only source text is accepted.
@deal.pre(_CALLBACK_LINE_CHECKS[0], message="source is text")
# Find the one eligible direct method; never choose between duplicates.
def callback_line(source: str) -> int | None:
    """Locate a unique overridden synchronous Editor.eventFilter method."""
    editors: list[ast.ClassDef] = []
    for node in ast.parse(source).body:
        match node:
            case ast.ClassDef(name="Editor"):
                editors.append(node)
            case _:
                pass
    if len(editors) != 1:
        return None
    # Synchronous and asynchronous declarations both contribute to ambiguity.
    methods: list[ast.FunctionDef | ast.AsyncFunctionDef] = []
    for method in editors[0].body:
        match method:
            case ast.FunctionDef(name="eventFilter") | ast.AsyncFunctionDef(
                name="eventFilter"
            ):
                methods.append(method)
            case _:
                pass
    match methods:
        case [ast.FunctionDef(lineno=line, decorator_list=decorators)]:
            if sum(
                isinstance(dec, ast.Name) and dec.id == "override"
                for dec in decorators
            ) == 1:
                return line
        case _:
            pass
    return None


class _ApprovedPylintSpec(TypedDict):
    """Deal argument namespace for approved_pylint."""

    item: dict[str, object]
    line: int | None
    result: bool


_APPROVED_PYLINT_CHECKS: tuple[Callable[[_ApprovedPylintSpec], bool], ...] = (
    # Require item to be dict.
    lambda _: isinstance(cast(object, _["item"]), dict),
    # Callback location is absent or a positive source line.
    lambda _: (
        _["line"] is None or (is_(type(_["line"]), int) and _["line"] > 0)
    ),
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # An absent source location approves no finding.
    lambda _: _["line"] is not None or not _["result"],
    # Only the Qt editor path can be approved.
    lambda _: (
        _["item"].get("path") == "scratchpad_editor.py" or not _["result"]
    ),
    # Only the required callback can be approved.
    lambda _: _["item"].get("obj") == "Editor.eventFilter" or not _["result"],
    # Other diagnostic identifiers cannot be approved.
    lambda _: _["item"].get("messageId") == "C0103" or not _["result"],
    # Other source locations cannot be approved.
    lambda _: _["item"].get("line") == _["line"] or not _["result"],
    # Only invalid-name symbol can be approved.
    lambda _: not _["result"] or _["item"].get("symbol") == "invalid-name",
    # Only convention diagnostic can be approved.
    lambda _: not _["result"] or _["item"].get("type") == "convention",
    # Only exact callback naming text is approved.
    lambda _: (
        not _["result"]
        or _["item"].get("message")
        == (
            'Method name "eventFilter" doesn\'t conform to snake_case '
            "naming style"
        )
    ),
    # Diagnostic location cannot be a Boolean.
    lambda _: not _["result"] or is_(type(_["item"].get("line")), int),
    # Complete approved diagnostic identity must match.
    lambda _: (
        _["result"]
        or _["line"] is None
        or not (
            all(
                _["item"].get(name) == expected
                for name, expected in (
                    ("path", "scratchpad_editor.py"),
                    ("obj", "Editor.eventFilter"),
                    ("messageId", "C0103"),
                    ("symbol", "invalid-name"),
                    ("type", "convention"),
                    (
                        "message",
                        (
                            'Method name "eventFilter" doesn\'t conform '
                            "to snake_case naming style"
                        ),
                    ),
                    ("line", _["line"]),
                )
            )
            and is_(type(_["item"].get("line")), int)
        )
    ),
)


# Only invalid-name symbol can be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[8],
    message="only invalid-name symbol can be approved",
)
# Only convention diagnostic can be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[9],
    message="only convention diagnostic can be approved",
)
# Only exact callback naming text is approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[10],
    message="only exact callback naming text is approved",
)
# Diagnostic location cannot be a Boolean.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[11],
    message="diagnostic location cannot be a Boolean",
)
# Complete approved diagnostic identity must match.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[12],
    message="complete approved diagnostic identity must match",
)
# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# Other source locations cannot be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[7],
    message="other source locations cannot be approved",
)
# Other diagnostic identifiers cannot be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[6],
    message="other diagnostic identifiers cannot be approved",
)
# Only the required callback can be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[5],
    message="only the required callback can be approved",
)
# Only the Qt editor path can be approved.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[4],
    message="only the qt editor path can be approved",
)
# An absent source location approves no finding.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[3],
    message="an absent source location approves no finding",
)
# Return an actual Boolean.
@deal.ensure(
    _APPROVED_PYLINT_CHECKS[2],
    message="return an actual boolean",
)
# Callback location is absent or a positive source line.
@deal.pre(
    _APPROVED_PYLINT_CHECKS[1],
    message="callback location is absent or a positive source line",
)
# Require item to be dict.
@deal.pre(
    _APPROVED_PYLINT_CHECKS[0],
    message="require item to be dict",
)
# Require the complete approved finding identity before accepting its raw
# diagnostic.
def approved_pylint(item: dict[str, object], line: int | None) -> bool:
    """Accept the exact required naming diagnostic, not other methods."""
    return (
        line is not None
        and item.get("path") == "scratchpad_editor.py"
        and item.get("obj") == "Editor.eventFilter"
        and item.get("messageId") == "C0103"
        and item.get("symbol") == "invalid-name"
        and item.get("type") == "convention"
        and item.get("message")
        == (
            'Method name "eventFilter" doesn\'t conform to snake_case '
            "naming style"
        )
        and is_(type(item.get("line")), int)
        and item.get("line") == line
    )


# Match Flake8's configured output format without accepting arbitrary columns,
# embedded lines or a suffix of a different diagnostic.
_FLAKE8_MESSAGE = "N802 function name 'eventFilter' should be lowercase"
_FLAKE8_CALLBACK = re.compile(
    r"scratchpad_editor\.py:(?P<line>[1-9][0-9]*):[1-9][0-9]*: "
    + re.escape(_FLAKE8_MESSAGE)
)


class _ApprovedFlake8Spec(TypedDict):
    """An exact textual diagnostic and the AST-derived source line."""

    item: str
    line: int | None
    result: bool


_APPROVED_FLAKE8_CHECKS: tuple[Callable[[_ApprovedFlake8Spec], bool], ...] = (
    # Input is a single reported text value.
    lambda _: isinstance(cast(object, _["item"]), str),
    # Callback source location is absent or a positive exact integer.
    lambda _: (
        _["line"] is None or (is_(type(_["line"]), int) and _["line"] > 0)
    ),
    # Accept/reject decision is Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # No AST callback means no approved diagnostic.
    lambda _: _["line"] is not None or not _["result"],
    # There are exactly four colon-delimited fields.
    lambda _: not _["result"] or len(_["item"].split(":")) == 4,
    # The diagnostic must belong to this exact module path.
    lambda _: (
        not _["result"] or _["item"].split(":")[0] == "scratchpad_editor.py"
    ),
    # Its row must be the AST-derived definition line, with canonical digits.
    lambda _: not _["result"] or _["item"].split(":")[1] == str(_["line"]),
    # Its column must be ASCII decimal rather than arbitrary text.
    lambda _: (
        not _["result"]
        or ((col := _["item"].split(":")[2]).isascii() and col.isdecimal())
    ),
    # Column numbering starts at one, with no sign or leading zero.
    lambda _: (
        not _["result"]
        or _["item"].split(":")[2].startswith(tuple("123456789"))
    ),
    # Accept only the specific naming rule, not a matching suffix.
    lambda _: (
        not _["result"] or _["item"].split(":")[3].split(" ", 2)[1] == "N802"
    ),
    # The diagnostic text identifies this exact Qt-required method name.
    lambda _: (
        not _["result"]
        or _["item"].split(":")[3].partition(" N802 ")[2]
        == "function name 'eventFilter' should be lowercase"
    ),
    # No leading junk may precede the diagnostic code inside its field.
    lambda _: not _["result"] or _["item"].split(":")[3].startswith(" "),
    # A diagnostic containing a line separator cannot be a single finding.
    lambda _: not _["result"] or len(_["item"].splitlines()) == 1,
    # Every well-formed exact diagnostic at the current source line is
    # approved.
    lambda _: (
        _["result"]
        or _["line"] is None
        or not (
            len(fields := _["item"].split(":")) == 4
            and fields[0] == "scratchpad_editor.py"
            and fields[1] == str(_["line"])
            and fields[2].isascii()
            and fields[2].isdecimal()
            and fields[2][0] in "123456789"
            and fields[3] == " " + _FLAKE8_MESSAGE
        )
    ),
)


# This is only textual classification; no tool is invoked.
@deal.has()
# The regular expression accepts or rejects every supplied string normally.
@deal.raises()
# exact well formed callback diagnostic is approved.
@deal.ensure(
    _APPROVED_FLAKE8_CHECKS[13],
    message="exact well formed callback diagnostic is approved",
)
# one diagnostic line only.
@deal.ensure(_APPROVED_FLAKE8_CHECKS[12], message="one diagnostic line only")
# diagnostic code has no leading junk.
@deal.ensure(
    _APPROVED_FLAKE8_CHECKS[11], message="diagnostic code has no leading junk"
)
# diagnostic identifies exact Qt method.
@deal.ensure(
    _APPROVED_FLAKE8_CHECKS[10],
    message="diagnostic identifies exact Qt method",
)
# diagnostic rule is N802.
@deal.ensure(_APPROVED_FLAKE8_CHECKS[9], message="diagnostic rule is N802")
# column has canonical positive numbering.
@deal.ensure(
    _APPROVED_FLAKE8_CHECKS[8],
    message="column has canonical positive numbering",
)
# column is ASCII decimal.
@deal.ensure(_APPROVED_FLAKE8_CHECKS[7], message="column is ASCII decimal")
# definition row matches AST.
@deal.ensure(_APPROVED_FLAKE8_CHECKS[6], message="definition row matches AST")
# exact diagnostic module path.
@deal.ensure(
    _APPROVED_FLAKE8_CHECKS[5], message="exact diagnostic module path"
)
# exact four diagnostic fields.
@deal.ensure(
    _APPROVED_FLAKE8_CHECKS[4], message="exact four diagnostic fields"
)
# missing callback approves nothing.
@deal.ensure(
    _APPROVED_FLAKE8_CHECKS[3], message="missing callback approves nothing"
)
# explicit Boolean approval.
@deal.ensure(_APPROVED_FLAKE8_CHECKS[2], message="explicit Boolean approval")
# The source locator must be meaningful.
@deal.pre(
    _APPROVED_FLAKE8_CHECKS[1], message="callback line is positive or absent"
)
# Diagnostic is textual, not an arbitrary object.
@deal.pre(_APPROVED_FLAKE8_CHECKS[0], message="diagnostic is text")
# Approve only the entire exact finding, including valid location fields.
def approved_flake8(item: str, line: int | None) -> bool:
    """Match the exact exception, rejecting malformed textual findings."""
    match = _FLAKE8_CALLBACK.fullmatch(item)
    return (
        line is not None and match is not None and match["line"] == str(line)
    )
