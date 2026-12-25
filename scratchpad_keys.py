"""Qt binding selection, command tables and contracted keyboard policy.

Keeping the allowlist separate makes the application easier to audit:
both mouse and keyboard cursor motion use the same native message IDs.
"""
import unicodedata

import deal

# Check the Scintilla binding first. Qt6 itself may be installed without
# QScintilla, in which case the application must use Qt5 consistently.
try:
    from PyQt6 import Qsci, QtCore, QtGui, QtWidgets, sip
except ImportError:
    from PyQt5 import Qsci, QtCore, QtGui, QtWidgets, sip

Qt = QtCore.Qt
Key = Qt.Key
Mod = Qt.KeyboardModifier
Event = QtCore.QEvent.Type
S = Qsci.QsciScintillaBase

# Ten editing commands; nine also have a keyboard binding.
ACTIONS = (
    ("cut", "Cut", Key.Key_X, Mod.ControlModifier, "Ctrl+X"),
    ("copy", "Copy", Key.Key_C, Mod.ControlModifier, "Ctrl+C"),
    ("paste", "Paste", Key.Key_V, Mod.ControlModifier, "Ctrl+V"),
    ("delete_selected", "Delete Selected", Key.Key_Delete, Mod.NoModifier, "Delete"),
    ("backspace", "Delete Backwards", Key.Key_Backspace, Mod.NoModifier, "Backspace"),
    ("delete_forward", "Delete Forward", None, None, "Mouse only"),
    ("select_all", "Select All", Key.Key_A, Mod.ControlModifier, "Ctrl+A"),
    ("invert_selection", "Invert Selection", Key.Key_I, Mod.ControlModifier, "Ctrl+I"),
    ("swap_clipboard", "Swap Clipboard", Key.Key_X,
     Mod.ControlModifier | Mod.ShiftModifier, "Ctrl+Shift+X"),
    ("swap_selected", "Swap Selected", Key.Key_I,
     Mod.ControlModifier | Mod.ShiftModifier, "Ctrl+Shift+I"),
)


def enum_value(value):
    """Qt 5 and Qt 6 use different Python representations for flags."""
    return value.value if hasattr(value, "value") else int(value)


SHORTCUTS = {(enum_value(key), enum_value(mod)): name
             for name, _, key, mod, _ in ACTIONS if key is not None}

# Clear native bindings; route physical arrows through the shortcut toggle.
# Home, End and page navigation retain their existing basic-input behavior.
NAVIGATION = {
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
EDIT_KEYS = {
    Key.Key_Return: S.SCI_NEWLINE,
    Key.Key_Enter: S.SCI_NEWLINE,
    Key.Key_Tab: S.SCI_TAB,
}


def _ordinary_text(value):
    """Qt key events with control or surrogate code points are not typing."""
    return bool(value) and all(unicodedata.category(char) not in {"Cc", "Cs"}
                               for char in value)


def _same_ascii_letter(value, key):
    """Distinguish a Ctrl+Alt letter command from a generated AltGr symbol."""
    return ord("A") <= key <= ord("Z") and value.casefold() == chr(key).lower()


_ALTGR = Mod.ControlModifier | Mod.AltModifier
_PLAIN = (Mod.NoModifier, Mod.ShiftModifier)
_EMULATED_ALTGR = (_ALTGR, _ALTGR | Mod.ShiftModifier)


# Deal attaches stacked decorators bottom-up. Keep shape/type checks closest
# to the function within each block so they run before dependent checks.
@deal.pre(
    lambda value, key, modifiers: (
        isinstance(modifiers, (Mod, type(Mod.NoModifier | Mod.ShiftModifier)))
    ),
    message="Qt modifier flags",
)
@deal.pre(lambda value, key, modifiers: isinstance(key, int), message="Qt key code")
@deal.pre(lambda value, key, modifiers: isinstance(value, str), message="Qt text is Unicode")
@deal.has()
@deal.raises()
@deal.ensure(
    lambda value, key, modifiers, result: (
        modifiers in _PLAIN + _EMULATED_ALTGR + (Mod.ControlModifier, Mod.AltModifier)
        or bool(modifiers & (Mod.GroupSwitchModifier | Mod.MetaModifier)) or not result
    ),
    message="other modifier combinations are not typing",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        not (modifiers == Mod.AltModifier) or not result
    ),
    message="Alt alone never types",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        not (modifiers == Mod.ControlModifier) or not result
    ),
    message="Control alone never types",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        not (_ordinary_text(value) and modifiers == _ALTGR | Mod.ShiftModifier
        and not _same_ascii_letter(value, key)) or result
    ),
    message="emulated shifted AltGr symbol",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        not (_ordinary_text(value) and modifiers == _ALTGR and not _same_ascii_letter(value, key))
        or result
    ),
    message="emulated AltGr symbol",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        not (_ordinary_text(value) and modifiers in _EMULATED_ALTGR and _same_ascii_letter(value, key))
        or not result
    ),
    message="Ctrl+Alt letter command is blocked",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        not (modifiers & Mod.MetaModifier) or not result
    ),
    message="Meta never inserts",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        not (_ordinary_text(value) and modifiers & Mod.GroupSwitchModifier
        and not modifiers & Mod.MetaModifier) or result
    ),
    message="native AltGr",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        not (_ordinary_text(value) and modifiers == Mod.ShiftModifier) or result
    ),
    message="shift typing",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        not (_ordinary_text(value) and modifiers == Mod.NoModifier) or result
    ),
    message="unmodified typing",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        not any(unicodedata.category(c) == "Cs" for c in value) or not result
    ),
    message="reject unpaired surrogates",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        not any(unicodedata.category(c) == "Cc" for c in value) or not result
    ),
    message="reject control characters",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        bool(value) or not result
    ),
    message="empty key text cannot insert",
)
@deal.ensure(
    lambda value, key, modifiers, result: (
        type(result) is bool
    ),
    message="explicit routing decision",
)
def accepts_text(value, key, modifiers):
    """Decide whether an event represents ordinary Unicode input.

    The explicit allowlist prevents ordinary Ctrl/Alt combinations from
    accidentally inserting text after the command-key bindings are cleared.
    """
    if not _ordinary_text(value):
        return False
    if modifiers in _PLAIN:
        return True
    if modifiers & Mod.GroupSwitchModifier and not modifiers & Mod.MetaModifier:
        return True
    if modifiers in _EMULATED_ALTGR:
        return not _same_ascii_letter(value, key)
    return False


