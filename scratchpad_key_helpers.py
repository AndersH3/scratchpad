# Keyboard command tables and concrete shared lookup/classification helpers.
"""Native command identifiers and contracted small keyboard helpers."""

from __future__ import annotations

import unicodedata
from collections.abc import Callable
from enum import Enum
from typing import TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_qt import NO_MODIFIER, Key, Mod, ModifierFlags, S

__all__ = [
    "ACTIONS",
    "ARROWS",
    "ARROW_KEYS",
    "EDIT_KEYS",
    "KEYPAD_ARROW_DIGITS",
    "NAVIGATION",
    "SHORTCUTS",
    "_ALTGR",
    "_EMULATED_ALTGR",
    "_PLAIN",
    "_native_edit",
    "_native_navigation",
    "_ordinary_text",
    "_same_ascii_letter",
    "_shortcut",
    "enum_value",
]


# Ten editing commands; nine also have a keyboard binding.
ACTIONS = (
    ("cut", "Cut", Key.Key_X, Mod.ControlModifier, "Ctrl+X"),
    ("copy", "Copy", Key.Key_C, Mod.ControlModifier, "Ctrl+C"),
    ("paste", "Paste", Key.Key_V, Mod.ControlModifier, "Ctrl+V"),
    (
        "delete_selected",
        "Delete Selected",
        Key.Key_Delete,
        NO_MODIFIER,
        "Delete",
    ),
    (
        "backspace",
        "Delete Backwards",
        Key.Key_Backspace,
        NO_MODIFIER,
        "Backspace",
    ),
    ("delete_forward", "Delete Forward", None, None, "Mouse only"),
    ("select_all", "Select All", Key.Key_A, Mod.ControlModifier, "Ctrl+A"),
    (
        "invert_selection",
        "Invert Selection",
        Key.Key_I,
        Mod.ControlModifier,
        "Ctrl+I",
    ),
    (
        "swap_clipboard",
        "Swap Clipboard",
        Key.Key_X,
        cast(ModifierFlags, Mod.ControlModifier | Mod.ShiftModifier),
        "Ctrl+Shift+X",
    ),
    (
        "swap_selected",
        "Swap Selected",
        Key.Key_I,
        cast(ModifierFlags, Mod.ControlModifier | Mod.ShiftModifier),
        "Ctrl+Shift+I",
    ),
)


class _EnumValueChecks(TypedDict):
    """Typed checks for enum_value."""

    p_01: Callable[[object], bool]
    p_02: Callable[[Enum | int | ModifierFlags, object], bool]
    p_03: Callable[[Enum | int | ModifierFlags, int], bool]
    p_04: Callable[[Enum | int | ModifierFlags, int], bool]


_ENUM_VALUE_CHECKS: _EnumValueChecks = {
    # Integer conversion supports enum or native flag values.
    "p_01": lambda value: isinstance(value, (Enum, int, ModifierFlags)),
    # Converted key representation is integer-valued.
    "p_02": lambda value, result: isinstance(result, int),
    # Integer-valued enum preserves its supplied payload.
    "p_03": lambda value, result: (
        not isinstance(value, Enum) or result == cast(object, value.value)
    ),
    # Plain integer input preserves its numeric value.
    "p_04": lambda value, result: (
        not isinstance(value, int)
        or isinstance(value, Enum)
        or result == value
    ),
}


# Declare the expected exception types for this input domain.
@deal.raises(TypeError, ValueError, OverflowError)
# Integer conversion supports enum or native flag values.
@deal.pre(
    _ENUM_VALUE_CHECKS["p_01"],
    message="integer conversion supports enum or native flag values",
)
# Plain integer input preserves its numeric value.
@deal.ensure(
    _ENUM_VALUE_CHECKS["p_04"],
    message="plain integer input preserves its numeric value",
)
# Integer-valued enum preserves its supplied payload.
@deal.ensure(
    _ENUM_VALUE_CHECKS["p_03"],
    message="integer-valued enum preserves its supplied payload",
)
# Converted key representation is integer-valued.
@deal.ensure(
    _ENUM_VALUE_CHECKS["p_02"],
    message="converted key representation is integer-valued",
)
# Normalize Qt5 flags and Qt6 enum values to integer lookup keys.
def enum_value(value: Enum | int | ModifierFlags) -> int:
    """Qt 5 and Qt 6 use different Python representations for flags."""
    if isinstance(value, Enum):
        # PyQt6 uses Python enums; Qt5 provides integer-convertible flags.
        raw = cast(object, value.value)
        if isinstance(raw, int):
            return raw
        raise TypeError("Qt enum value must be an integer")
    return int(value)


