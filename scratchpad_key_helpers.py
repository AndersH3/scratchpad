# Keyboard command tables and concrete shared lookup/classification helpers.
"""Native command identifiers and contracted small keyboard helpers."""

from __future__ import annotations

import re
import string
from collections.abc import Callable
from enum import Enum
from operator import index, is_
from typing import TypedDict, cast

import scratchpad_contracts as deal
from scratchpad_qt import NO_MODIFIER, Key, Mod, ModifierFlags, S

__all__ = [
    "ACTIONS",
    "ARROWS",
    "ARROW_ACTIONS",
    "ARROW_KEYS",
    "ASCII_KEY_FOLDS",
    "EDIT_KEYS",
    "INSERTABLE_TEXT",
    "KEYPAD_ARROW_DIGITS",
    "NATIVE_COMMANDS",
    "NAVIGATION",
    "SHORTCUTS",
    "TOOLBAR_ACTIONS",
    "_ALTGR",
    "_EMULATED_ALTGR",
    "_PLAIN",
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


# Mouse-only maintenance commands precede the existing editing controls.
# They have no entries in SHORTCUTS, so disabled keyboard mode never
# interferes with their use and no destructive accelerator is introduced.
TOOLBAR_ACTIONS = (
    ("create_tab", "Create Tab", "Create an empty scratchpad tab"),
    ("delete_tab", "Delete Tab", "Discard the active tab"),
    ("clear_tab", "Clear Tab", "Erase the active tab without closing it"),
    ("rename_tab", "Rename Tab", "Rename the active tab"),
    ("clear_clipboard", "Clear Clipboard", "Clear the system clipboard"),
    *((name, label, hint) for name, label, _, _, hint in ACTIONS),
    # View-only controls deliberately have no keyboard accelerators.
    ("zoom_in", "+", "Increase text size in current tab"),
    ("zoom_out", "-", "Decrease text size in current tab"),
)


class _EnumValueChecks(TypedDict):
    """Typed checks for enum_value."""

    p_01: Callable[[object], bool]
    p_02: Callable[[Enum | int | ModifierFlags, object], bool]
    p_03: Callable[[Enum | int | ModifierFlags, int], bool]
    p_04: Callable[[Enum | int | ModifierFlags, int], bool]
    p_05: Callable[[Enum | int | ModifierFlags, int], bool]
    p_06: Callable[[Enum | int | ModifierFlags], bool]


_ENUM_VALUE_CHECKS: _EnumValueChecks = {
    # Integer conversion supports enum or native flag values.
    "p_01": lambda value: isinstance(value, (Enum, int, ModifierFlags)),
    # A canonical lookup key is an exact built-in integer, never a bool
    # or the original enum/int subclass.
    "p_02": lambda value, result: is_(type(result), int),
    # Integer-valued enum preserves its supplied payload.
    "p_03": lambda value, result: (
        not isinstance(value, Enum)
        or result == int.__int__(cast(int, value.value))
    ),
    # Plain integer input preserves its numeric value.
    "p_04": lambda value, result: (
        not isinstance(value, int)
        or isinstance(value, Enum)
        or result == int.__int__(value)
    ),
    # Qt5 combined flags are not Python enums or int subclasses; compare
    # independently with their native integer representation.
    "p_05": lambda value, result: (
        isinstance(value, (Enum, int))
        or result == int(value)
    ),
    # The explicit type error classifies a non-integer Python enum payload.
    "p_06": lambda value: (
        isinstance(value, Enum)
        and not isinstance(cast(object, value.value), int)
    ),
}


# Conversion does not need I/O or modification of global state.
@deal.has()
# Declare the expected exception types for this input domain.
@deal.raises(TypeError, ValueError, OverflowError)
# Do not report an integer-valued enum as an unsupported payload.
@deal.reason(
    TypeError, _ENUM_VALUE_CHECKS["p_06"],
    message="enum type error requires a noninteger payload",
)
# Integer conversion supports enum or native flag values.
@deal.pre(
    _ENUM_VALUE_CHECKS["p_01"],
    message="integer conversion supports enum or native flag values",
)
# Qt5 combined flags retain the integer bit pattern exposed by Qt.
@deal.ensure(
    _ENUM_VALUE_CHECKS["p_05"],
    message="native combined flags preserve their numeric value",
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
            return index(raw)
        raise TypeError("Qt enum value must be an integer")
    # Use the exact integer protocol rather than a coercion via __int__.
    return index(value)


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
# Mouse-only command names share the same direction table as native arrows.
ARROW_ACTIONS = {
    "move_" + direction.lower(): key for _, direction, key in ARROWS
}
# Derive the blocked physical key set from the actual arrow buttons.
ARROW_KEYS = frozenset(key for _, _, key in ARROWS)
# Num Lock changes the four keypad arrow positions into digit keys.
KEYPAD_ARROW_DIGITS = frozenset((Key.Key_2, Key.Key_4, Key.Key_6, Key.Key_8))
EDIT_KEYS: dict[int, int] = {
    Key.Key_Return: S.SCI_NEWLINE,
    Key.Key_Enter: S.SCI_NEWLINE,
    Key.Key_Tab: S.SCI_TAB,
}


# Unicode general categories Cc and Cs occupy these exact code-point ranges.
# Fullmatch rejects empty text and any embedded control/surrogate, while
# permitting all ordinary Unicode, including combining and format characters.
INSERTABLE_TEXT = re.compile(r"[^\x00-\x1f\x7f-\x9f\ud800-\udfff]+")

# Qt letter-key positions are uppercase ASCII. Python casefold can also
# map non-ASCII characters such as Kelvin sign to an ASCII letter; preserve
# that behavior without converting arbitrary Qt key codes to characters.
ASCII_KEY_FOLDS = {
    ord(letter): letter.lower() for letter in string.ascii_uppercase
}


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
    p_06: Callable[[int, ModifierFlags, str | None], bool]
    p_07: Callable[[int, ModifierFlags, str | None], bool]
    p_08: Callable[[int, ModifierFlags, str | None], bool]
    p_09: Callable[[int, ModifierFlags, str | None], bool]
    p_10: Callable[[int, ModifierFlags, str | None], bool]
    p_11: Callable[[int, ModifierFlags, str | None], bool]
    p_12: Callable[[int, ModifierFlags, str | None], bool]
    p_13: Callable[[int, ModifierFlags, str | None], bool]
    p_14: Callable[[int, ModifierFlags, str | None], bool]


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
    # Cut must resolve only from its exact keyboard combination.
    "p_06": lambda key, modifiers, result: (
        (result == "cut")
        == (
            key == Key.Key_X
            and cast(bool, modifiers == (Mod.ControlModifier))
        )
    ),
    # Copy must resolve only from its exact keyboard combination.
    "p_07": lambda key, modifiers, result: (
        (result == "copy")
        == (
            key == Key.Key_C
            and cast(bool, modifiers == (Mod.ControlModifier))
        )
    ),
    # Paste must resolve only from its exact keyboard combination.
    "p_08": lambda key, modifiers, result: (
        (result == "paste")
        == (
            key == Key.Key_V
            and cast(bool, modifiers == (Mod.ControlModifier))
        )
    ),
    # Delete selected must resolve only from its exact keyboard combination.
    "p_09": lambda key, modifiers, result: (
        (result == "delete_selected")
        == (
            key == Key.Key_Delete
            and cast(bool, modifiers == (NO_MODIFIER))
        )
    ),
    # Backspace must resolve only from its exact keyboard combination.
    "p_10": lambda key, modifiers, result: (
        (result == "backspace")
        == (
            key == Key.Key_Backspace
            and cast(bool, modifiers == (NO_MODIFIER))
        )
    ),
    # Select all must resolve only from its exact keyboard combination.
    "p_11": lambda key, modifiers, result: (
        (result == "select_all")
        == (
            key == Key.Key_A
            and cast(bool, modifiers == (Mod.ControlModifier))
        )
    ),
    # Invert selection must resolve only from its exact keyboard combination.
    "p_12": lambda key, modifiers, result: (
        (result == "invert_selection")
        == (
            key == Key.Key_I
            and cast(bool, modifiers == (Mod.ControlModifier))
        )
    ),
    # Swap clipboard must resolve only from its exact keyboard combination.
    "p_13": lambda key, modifiers, result: (
        (result == "swap_clipboard")
        == (
            key == Key.Key_X
            and cast(
                bool, modifiers == (Mod.ControlModifier | Mod.ShiftModifier)
            )
        )
    ),
    # Swap selected must resolve only from its exact keyboard combination.
    "p_14": lambda key, modifiers, result: (
        (result == "swap_selected")
        == (
            key == Key.Key_I
            and cast(
                bool, modifiers == (Mod.ControlModifier | Mod.ShiftModifier)
            )
        )
    ),
}


# Verify the declared cut shortcut independently of the lookup table.
@deal.ensure(
    _SHORTCUT_CHECKS["p_06"], message="cut shortcut is exact"
)
# Verify the declared copy shortcut independently of the lookup table.
@deal.ensure(
    _SHORTCUT_CHECKS["p_07"], message="copy shortcut is exact"
)
# Verify the declared paste shortcut independently of the lookup table.
@deal.ensure(
    _SHORTCUT_CHECKS["p_08"], message="paste shortcut is exact"
)
# Independently verify the declared delete selected shortcut.
@deal.ensure(
    _SHORTCUT_CHECKS["p_09"], message="delete selected shortcut is exact"
)
# Verify the declared backspace shortcut independently of the lookup table.
@deal.ensure(
    _SHORTCUT_CHECKS["p_10"], message="backspace shortcut is exact"
)
# Verify the declared select all shortcut independently of the lookup table.
@deal.ensure(
    _SHORTCUT_CHECKS["p_11"], message="select all shortcut is exact"
)
# Independently verify the declared invert selection shortcut.
@deal.ensure(
    _SHORTCUT_CHECKS["p_12"], message="invert selection shortcut is exact"
)
# Independently verify the declared swap clipboard shortcut.
@deal.ensure(
    _SHORTCUT_CHECKS["p_13"], message="swap clipboard shortcut is exact"
)
# Verify the declared swap selected shortcut independently of the lookup table.
@deal.ensure(
    _SHORTCUT_CHECKS["p_14"], message="swap selected shortcut is exact"
)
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


# Native movement and editing share one lookup keyed by the exact shift state.
# Callers check the plain-modifier domain before indexing this table.
NATIVE_COMMANDS: dict[tuple[int, bool], int] = {
    (key, shifted): messages[shifted]
    for key, messages in NAVIGATION.items()
    for shifted in (False, True)
}
NATIVE_COMMANDS.update(
    {(key, False): message for key, message in EDIT_KEYS.items()}
)