def _shortcut(key, modifiers):
    return SHORTCUTS.get((enum_value(key), enum_value(modifiers)))


def _native_navigation(key, modifiers):
    return modifiers in _PLAIN and key in NAVIGATION


def _native_edit(key, modifiers):
    return modifiers == Mod.NoModifier and key in EDIT_KEYS


def _valid_route(result):
    return isinstance(result, tuple) and len(result) == 2 and result[0] in {
        "action", "native", "text", "ignore"
    }


@deal.pre(
    lambda key, modifiers, enabled, repeat, value: (
        isinstance(value, str)
    ),
    message="Unicode event payload",
)
@deal.pre(
    lambda key, modifiers, enabled, repeat, value: (
        type(repeat) is bool
    ),
    message="explicit auto-repeat state",
)
@deal.pre(
    lambda key, modifiers, enabled, repeat, value: (
        type(enabled) is bool
    ),
    message="explicit shortcut state",
)
@deal.pre(
    lambda key, modifiers, enabled, repeat, value: (
        isinstance(modifiers, (Mod, type(Mod.NoModifier | Mod.ShiftModifier)))
    ),
    message="Qt modifier representation",
)
@deal.pre(lambda key, modifiers, enabled, repeat, value: isinstance(key, int), message="Qt key code")
@deal.has()
@deal.raises()
@deal.ensure(
    lambda key, modifiers, enabled, repeat, value, result: (
        not (_shortcut(key, modifiers) is None and (enabled or key not in ARROW_KEYS)
        and not _native_navigation(key, modifiers)
        and not _native_edit(key, modifiers) and not accepts_text(value, key, modifiers))
        or result == ("ignore", None)
    ),
    message="all other events consumed",
)
@deal.ensure(
    lambda key, modifiers, enabled, repeat, value, result: (
        not (_shortcut(key, modifiers) is None and (enabled or key not in ARROW_KEYS)
        and not _native_navigation(key, modifiers)
        and not _native_edit(key, modifiers) and accepts_text(value, key, modifiers))
        or result == ("text", value)
    ),
    message="permitted Unicode input unchanged",
)
@deal.ensure(
    lambda key, modifiers, enabled, repeat, value, result: (
        not _native_edit(key, modifiers) or result == ("native", EDIT_KEYS[key])
    ),
    message="Return and Tab always available",
)
@deal.ensure(
    lambda key, modifiers, enabled, repeat, value, result: (
        not (_native_navigation(key, modifiers) and (enabled or key not in ARROW_KEYS))
        or result == ("native", NAVIGATION[key][modifiers == Mod.ShiftModifier])
    ),
    message="permitted ordinary and extended navigation preserved",
)
@deal.ensure(
    lambda key, modifiers, enabled, repeat, value, result: (
        enabled or key not in ARROW_KEYS or result == ("ignore", None)
    ),
    message="disabled physical arrows consumed regardless of modifiers or repeat",
)
@deal.ensure(
    lambda key, modifiers, enabled, repeat, value, result: (
        not (_shortcut(key, modifiers) not in (None, "backspace") and enabled and repeat)
        or result == ("ignore", None)
    ),
    message="other commands never auto-repeat",
)
@deal.ensure(
    lambda key, modifiers, enabled, repeat, value, result: (
        not (_shortcut(key, modifiers) == "backspace" and enabled and repeat)
        or result == ("action", "backspace")
    ),
    message="backwards deletion may auto-repeat",
)
@deal.ensure(
    lambda key, modifiers, enabled, repeat, value, result: (
        not (_shortcut(key, modifiers) is not None and enabled and not repeat)
        or result == ("action", _shortcut(key, modifiers))
    ),
    message="enabled single command dispatch",
)
@deal.ensure(
    lambda key, modifiers, enabled, repeat, value, result: (
        not (_shortcut(key, modifiers) is not None and not enabled) or result == ("ignore", None)
    ),
    message="disabled commands consumed",
)
@deal.ensure(
    lambda key, modifiers, enabled, repeat, value, result: (
        _valid_route(result)
    ),
    message="one recognized route with payload",
)
def route_key(key, modifiers, enabled, repeat, value):
    """Select exactly one route without modifying a widget or the clipboard."""
    action = _shortcut(key, modifiers)
    if action is not None:
        # Disabled commands must not fall through to text or native editing.
        if enabled and (action == "backspace" or not repeat):
            return "action", action
    elif not enabled and key in ARROW_KEYS:
        # Consume every physical arrow event before native dispatch or text
        # fallback, including Shift-selection and auto-repeat. Toolbar
        # arrows bypass this keyboard-only decision.
        return "ignore", None
    elif _native_navigation(key, modifiers):
        return "native", NAVIGATION[key][modifiers == Mod.ShiftModifier]
    elif _native_edit(key, modifiers):
        return "native", EDIT_KEYS[key]
    elif accepts_text(value, key, modifiers):
        return "text", value
    return "ignore", None