SHORTCUTS = {
    (enum_value(key), enum_value(mod)): name
    for name, _, key, mod, _ in ACTIONS
    if key is not None and mod is not None
}

# Clear native bindings; route physical arrows through the shortcut toggle.
# Home, End and page navigation retain their existing basic-input behavior.
NAVIGATION: dict[int, tuple[int, int]] = {
    Key.Key_Left: (S.SCI_CHARLEFT, S.SCI_CHARLEFTEXTEND),
    Key.Key_Right: (S.SCI_CHARRIGHT, S.SCI_CHARRIGHTEXTEND),
    Key.Key_Up: (S.SCI_LINEUP, S.SCI_LINEUPEXTEND),
    Key.Key_Down: (S.SCI_LINEDOWN, S.SCI_LINEDOWNEXTEND),
    Key.Key_Home: (S.SCI_HOME, S.SCI_HOMEEXTEND),
    Key.Key_End: (S.SCI_LINEEND, S.SCI_LINEENDEXTEND),
    Key.Key_PageUp: (S.SCI_PAGEUP, S.SCI_PAGEUPEXTEND),
    Key.Key_PageDown: (S.SCI_PAGEDOWN, S.SCI_PAGEDOWNEXTEND),
}
# The button order matches a small left/up/down/right cursor-control group.
ARROWS = (
    ("←", "Left", Key.Key_Left),
    ("↑", "Up", Key.Key_Up),
    ("↓", "Down", Key.Key_Down),
    ("→", "Right", Key.Key_Right),
)
# Derive the blocked physical key set from the actual arrow buttons.
ARROW_KEYS = frozenset(key for _, _, key in ARROWS)
# Num Lock changes the four keypad arrow positions into digit keys.
KEYPAD_ARROW_DIGITS = frozenset((Key.Key_2, Key.Key_4, Key.Key_6, Key.Key_8))
EDIT_KEYS: dict[int, int] = {
    Key.Key_Return: S.SCI_NEWLINE,
    Key.Key_Enter: S.SCI_NEWLINE,
    Key.Key_Tab: S.SCI_TAB,
}


class _OrdinaryTextChecks(TypedDict):
    """Typed checks for _ordinary_text."""

    p_01: Callable[[object], bool]
    p_02: Callable[[str, object], bool]
    p_03: Callable[[str, bool], bool]
    p_04: Callable[[str, bool], bool]


_ORDINARY_TEXT_CHECKS: _OrdinaryTextChecks = {
    # Ordinary text classification requires a string.
    "p_01": lambda value: isinstance(value, str),
    # Ordinary text result is Boolean.
    "p_02": lambda value, result: isinstance(result, bool),
    # Empty input is not ordinary typing.
    "p_03": lambda value, result: bool(value) or not result,
    # Control or surrogate text cannot be accepted.
    "p_04": lambda value, result: (
        not result
        or all(
            unicodedata.category(char) not in {"Cc", "Cs"} for char in value
        )
    ),
}


# Declare the expected exception types for this input domain.
@deal.raises()
# Declare the allowed effects of this adapter.
@deal.has()
# Ordinary text classification requires a string.
@deal.pre(
    _ORDINARY_TEXT_CHECKS["p_01"],
    message="ordinary text classification requires a string",
)
# Control or surrogate text cannot be accepted.
@deal.ensure(
    _ORDINARY_TEXT_CHECKS["p_04"],
    message="control or surrogate text cannot be accepted",
)
# Empty input is not ordinary typing.
@deal.ensure(
    _ORDINARY_TEXT_CHECKS["p_03"], message="empty input is not ordinary typing"
)
# Ordinary text result is Boolean.
@deal.ensure(
    _ORDINARY_TEXT_CHECKS["p_02"], message="ordinary text result is Boolean"
)
# Separate insertable Unicode from control and surrogate characters.
def _ordinary_text(value: str) -> bool:
    """Qt key events with control or surrogate code points are not typing."""
    return bool(value) and all(
        unicodedata.category(char) not in {"Cc", "Cs"} for char in value
    )


class _SameAsciiLetterChecks(TypedDict):
    """Typed checks for _same_ascii_letter."""

    p_01: Callable[[object, object], bool]
    p_02: Callable[[object, object], bool]
    p_03: Callable[[str, int, object], bool]
    p_04: Callable[[str, int, bool], bool]
    p_05: Callable[[str, int, bool], bool]


