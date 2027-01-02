# One selected native Qt/QScintilla binding and shared enum compatibility.

"""Select one complete Qt/QScintilla binding and share its native types.

Keeping this compatibility boundary separate prevents the editor and keyboard
policy from detecting or importing different Qt versions in one process.
"""

from collections.abc import Callable
from enum import Enum
from operator import index, is_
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
                + "on Ubuntu (including ARM64) or Debian install "
                + "python3-pyqt5.qsci or python3-pyqt6.qsci. "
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


class _NativeEnumArgs(TypedDict):
    """Lookup inputs, optional semantic integer and actual native result."""

    enum_type: type[object]
    name: str
    expected_value: int | None
    result: object


_NATIVE_ENUM_MEMBER_CHECKS: tuple[Callable[[_NativeEnumArgs], bool], ...] = (
    # Native enum lookup receives a type.
    lambda _: isinstance(cast(object, _["enum_type"]), type),
    # Native enum name is a string.
    lambda _: isinstance(cast(object, _["name"]), str),
    # Native enum name is nonempty.
    lambda _: bool(_["name"]),
    # Resolved value belongs to the requested native type.
    lambda _: isinstance(_["result"], _["enum_type"]),
    # Python enums and SIP's integer-derived Qt5 enums are supported.
    lambda _: issubclass(_["enum_type"], (Enum, int)),
    # Python enum aliases resolve through the declared member table.
    lambda _: (
        not issubclass(enum_type := _["enum_type"], Enum)
        or enum_type.__members__.get(_["name"]) is _["result"]
    ),
    # The legacy named member may be freshly allocated by SIP. Compare its
    # exact underlying integer, not a potentially overloaded equality method.
    lambda _: (
        issubclass(_["enum_type"], Enum)
        or int.__int__(cast(int, _["result"])) == int.__int__(
            cast(int, getattr(_["enum_type"], _["name"])),
        )
    ),
    # A missing name cannot be reported for an existing declared member.
    lambda _: not hasattr(_["enum_type"], _["name"]),
    # An existing attribute is the wrong type or an undeclared Enum name.
    lambda _: (
        hasattr(enum_type := _["enum_type"], name := _["name"])
        and (
            not isinstance(getattr(enum_type, name), enum_type)
            or issubclass(enum_type, Enum)
            and name not in enum_type.__members__
        )
    ),
    # A legacy SIP lookup must return the actual named attribute's precise
    # type; an equal-valued subclass is not a substitute.
    lambda _: (
        issubclass(_["enum_type"], Enum)
        or is_(
            type(_["result"]),
            type(cast(object, getattr(_["enum_type"], _["name"]))),
        )
    ),
    # An optional expected native integer is exact, never a Boolean.
    lambda _: (
        _["expected_value"] is None or is_(type(_["expected_value"]), int)
    ),
    # If the caller states an integer invariant, preserve the native member
    # while independently checking its underlying numeric payload.
    lambda _: (
        _["expected_value"] is None
        or isinstance(
            raw := (cast(object, member.value)
                    if isinstance(member := _["result"], Enum) else member),
            int,
        )
        and int.__int__(raw) == _["expected_value"]
    ),
    # A declared member can fail its optional numeric invariant; missing or
    # nonmember attributes must retain the distinct earlier failure types.
    lambda _: (
        _["expected_value"] is not None
        and isinstance(
            member := (
                enum_type.__members__.get(_["name"])
                if issubclass(enum_type := _["enum_type"], Enum)
                else cast(object, getattr(enum_type, _["name"], None))
            ), enum_type,
        )
        and (
            not isinstance(
                raw := cast(object, member.value)
                if isinstance(member, Enum) else member, int,
            )
            or int.__int__(raw) != _["expected_value"]
        )
    ),
)


