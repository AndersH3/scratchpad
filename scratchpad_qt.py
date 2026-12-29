# One selected native Qt/QScintilla binding and shared enum compatibility.

"""Select one complete Qt/QScintilla binding and share its native types.

Keeping this compatibility boundary separate prevents the editor and keyboard
policy from detecting or importing different Qt versions in one process.
"""

from collections.abc import Callable
from typing import TYPE_CHECKING, TypedDict, TypeVar, cast

import scratchpad_contracts as deal

# Check the Scintilla binding first. Qt6 itself may be installed without
# QScintilla, in which case the application must use Qt5 consistently.
# The primary static-analysis target is Debian's PyQt5 SIP stubs.
# Runtime still prefers a complete PyQt6 installation.
if TYPE_CHECKING:
    from PyQt5 import Qsci, QtCore, QtGui, QtWidgets, sip
else:
    try:
        from PyQt6 import Qsci, QtCore, QtGui, QtWidgets, sip
    except ImportError as qt6_error:
        try:
            from PyQt5 import Qsci, QtCore, QtGui, QtWidgets, sip
        except ImportError as qt5_error:
            # Both bindings must include the matching QScintilla extension.
            # Keep both failures visible rather than diagnosing only PyQt5.
            raise ImportError(
                "Scratchpad needs PyQt6 + QScintilla or PyQt5 + QScintilla. "
                + "On Fedora/SecureBlue install python3-qscintilla-qt6; "
                + "on Debian install python3-pyqt5.qsci. "
                + f"Qt6 import: {qt6_error}; Qt5 import: {qt5_error}"
            ) from qt5_error


__all__ = [
    "Event", "Key", "Mod", "Qsci", "Qt",
    "QtCore", "QtGui", "QtWidgets", "S", "sip",
]

Qt = QtCore.Qt
Key = Qt.Key
Mod = Qt.KeyboardModifier
Event = QtCore.QEvent.Type
S = Qsci.QsciScintillaBase


_NativeEnum = TypeVar("_NativeEnum")


class _NativeEnumMemberChecks(TypedDict):
    """Typed checks for native_enum_member."""

    p_01: Callable[[object, object], bool]
    p_02: Callable[[object, object], bool]
    p_03: Callable[[type[object], str], bool]
    p_04: Callable[[type[object], str, object], bool]


_NATIVE_ENUM_MEMBER_CHECKS: _NativeEnumMemberChecks = {
    # Native enum lookup receives a type.
    "p_01": lambda enum_type, name: isinstance(enum_type, type),
    # Native enum name is a string.
    "p_02": lambda enum_type, name: isinstance(name, str),
    # Native enum name is nonempty.
    "p_03": lambda enum_type, name: bool(name),
    # Resolved value belongs to the requested native type.
    "p_04": lambda enum_type, name, result: isinstance(result, enum_type),
}


# Declare the expected exception types for this input domain.
@deal.raises(AttributeError, TypeError)
# Native enum name is nonempty.
@deal.pre(
    _NATIVE_ENUM_MEMBER_CHECKS["p_03"], message="native enum name is nonempty"
)
# Native enum name is a string.
@deal.pre(
    _NATIVE_ENUM_MEMBER_CHECKS["p_02"], message="native enum name is a string"
)
# Native enum lookup receives a type.
@deal.pre(
    _NATIVE_ENUM_MEMBER_CHECKS["p_01"],
    message="native enum lookup receives a type",
)
# Resolved value belongs to the requested native type.
@deal.ensure(
    _NATIVE_ENUM_MEMBER_CHECKS["p_04"],
    message="resolved value belongs to the requested native type",
)
# Resolve once at the binding boundary and reject attributes that are not
# native enum values.
def native_enum_member(enum_type: type[_NativeEnum], name: str) -> _NativeEnum:
    """Read and validate an actual SIP/native enum member by its name.

    Some compiled Qt bindings expose members that Astroid cannot infer,
    particularly when both Qt generations are installed. Resolve the
    member once at the compatibility boundary and keep its native type.
    Missing members or incompatible objects still fail at startup.
    """
    member = cast(object, getattr(enum_type, name))
    if not isinstance(member, enum_type):
        raise TypeError(f"{enum_type.__name__}.{name} has unexpected type")
    return member


NO_MODIFIER = native_enum_member(Mod, "NoModifier")
NO_FOCUS = native_enum_member(Qt.FocusPolicy, "NoFocus")
STRONG_FOCUS = native_enum_member(Qt.FocusPolicy, "StrongFocus")

if TYPE_CHECKING:
    ModifierFlags = Mod | QtCore.Qt.KeyboardModifiers
else:
    ModifierFlags = type(NO_MODIFIER) | type(NO_MODIFIER | Mod.ShiftModifier)