_SAME_ASCII_LETTER_CHECKS: _SameAsciiLetterChecks = {
    # AltGr comparison receives text.
    "p_01": lambda value, key: isinstance(value, str),
    # Logical key has integer representation.
    "p_02": lambda value, key: isinstance(key, int),
    # Letter comparison produces a Boolean result.
    "p_03": lambda value, key, result: isinstance(result, bool),
    # Only ASCII uppercase logical key positions can match.
    "p_04": lambda value, key, result: (
        not result or ord("A") <= key <= ord("Z")
    ),
    # Empty text cannot match an ASCII key.
    "p_05": lambda value, key, result: bool(value) or not result,
}


# Declare the expected exception types for this input domain.
@deal.raises()
# Declare the allowed effects of this adapter.
@deal.has()
# Logical key has integer representation.
@deal.pre(
    _SAME_ASCII_LETTER_CHECKS["p_02"],
    message="logical key has integer representation",
)
# AltGr comparison receives text.
@deal.pre(
    _SAME_ASCII_LETTER_CHECKS["p_01"], message="AltGr comparison receives text"
)
# Empty text cannot match an ASCII key.
@deal.ensure(
    _SAME_ASCII_LETTER_CHECKS["p_05"],
    message="empty text cannot match an ASCII key",
)
# Only ASCII uppercase logical key positions can match.
@deal.ensure(
    _SAME_ASCII_LETTER_CHECKS["p_04"],
    message="only ASCII uppercase logical key positions can match",
)
# Letter comparison produces a Boolean result.
@deal.ensure(
    _SAME_ASCII_LETTER_CHECKS["p_03"],
    message="letter comparison produces a Boolean result",
)
# Distinguish matching ASCII shortcut letters from actual AltGr-produced
# symbols.
def _same_ascii_letter(value: str, key: int) -> bool:
    """Distinguish a Ctrl+Alt letter command from a generated AltGr symbol."""
    return ord("A") <= key <= ord("Z") and value.casefold() == chr(key).lower()


_ALTGR = Mod.ControlModifier | Mod.AltModifier
_PLAIN = (NO_MODIFIER, Mod.ShiftModifier)
_EMULATED_ALTGR = (_ALTGR, _ALTGR | Mod.ShiftModifier)


class _ShortcutChecks(TypedDict):
    """Typed checks for _shortcut."""

    p_01: Callable[[object, object], bool]
    p_02: Callable[[object, object], bool]
    p_03: Callable[[int, ModifierFlags, object], bool]
    p_04: Callable[[int, ModifierFlags, str | None], bool]
    p_05: Callable[[int, ModifierFlags, str | None], bool]


_SHORTCUT_CHECKS: _ShortcutChecks = {
    # Logical shortcut key is represented by an integer.
    "p_01": lambda key, modifiers: isinstance(key, int),
    # Shortcut modifiers use Qt flag representation.
    "p_02": lambda key, modifiers: isinstance(modifiers, ModifierFlags),
    # Shortcut lookup returns action name or absent sentinel.
    "p_03": lambda key, modifiers, result: (
        result is None or isinstance(result, str)
    ),
    # A recognized action is drawn from the declared command table.
    "p_04": lambda key, modifiers, result: (
        result is None or result in SHORTCUTS.values()
    ),
    # An unmapped combination has no shortcut.
    "p_05": lambda key, modifiers, result: (
        (enum_value(key), enum_value(modifiers)) in SHORTCUTS or result is None
    ),
}


# Declare the allowed effects of this adapter.
@deal.has()
# Shortcut modifiers use Qt flag representation.
@deal.pre(
    _SHORTCUT_CHECKS["p_02"],
    message="shortcut modifiers use Qt flag representation",
)
# Logical shortcut key is represented by an integer.
@deal.pre(
    _SHORTCUT_CHECKS["p_01"],
    message="logical shortcut key is represented by an integer",
)
# An unmapped combination has no shortcut.
@deal.ensure(
    _SHORTCUT_CHECKS["p_05"], message="an unmapped combination has no shortcut"
)
# A recognized action is drawn from the declared command table.
@deal.ensure(
    _SHORTCUT_CHECKS["p_04"],
    message="a recognized action is drawn from the declared command table",
)
# Shortcut lookup returns action name or absent sentinel.
@deal.ensure(
    _SHORTCUT_CHECKS["p_03"],
    message="shortcut lookup returns action name or absent sentinel",
)
# Look up an exact logical key and normalized modifier combination in the
# toolbar map.
def _shortcut(key: int, modifiers: ModifierFlags) -> str | None:
    """Look up an exact supported command key and modifier combination."""
    return SHORTCUTS.get((enum_value(key), enum_value(modifiers)))


class _NativeNavigationChecks(TypedDict):
    """Typed checks for _native_navigation."""

    p_01: Callable[[object, object], bool]
    p_02: Callable[[object, object], bool]
    p_03: Callable[[int, ModifierFlags, object], bool]
    p_04: Callable[[int, ModifierFlags, bool], bool]
    p_05: Callable[[int, ModifierFlags, bool], bool]