# Resolving a declared enum member has no external effects.
@deal.has()
# Declare the expected exception types for this input domain.
@deal.raises(AttributeError, TypeError, ValueError)
# A real member may contradict the stated numeric invariant.
@deal.reason(
    ValueError, _NATIVE_ENUM_MEMBER_CHECKS[12],
    message="declared member contradicts expected integer",
)
# Distinguish absent names from existing invalid attributes.
@deal.reason(
    AttributeError, _NATIVE_ENUM_MEMBER_CHECKS[7],
    message="missing native enum attribute",
)
# An invalid attribute must not be treated as an actual member.
@deal.reason(
    TypeError, _NATIVE_ENUM_MEMBER_CHECKS[8],
    message="existing attribute is not a native enum member",
)
# A supplied numeric invariant must be an exact integer.
@deal.pre(
    _NATIVE_ENUM_MEMBER_CHECKS[10], message="expected enum value is exact int"
)
# Native enum name is nonempty.
@deal.pre(
    _NATIVE_ENUM_MEMBER_CHECKS[2], message="native enum name is nonempty"
)
# Native enum name is a string.
@deal.pre(
    _NATIVE_ENUM_MEMBER_CHECKS[1], message="native enum name is a string"
)
# Only Python enums and Qt5's integer-derived native enums are accepted.
@deal.pre(
    _NATIVE_ENUM_MEMBER_CHECKS[4],
    message="lookup type is a Python or integer-derived native enum",
)
# Native enum lookup receives a type.
@deal.pre(
    _NATIVE_ENUM_MEMBER_CHECKS[0],
    message="native enum lookup receives a type",
)
# Verify a requested numeric invariant without replacing the native type.
@deal.ensure(
    _NATIVE_ENUM_MEMBER_CHECKS[11],
    message="native member matches expected int",
)
# Check the actual type of the named legacy attribute independently.
@deal.ensure(
    _NATIVE_ENUM_MEMBER_CHECKS[9], message="legacy native member exact type"
)
# The native Qt5 attribute must match the requested member.
@deal.ensure(
    _NATIVE_ENUM_MEMBER_CHECKS[6],
    message="legacy native enum value matches requested name",
)
# Python enum aliases retain their declared member identity.
@deal.ensure(
    _NATIVE_ENUM_MEMBER_CHECKS[5],
    message="Python enum value matches declared member",
)
# Resolved value belongs to the requested native type.
@deal.ensure(
    _NATIVE_ENUM_MEMBER_CHECKS[3],
    message="resolved value belongs to the requested native type",
)
# Resolve once at the binding boundary and reject attributes that are not
# native enum values.
def native_enum_member(
    enum_type: type[_NativeEnum], name: str, expected_value: int | None = None
) -> _NativeEnum:
    """Read and validate an actual SIP/native enum member by its name.

    Some compiled Qt bindings expose members that Astroid cannot infer,
    particularly when both Qt generations are installed. Resolve the
    member once at the compatibility boundary and keep its native type.
    Missing members or incompatible objects still fail at startup. An
    optional exact numeric invariant checks semantically important constants.
    """
    # Python's declared table resolves members and aliases directly. For a
    # missing name, preserve the public AttributeError/TypeError distinction.
    if issubclass(enum_type, Enum):
        if name in enum_type.__members__:
            member = cast(object, enum_type.__members__[name])
        else:
            _ = cast(object, getattr(enum_type, name))
            raise TypeError(
                f"{enum_type.__name__}.{name} is not a declared member"
            )
    else:
        member = cast(object, getattr(enum_type, name))
    if not isinstance(member, enum_type):
        raise TypeError(f"{enum_type.__name__}.{name} has unexpected type")
    if expected_value is not None:
        value = (
            cast(object, member.value) if isinstance(member, Enum) else member
        )
        if not isinstance(value, int) or index(value) != expected_value:
            raise ValueError(
                f"{enum_type.__name__}.{name} does not match expected integer"
            )
    return cast(_NativeEnum, member)


# A no-modifier mask and no-focus policy must both be native zero values.
NO_MODIFIER = native_enum_member(Mod, "NoModifier", 0)
NO_FOCUS = native_enum_member(Qt.FocusPolicy, "NoFocus", 0)
STRONG_FOCUS = native_enum_member(Qt.FocusPolicy, "StrongFocus")
STAY_ON_TOP = native_enum_member(Qt.WindowType, "WindowStaysOnTopHint")

if TYPE_CHECKING:
    ModifierFlags = Mod | QtCore.Qt.KeyboardModifiers
else:
    ModifierFlags = type(NO_MODIFIER) | type(NO_MODIFIER | Mod.ShiftModifier)
