# One selected native Qt/QScintilla binding and shared enum compatibility.

"""Select one complete Qt/QScintilla binding and share its native types.

Keeping this compatibility boundary separate prevents the editor and keyboard
policy from detecting or importing different Qt versions in one process.
"""

from typing import TYPE_CHECKING, TypeVar, cast

# Check the Scintilla binding first. Qt6 itself may be installed without
# QScintilla, in which case the application must use Qt5 consistently.
# The primary static-analysis target is Debian's PyQt5 SIP stubs.
# Runtime still prefers a complete PyQt6 installation.
if TYPE_CHECKING:
    from PyQt5 import Qsci, QtCore, QtGui, QtWidgets, sip
else:
    try:
        from PyQt6 import Qsci, QtCore, QtGui, QtWidgets, sip
    except ImportError:
        from PyQt5 import Qsci, QtCore, QtGui, QtWidgets, sip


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


# Resolve once at the binding boundary and reject attributes that are not
# native enum values.
def native_enum_member(
    enum_type: type[_NativeEnum], name: str
) -> _NativeEnum:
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
    ModifierFlags = type(NO_MODIFIER) | type(
        NO_MODIFIER | Mod.ShiftModifier
    )