_NATIVE_NAVIGATION_CHECKS: _NativeNavigationChecks = {
    # Logical key has integer representation.
    "p_01": lambda key, modifiers: isinstance(key, int),
    # Keyboard modifiers use the native flag type.
    "p_02": lambda key, modifiers: isinstance(modifiers, ModifierFlags),
    # Native command eligibility is Boolean.
    "p_03": lambda key, modifiers, result: isinstance(result, bool),
    # Unmapped key cannot be passed to Scintilla.
    "p_04": lambda key, modifiers, result: key in NAVIGATION or not result,
    # Unsupported modifier combinations cannot reach native editing.
    "p_05": lambda key, modifiers, result: not result or (modifiers in _PLAIN),
}


# Declare the expected exception types for this input domain.
@deal.raises()
# Declare the allowed effects of this adapter.
@deal.has()
# Keyboard modifiers use the native flag type.
@deal.pre(
    _NATIVE_NAVIGATION_CHECKS["p_02"],
    message="keyboard modifiers use the native flag type",
)
# Logical key has integer representation.
@deal.pre(
    _NATIVE_NAVIGATION_CHECKS["p_01"],
    message="logical key has integer representation",
)
# Unsupported modifier combinations cannot reach native editing.
@deal.ensure(
    _NATIVE_NAVIGATION_CHECKS["p_05"],
    message="unsupported modifier combinations cannot reach native editing",
)
# Unmapped key cannot be passed to Scintilla.
@deal.ensure(
    _NATIVE_NAVIGATION_CHECKS["p_04"],
    message="unmapped key cannot be passed to Scintilla",
)
# Native command eligibility is Boolean.
@deal.ensure(
    _NATIVE_NAVIGATION_CHECKS["p_03"],
    message="native command eligibility is Boolean",
)
# Keep unmodified or Shift navigation separate from unsupported shortcuts.
def _native_navigation(key: int, modifiers: ModifierFlags) -> bool:
    """Only plain or Shift-modified navigation is native movement."""
    return modifiers in _PLAIN and key in NAVIGATION


class _NativeEditChecks(TypedDict):
    """Typed checks for _native_edit."""

    p_01: Callable[[object, object], bool]
    p_02: Callable[[object, object], bool]
    p_03: Callable[[int, ModifierFlags, object], bool]
    p_04: Callable[[int, ModifierFlags, bool], bool]
    p_05: Callable[[int, ModifierFlags, bool], bool]


_NATIVE_EDIT_CHECKS: _NativeEditChecks = {
    # Logical key has integer representation.
    "p_01": lambda key, modifiers: isinstance(key, int),
    # Keyboard modifiers use the native flag type.
    "p_02": lambda key, modifiers: isinstance(modifiers, ModifierFlags),
    # Native command eligibility is Boolean.
    "p_03": lambda key, modifiers, result: isinstance(result, bool),
    # Unmapped key cannot be passed to Scintilla.
    "p_04": lambda key, modifiers, result: key in EDIT_KEYS or not result,
    # Unsupported modifier combinations cannot reach native editing.
    "p_05": lambda key, modifiers, result: (
        not result or (enum_value(modifiers) == enum_value(NO_MODIFIER))
    ),
}


# Declare the allowed effects of this adapter.
@deal.has()
# Keyboard modifiers use the native flag type.
@deal.pre(
    _NATIVE_EDIT_CHECKS["p_02"],
    message="keyboard modifiers use the native flag type",
)
# Logical key has integer representation.
@deal.pre(
    _NATIVE_EDIT_CHECKS["p_01"],
    message="logical key has integer representation",
)
# Unsupported modifier combinations cannot reach native editing.
@deal.ensure(
    _NATIVE_EDIT_CHECKS["p_05"],
    message="unsupported modifier combinations cannot reach native editing",
)
# Unmapped key cannot be passed to Scintilla.
@deal.ensure(
    _NATIVE_EDIT_CHECKS["p_04"],
    message="unmapped key cannot be passed to Scintilla",
)
# Native command eligibility is Boolean.
@deal.ensure(
    _NATIVE_EDIT_CHECKS["p_03"],
    message="native command eligibility is Boolean",
)
# Permit Return and Tab through their known native Scintilla commands only.
def _native_edit(key: int, modifiers: ModifierFlags) -> bool:
    """Return and Tab are the only unmodified native editing keys."""
    return (
        enum_value(modifiers) == enum_value(NO_MODIFIER) and key in EDIT_KEYS
    )
