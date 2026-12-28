# Keyboard allowlist, Unicode typing, keypad detection and command routing.

"""Command tables and contracted keyboard policy.

Keeping the allowlist separate makes the application easier to audit:
both mouse and keyboard cursor motion use the same native message IDs.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, TypedDict, cast

# Retain the conventional deal.* decorator spelling for Deal's own
# static checker. The facade delegates directly to the installed library.
import scratchpad_contracts as deal
from scratchpad_key_helpers import (
    _ALTGR,
    _EMULATED_ALTGR,
    _PLAIN,
    ACTIONS,
    ARROW_KEYS,
    ARROWS,
    EDIT_KEYS,
    KEYPAD_ARROW_DIGITS,
    NATIVE_COMMANDS,
    NAVIGATION,
    SHORTCUTS,
    _ordinary_text,
    _same_ascii_letter,
    _shortcut,
    enum_value,
)

# Re-export the native aliases directly from the single binding boundary.
from scratchpad_qt import (
    NO_MODIFIER,
    Event,
    Key,
    Mod,
    ModifierFlags,
    Qsci,
    Qt,
    QtCore,
    QtGui,
    QtWidgets,
    S,
    sip,
)

__all__ = [
    "ACTIONS",
    "ARROWS",
    "ARROW_KEYS",
    "EDIT_KEYS",
    "KEYPAD_ARROW_DIGITS",
    "NAVIGATION",
    "SHORTCUTS",
    "Event",
    "Key",
    "KeyEvent",
    "Mod",
    "ModifierFlags",
    "Qsci",
    "Qt",
    "QtCore",
    "QtGui",
    "QtWidgets",
    "Route",
    "S",
    "accepts_text",
    "enum_value",
    "is_keypad_navigation",
    "route_key",
    "sip",
]


_KEYPAD_NAVIGATION_KEYS = frozenset(NAVIGATION) | KEYPAD_ARROW_DIGITS
_XKB_ARROW_CANDIDATES = _KEYPAD_NAVIGATION_KEYS | {Key.Key_unknown}
# Qt's XCB and Wayland backends provide XKB keysyms in nativeVirtualKey().
# Values are from xkbcommon-keysyms.h; KP_Home through KP_End are navigation,
# and KP_2/4/6/8 are the Num-Lock-on aliases. Do not use these on other
# backends.
_XKB_KEYPAD_NAVIGATION = frozenset(range(0xFF95, 0xFF9D))
_XKB_KEYPAD_ARROW_DIGITS = frozenset((0xFFB2, 0xFFB4, 0xFFB6, 0xFFB8))
# Standard Linux evdev XKB keycodes (evdev hardware keycode + 8).
# Require a compatible logical key as well; do not classify arbitrary letters
# or top-row digits using native scancodes from unrelated platforms.
_XKB_ARROW_SCANCODES = frozenset((80, 83, 85, 88))  # KP8, KP4, KP6, KP2
_XKB_CORNER_SCANCODES = frozenset((79, 81, 87, 89))  # KP7, KP9, KP1, KP3


# Deal attaches stacked decorators bottom-up. Keep shape/type checks closest
# to the function within each block so they run before dependent checks.
class _AcceptsTextPredicates(TypedDict):
    """Typed validators for accepts_text; each field has its own witness."""

    pre_01: Callable[[str, int, object], bool]
    pre_02: Callable[[str, object, ModifierFlags], bool]
    pre_03: Callable[[object, int, ModifierFlags], bool]
    ensure_04: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_05: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_06: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_07: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_08: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_09: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_10: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_11: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_12: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_13: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_14: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_15: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_16: Callable[[str, int, ModifierFlags, bool], bool]
    ensure_17: Callable[[str, int, ModifierFlags, object], bool]


_ACCEPTS_TEXT_PREDICATES: _AcceptsTextPredicates = {
    # Accept only native Qt modifier values or the native combined-flag type.
    "pre_01": lambda value, key, modifiers: isinstance(
        modifiers, (Mod, type(NO_MODIFIER | Mod.ShiftModifier))
    ),
    # Require the integer logical key used to look up commands.
    "pre_02": lambda value, key, modifiers: isinstance(key, int),
    # Require a Python Unicode string as the event's text payload.
    "pre_03": lambda value, key, modifiers: isinstance(value, str),
    # If modifiers are outside the known policies and have neither GroupSwitch
    # nor Meta, reject insertion.
    "ensure_04": lambda value, key, modifiers, result: (
        modifiers
        in _PLAIN + _EMULATED_ALTGR + (Mod.ControlModifier, Mod.AltModifier)
        or bool(modifiers & (Mod.GroupSwitchModifier | Mod.MetaModifier))
        or (not result)
    ),
    # If the numeric modifier is exactly Alt, require a false result.
    "ensure_05": lambda value, key, modifiers, result: (
        enum_value(modifiers) != enum_value(Mod.AltModifier) or not result
    ),
    # If the numeric modifier is exactly Control, require a false result.
    "ensure_06": lambda value, key, modifiers, result: (
        enum_value(modifiers) != enum_value(Mod.ControlModifier) or not result
    ),
    # Accept ordinary nonmatching-letter text with emulated AltGr plus Shift.
    "ensure_07": lambda value, key, modifiers, result: (
        not (
            _ordinary_text(value)
            and modifiers == _ALTGR | Mod.ShiftModifier
            and (not _same_ascii_letter(value, key))
        )
        or result
    ),
    # Accept ordinary nonmatching-letter text with emulated AltGr.
    "ensure_08": lambda value, key, modifiers, result: (
        not (
            _ordinary_text(value)
            and modifiers == _ALTGR
            and (not _same_ascii_letter(value, key))
        )
        or result
    ),
    # Reject ordinary text matching its ASCII key under emulated AltGr
    # combinations.
    "ensure_09": lambda value, key, modifiers, result: (
        not (
            _ordinary_text(value)
            and modifiers in _EMULATED_ALTGR
            and _same_ascii_letter(value, key)
        )
        or not result
    ),
    # Require a false result when the Meta bit is present.
    "ensure_10": lambda value, key, modifiers, result: (
        not bool(modifiers & Mod.MetaModifier) or not result
    ),
    # Accept ordinary GroupSwitch text unless the Meta bit is also present.
    "ensure_11": lambda value, key, modifiers, result: (
        not (
            _ordinary_text(value)
            and bool(modifiers & Mod.GroupSwitchModifier)
            and (not bool(modifiers & Mod.MetaModifier))
        )
        or result
    ),
    # Require a true result for ordinary text with exactly Shift.
    "ensure_12": lambda value, key, modifiers, result: (
        not (_ordinary_text(value) and modifiers == Mod.ShiftModifier)
        or result
    ),
    # Require a true result for ordinary text with no modifier.
    "ensure_13": lambda value, key, modifiers, result: (
        not (_ordinary_text(value) and modifiers == NO_MODIFIER) or result
    ),
    # Reject a payload containing a Unicode surrogate-category code point.
    "ensure_14": lambda value, key, modifiers, result: (
        not any(unicodedata.category(c) == "Cs" for c in value) or not result
    ),
    # Reject a payload containing a Unicode control-category code point.
    "ensure_15": lambda value, key, modifiers, result: (
        not any(unicodedata.category(c) == "Cc" for c in value) or not result
    ),
    # Require a false result whenever the text payload is empty.
    "ensure_16": lambda value, key, modifiers, result: (
        bool(value) or not result
    ),
    # Require the typing classification to be a Boolean.
    "ensure_17": lambda value, key, modifiers, result: isinstance(
        result, bool
    ),
}


# Require real Qt modifier flags before evaluating modifier combinations.
@deal.pre(_ACCEPTS_TEXT_PREDICATES["pre_01"], message="Qt modifier flags")
# Require the integer logical key used by the command tables.
@deal.pre(_ACCEPTS_TEXT_PREDICATES["pre_02"], message="Qt key code")
# Require Unicode text so character-category checks are well defined.
@deal.pre(_ACCEPTS_TEXT_PREDICATES["pre_03"], message="Qt text is Unicode")
# Declare a pure classification; no event dispatch or text insertion occurs.
@deal.has()
# Declare no application exceptions for a valid Qt event snapshot.
@deal.raises()
# Reject modifier combinations not covered by the explicit typing policies.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_04"],
    message="other modifier combinations are not typing",
)
# Reject Alt-only events so menu or command gestures cannot insert text.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_05"], message="Alt alone never types"
)
# Reject Control-only events so unbound shortcuts cannot insert letters.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_06"], message="Control alone never types"
)
# Allow genuine shifted AltGr symbols while excluding matching ASCII commands.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_07"],
    message="emulated shifted AltGr symbol",
)
# Allow an emulated AltGr symbol without confusing it with a letter shortcut.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_08"], message="emulated AltGr symbol"
)
# Reject Ctrl+Alt letter gestures even when Qt supplies ordinary text.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_09"],
    message="Ctrl+Alt letter command is blocked",
)
# Reject every Meta combination, including otherwise valid AltGr input.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_10"], message="Meta never inserts"
)
# Accept genuine GroupSwitch text only when Meta is not also present.
@deal.ensure(_ACCEPTS_TEXT_PREDICATES["ensure_11"], message="native AltGr")
# Accept ordinary Shift text, preserving uppercase and shifted symbols.
@deal.ensure(_ACCEPTS_TEXT_PREDICATES["ensure_12"], message="shift typing")
# Accept ordinary unmodified Unicode so normal typing remains available.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_13"], message="unmodified typing"
)
# Reject surrogate code points that cannot be encoded as valid UTF-8 text.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_14"], message="reject unpaired surrogates"
)
# Reject control code points; Return and Tab are routed separately.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_15"], message="reject control characters"
)
# An empty event payload describes no text to insert.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_16"],
    message="empty key text cannot insert",
)
# Require a Boolean classification rather than an ambiguous truthy result.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES["ensure_17"], message="explicit routing decision"
)
# Enforce the typing allowlist before arbitrary Qt key text reaches the
# document.
def accepts_text(value: str, key: int, modifiers: ModifierFlags) -> bool:
    """Decide whether an event represents ordinary Unicode input.

    The explicit allowlist prevents ordinary Ctrl/Alt combinations from
    accidentally inserting text after the command-key bindings are cleared.
    """
    if not _ordinary_text(value):
        return False
    if modifiers in _PLAIN:
        return True
    if bool(modifiers & Mod.GroupSwitchModifier) and not bool(
        modifiers & Mod.MetaModifier
    ):
        return True
    if modifiers in _EMULATED_ALTGR:
        return not _same_ascii_letter(value, key)
    return False


class _IsKeypadNavigationPredicates(TypedDict):
    """Typed validators for is_keypad_navigation; each field has its own
    witness.
    """

    pre_01: Callable[[int, ModifierFlags, int, int, object], bool]
    pre_02: Callable[[int, ModifierFlags, int, object, bool], bool]
    pre_03: Callable[[int, ModifierFlags, object, int, bool], bool]
    pre_04: Callable[[int, object, int, int, bool], bool]
    pre_05: Callable[[object, ModifierFlags, int, int, bool], bool]
    ensure_06: Callable[[int, ModifierFlags, int, int, bool, bool], bool]
    ensure_07: Callable[[int, ModifierFlags, int, int, bool, bool], bool]
    ensure_08: Callable[[int, ModifierFlags, int, int, bool, bool], bool]
    ensure_09: Callable[[int, ModifierFlags, int, int, bool, bool], bool]
    ensure_10: Callable[[int, ModifierFlags, int, int, bool, bool], bool]
    ensure_11: Callable[[int, ModifierFlags, int, int, bool, bool], bool]
    ensure_12: Callable[[int, ModifierFlags, int, int, bool, bool], bool]
    ensure_13: Callable[[int, ModifierFlags, int, int, bool, object], bool]


_IS_KEYPAD_NAVIGATION_PREDICATES: _IsKeypadNavigationPredicates = {
    # Require the XKB backend decision to be a Boolean.
    "pre_01": lambda key, modifiers, keysym, scancode, xkb: isinstance(
        xkb, bool
    ),
    # Require the physical scan code to be an integer at least zero.
    "pre_02": lambda key, modifiers, keysym, scancode, xkb: (
        isinstance(scancode, int) and scancode >= 0
    ),
    # Require the native virtual key to be an integer at least zero.
    "pre_03": lambda key, modifiers, keysym, scancode, xkb: (
        isinstance(keysym, int) and keysym >= 0
    ),
    # Accept native modifier values or the native combined-flag type.
    "pre_04": lambda key, modifiers, keysym, scancode, xkb: isinstance(
        modifiers, (Mod, type(NO_MODIFIER | Mod.ShiftModifier))
    ),
    # Require the logical key to be an integer.
    "pre_05": lambda key, modifiers, keysym, scancode, xkb: isinstance(
        key, int
    ),
    # When XKB is active and no supported keypad evidence exists, require a
    # false result.
    "ensure_06": lambda key, modifiers, keysym, scancode, xkb, result: (
        not (
            xkb
            and (
                not (
                    bool(modifiers & Mod.KeypadModifier)
                    and key in _KEYPAD_NAVIGATION_KEYS
                )
            )
            and (
                keysym not in _XKB_KEYPAD_NAVIGATION | _XKB_KEYPAD_ARROW_DIGITS
            )
            and (
                not (
                    key in _XKB_ARROW_CANDIDATES
                    and scancode in _XKB_ARROW_SCANCODES
                )
            )
            and (not (key in NAVIGATION and scancode in _XKB_CORNER_SCANCODES))
        )
        or not result
    ),
    # On non-XKB backends allow only compatible portable Qt keypad evidence.
    "ensure_07": lambda key, modifiers, keysym, scancode, xkb, result: (
        xkb
        or bool(
            bool(modifiers & Mod.KeypadModifier)
            and key in _KEYPAD_NAVIGATION_KEYS
        )
        or (not result)
    ),
    # Accept an XKB corner scan code paired with a compatible navigation key.
    "ensure_08": lambda key, modifiers, keysym, scancode, xkb, result: (
        not (xkb and key in NAVIGATION and (scancode in _XKB_CORNER_SCANCODES))
        or result
    ),
    # Accept an XKB arrow scan code paired with a plausible logical key.
    "ensure_09": lambda key, modifiers, keysym, scancode, xkb, result: (
        not (
            xkb
            and key in _XKB_ARROW_CANDIDATES
            and (scancode in _XKB_ARROW_SCANCODES)
        )
        or result
    ),
    # Accept an XKB keysym explicitly identifying a keypad arrow-position
    # digit.
    "ensure_10": lambda key, modifiers, keysym, scancode, xkb, result: (
        not (xkb and keysym in _XKB_KEYPAD_ARROW_DIGITS) or result
    ),
    # Accept an XKB keysym explicitly identifying keypad navigation.
    "ensure_11": lambda key, modifiers, keysym, scancode, xkb, result: (
        not (xkb and keysym in _XKB_KEYPAD_NAVIGATION) or result
    ),
    # Accept the Qt keypad flag only when paired with a supported logical key.
    "ensure_12": lambda key, modifiers, keysym, scancode, xkb, result: (
        not (
            bool(modifiers & Mod.KeypadModifier)
            and key in _KEYPAD_NAVIGATION_KEYS
        )
        or result
    ),
    # Require the keypad classification to be a Boolean.
    "ensure_13": lambda key, modifiers, keysym, scancode, xkb, result: (
        isinstance(result, bool)
    ),
}


# Require an explicit Boolean platform decision before interpreting XKB codes.
@deal.pre(
    _IS_KEYPAD_NAVIGATION_PREDICATES["pre_01"],
    message="explicit XKB platform flag",
)
# Allow zero for missing scancodes but reject negative or noninteger codes.
@deal.pre(
    _IS_KEYPAD_NAVIGATION_PREDICATES["pre_02"],
    message="nonnegative native scan code",
)
# Allow zero for missing native keysyms but reject invalid negative codes.
@deal.pre(
    _IS_KEYPAD_NAVIGATION_PREDICATES["pre_03"],
    message="nonnegative native virtual key",
)
# Require native Qt flags so the portable KeypadModifier test is meaningful.
@deal.pre(
    _IS_KEYPAD_NAVIGATION_PREDICATES["pre_04"],
    message="Qt keypad modifier representation",
)
# Require the integer logical key used to corroborate physical keypad identity.
@deal.pre(
    _IS_KEYPAD_NAVIGATION_PREDICATES["pre_05"], message="logical Qt key code"
)
# Declare a pure classification, independent of widgets or keyboard state.
@deal.has()
# Declare no application exceptions for valid native key metadata.
@deal.raises()
# Do not block ordinary keys when none of the supported XKB signals matches.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES["ensure_06"],
    message="XKB events without keypad navigation evidence stay ordinary",
)
# Do not interpret XKB numbers as keypad evidence on a different backend.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES["ensure_07"],
    message="non-XKB native codes do not imply keypad navigation",
)
# Recognize keypad corner positions only with a compatible navigation key.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES["ensure_08"],
    message="XKB keypad corner navigation scancode fallback",
)
# Recognize physical arrow positions when the logical key is a plausible alias.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES["ensure_09"],
    message="XKB keypad arrow position scancode fallback",
)
# Recognize Num Lock digit aliases from their XKB keypad-specific keysyms.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES["ensure_10"],
    message="XKB Num Lock arrow-position digit alias recognized",
)
# Recognize explicit native keypad navigation keysyms even without Qt flags.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES["ensure_11"],
    message="XKB native keypad navigation symbol recognized",
)
# Honor Qt's portable keypad flag only for the supported navigation keys.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES["ensure_12"],
    message="Qt keypad-marked arrow or navigation alias recognized",
)
# Return a real Boolean for deterministic downstream shortcut suppression.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES["ensure_13"],
    message="boolean keypad navigation classification",
)
# Identify navigation aliases using portable Qt evidence and platform-scoped
# XKB codes.
def is_keypad_navigation(
    key: int, modifiers: ModifierFlags, keysym: int, scancode: int, xkb: bool
) -> bool:
    """Identify keypad navigation even when Qt's logical key is a digit.

    Prefer the portable Qt modifier and XKB keysym; standard XKB physical
    positions are a fallback for a missing or generic keysym. Other backends
    must not interpret XKB integer values as native keyboard codes.
    """
    if bool(modifiers & Mod.KeypadModifier) and key in _KEYPAD_NAVIGATION_KEYS:
        return True
    return bool(
        xkb
        and (
            keysym in _XKB_KEYPAD_NAVIGATION | _XKB_KEYPAD_ARROW_DIGITS
            or key in _XKB_ARROW_CANDIDATES
            and scancode in _XKB_ARROW_SCANCODES
            or key in NAVIGATION
            and scancode in _XKB_CORNER_SCANCODES
        )
    )


class _ValidRouteSpec(TypedDict):
    """Deal argument namespace for _valid_route."""

    candidate: object
    result: bool


_VALID_ROUTE_CHECKS: tuple[Callable[[_ValidRouteSpec], bool], ...] = (
    # Return an actual Boolean.
    lambda _: isinstance(cast(object, _["result"]), bool),
    # Non-tuples are never valid routes.
    lambda _: isinstance(_["candidate"], tuple) or not _["result"],
    # Routes require exactly two fields.
    lambda _: (
        not isinstance(_["candidate"], tuple)
        or len(cast(tuple[object, ...], _["candidate"])) == 2
        or not _["result"]
    ),
    # A supported tag and arity constitute a valid route.
    lambda _: (
        not isinstance(_["candidate"], tuple)
        or len(cast(tuple[object, ...], _["candidate"])) != 2
        or _["result"]
        == (
            cast(tuple[object, ...], _["candidate"])[0]
            in ("action", "native", "text", "ignore")
            if isinstance(cast(tuple[object, ...], _["candidate"])[0], str)
            else False
        )
    ),
)


# Perform computation only; do not access clipboard, files or network.
@deal.has()
# Valid inputs must complete without raising an application exception.
@deal.raises()
# A supported tag and arity constitute a valid route.
@deal.ensure(
    _VALID_ROUTE_CHECKS[3],
    message="a supported tag and arity constitute a valid route",
)
# Routes require exactly two fields.
@deal.ensure(
    _VALID_ROUTE_CHECKS[2],
    message="routes require exactly two fields",
)
# Non-tuples are never valid routes.
@deal.ensure(
    _VALID_ROUTE_CHECKS[1],
    message="non-tuples are never valid routes",
)
# Return an actual Boolean.
@deal.ensure(
    _VALID_ROUTE_CHECKS[0],
    message="return an actual boolean",
)
# Check tagged route shape before the native event handler consumes its
# payload.
def _valid_route(candidate: object) -> bool:
    """Check the tag and shape before checking route-specific payloads."""
    if not isinstance(candidate, tuple):
        return False
    items = cast(tuple[object, ...], candidate)
    if len(items) != 2:
        return False
    tag = items[0]
    return isinstance(tag, str) and tag in (
        "action",
        "native",
        "text",
        "ignore",
    )


Route = (
    tuple[Literal["action"], str]
    | tuple[Literal["native"], int]
    | tuple[Literal["text"], str]
    | tuple[Literal["ignore"], None]
)


class _ModifierFlagsChecks(TypedDict):
    """Typed checks for modifier_flags."""

    p_01: Callable[[object], bool]
    p_02: Callable[[KeyEvent], bool]
    p_03: Callable[[KeyEvent, object], bool]


_MODIFIER_FLAGS_CHECKS: _ModifierFlagsChecks = {
    # Flag accessor belongs to a keyboard event record.
    "p_01": lambda self: isinstance(self, KeyEvent),
    # Keyboard event record has its stored flag field.
    "p_02": lambda self: hasattr(self, "modifiers"),
    # Accessor returns the stored native flag object unchanged.
    "p_03": lambda self, result: result is cast(object, self.modifiers),
}


@dataclass(frozen=True, slots=True)
class KeyEvent:
    """Immutable snapshot of the keyboard input and current shortcut state.

    The Qt adapter owns native platform classification and strips the keypad
    modifier before constructing this value. The routing policy consumes only
    this snapshot, without asking Qt for mutable widget state.
    """

    key: int
    modifiers: ModifierFlags
    enabled: bool
    repeat: bool
    value: str
    keypad_navigation: bool = False

    @property
    # Declare the expected exception types for this input domain.
    @deal.raises()
    # Declare the allowed effects of this adapter.
    @deal.has()
    # Keyboard event record has its stored flag field.
    @deal.pre(
        _MODIFIER_FLAGS_CHECKS["p_02"],
        message="keyboard event record has its stored flag field",
    )
    # Flag accessor belongs to a keyboard event record.
    @deal.pre(
        _MODIFIER_FLAGS_CHECKS["p_01"],
        message="flag accessor belongs to a keyboard event record",
    )
    # Accessor returns the stored native flag object unchanged.
    @deal.ensure(
        _MODIFIER_FLAGS_CHECKS["p_03"],
        message="accessor returns the stored native flag object unchanged",
    )
    # Expose the original Qt modifier representation without conversion or
    # copying.
    def modifier_flags(self) -> ModifierFlags:
        """Read the native flag value through its typed Qt boundary.

        The Qt5 SIP stub's flag wrapper has an incomplete base type;
        attribute lookup may therefore appear partly unknown to a checker.
        The stored native value is unchanged, including for invalid
        inputs deliberately challenged by Deal's preconditions.
        """
        return cast(ModifierFlags, self.modifiers)


_RoutePre = Callable[[KeyEvent], bool]
_RoutePost = Callable[[KeyEvent, object], bool]


class _RouteKeyPredicates(TypedDict):
    """Typed validators for route_key; each field has its own witness."""

    pre_00: Callable[[object], bool]
    pre_01: _RoutePre
    pre_02: _RoutePre
    pre_03: _RoutePre
    pre_04: _RoutePre
    pre_05: _RoutePre
    pre_06: _RoutePre
    ensure_07: _RoutePost
    ensure_08: _RoutePost
    ensure_09: _RoutePost
    ensure_10: _RoutePost
    ensure_11: _RoutePost
    ensure_12: _RoutePost
    ensure_13: _RoutePost
    ensure_14: _RoutePost
    ensure_15: _RoutePost
    ensure_16: _RoutePost
    ensure_17: _RoutePost


_ROUTE_KEY_PREDICATES: _RouteKeyPredicates = {
    # Check the outer KeyEvent type before validating dependent event fields.
    "pre_00": lambda event: isinstance(event, KeyEvent),
    # Require the record's text payload to be a Unicode string.
    "pre_01": lambda event: isinstance(cast(object, event.value), str),
    # Require its auto-repeat state to be a Boolean.
    "pre_02": lambda event: isinstance(cast(object, event.repeat), bool),
    # Require its shortcut toggle state to be a Boolean.
    "pre_03": lambda event: isinstance(cast(object, event.enabled), bool),
    # Require the stored modifier flags to have the selected native Qt
    # representation.
    "pre_04": lambda event: isinstance(
        cast(object, event.modifier_flags),
        (Mod, type(NO_MODIFIER | Mod.ShiftModifier)),
    ),
    # Require its logical key code to be an integer.
    "pre_05": lambda event: isinstance(cast(object, event.key), int),
    # Require its keypad navigation classification to be a Boolean.
    "pre_06": lambda event: isinstance(
        cast(object, event.keypad_navigation), bool
    ),
    # If no supported shortcut, navigation, edit or text route applies, require
    # the ignore route.
    "ensure_07": lambda event, result: (
        not (
            _shortcut(event.key, event.modifier_flags) is None
            and (
                event.enabled
                or (
                    event.key not in ARROW_KEYS
                    and (not event.keypad_navigation)
                )
            )
            and (
                not (
                    event.key in NAVIGATION and event.modifier_flags in _PLAIN
                )
            )
            and (
                not (
                    event.key in EDIT_KEYS
                    and enum_value(event.modifier_flags)
                    == enum_value(NO_MODIFIER)
                )
            )
            and (
                not accepts_text(event.value, event.key, event.modifier_flags)
            )
        )
        or result == ("ignore", None)
    ),
    # If no earlier route applies and typing is permitted, return the event
    # text unchanged.
    "ensure_08": lambda event, result: (
        not (
            _shortcut(event.key, event.modifier_flags) is None
            and (
                event.enabled
                or (
                    event.key not in ARROW_KEYS
                    and (not event.keypad_navigation)
                )
            )
            and (
                not (
                    event.key in NAVIGATION and event.modifier_flags in _PLAIN
                )
            )
            and (
                not (
                    event.key in EDIT_KEYS
                    and enum_value(event.modifier_flags)
                    == enum_value(NO_MODIFIER)
                )
            )
            and accepts_text(event.value, event.key, event.modifier_flags)
        )
        or result == ("text", event.value)
    ),
    # Return the mapped native edit command for permitted Return or Tab events.
    "ensure_09": lambda event, result: (
        not (
            (
                event.key in EDIT_KEYS
                and enum_value(event.modifier_flags) == enum_value(NO_MODIFIER)
            )
            and (event.enabled or not event.keypad_navigation)
        )
        or result == ("native", EDIT_KEYS[event.key])
    ),
    # Return the mapped native movement or extension based on Shift when
    # navigation is allowed.
    "ensure_10": lambda event, result: (
        not (
            (event.key in NAVIGATION and event.modifier_flags in _PLAIN)
            and (
                event.enabled
                or (
                    event.key not in ARROW_KEYS
                    and (not event.keypad_navigation)
                )
            )
        )
        or result
        == (
            "native",
            NAVIGATION[event.key][event.modifier_flags == Mod.ShiftModifier],
        )
    ),
    # If shortcuts are off and the key is a physical arrow, require ignore.
    "ensure_11": lambda event, result: (
        event.enabled
        or event.key not in ARROW_KEYS
        or result == ("ignore", None)
    ),
    # If shortcuts are off and a keypad alias is not a physical arrow, require
    # ignore.
    "ensure_12": lambda event, result: (
        event.enabled
        or not event.keypad_navigation
        or event.key in ARROW_KEYS
        or (result == ("ignore", None))
    ),
    # If enabled and repeating a command other than backspace, require ignore.
    "ensure_13": lambda event, result: (
        not (
            _shortcut(event.key, event.modifier_flags)
            not in (None, "backspace")
            and event.enabled
            and event.repeat
        )
        or result == ("ignore", None)
    ),
    # If enabled and repeating backspace, require its action route.
    "ensure_14": lambda event, result: (
        not (
            _shortcut(event.key, event.modifier_flags) == "backspace"
            and event.enabled
            and event.repeat
        )
        or result == ("action", "backspace")
    ),
    # If enabled and not repeating a recognized command, return that exact
    # action.
    "ensure_15": lambda event, result: (
        not (
            _shortcut(event.key, event.modifier_flags) is not None
            and event.enabled
            and (not event.repeat)
        )
        or result == ("action", _shortcut(event.key, event.modifier_flags))
    ),
    # If disabled and the event matches a recognized command, require ignore.
    "ensure_16": lambda event, result: (
        not (
            _shortcut(event.key, event.modifier_flags) is not None
            and (not event.enabled)
        )
        or result == ("ignore", None)
    ),
    # Delegate tag and payload validation for the returned route.
    "ensure_17": lambda event, result: _valid_route(result),
}


# Validate Unicode payloads before deciding which events can insert text.
@deal.pre(_ROUTE_KEY_PREDICATES["pre_01"], message="Unicode event payload")
# Require an explicit repeat flag so held keys cannot silently repeat commands.
@deal.pre(
    _ROUTE_KEY_PREDICATES["pre_02"], message="explicit auto-repeat state"
)
# Require an explicit shortcut toggle rather than implicit truthiness.
@deal.pre(_ROUTE_KEY_PREDICATES["pre_03"], message="explicit shortcut state")
# Require compatible native Qt flags before matching the shortcut allowlist.
@deal.pre(
    _ROUTE_KEY_PREDICATES["pre_04"], message="Qt modifier representation"
)
# Require an integer logical code for deterministic key-table lookup.
@deal.pre(_ROUTE_KEY_PREDICATES["pre_05"], message="Qt key code")
# Require the explicit keypad classification before routing ambiguous digits.
@deal.pre(
    _ROUTE_KEY_PREDICATES["pre_06"],
    message="explicit keypad navigation classification",
)
# Validate event record shape first so dependent field access is safe.
@deal.pre(_ROUTE_KEY_PREDICATES["pre_00"], message="keyboard event record")
# Declare routing as pure; the editor executes the selected action separately.
@deal.has()
# Declare no application exceptions for a valid keyboard event record.
@deal.raises()
# Consume unsupported events instead of passing them to hidden native commands.
@deal.ensure(
    _ROUTE_KEY_PREDICATES["ensure_07"], message="all other events consumed"
)
# Preserve the exact permitted Unicode payload rather than rewriting text.
@deal.ensure(
    _ROUTE_KEY_PREDICATES["ensure_08"],
    message="permitted Unicode input unchanged",
)
# Keep unmodified Return and Tab available except blocked keypad navigation.
@deal.ensure(
    _ROUTE_KEY_PREDICATES["ensure_09"],
    message="Return and Tab always available",
)
# Return the matching Scintilla movement or extension command when permitted.
@deal.ensure(
    _ROUTE_KEY_PREDICATES["ensure_10"],
    message="permitted ordinary and extended navigation preserved",
)
# When shortcuts are off, consume physical arrows even with modifiers or
# repeat.
@deal.ensure(
    _ROUTE_KEY_PREDICATES["ensure_11"],
    message=(
        "disabled physical arrows consumed regardless of modifiers or repeat"
    ),
)
# Block keypad navigation aliases before they can become digits or commands.
@deal.ensure(
    _ROUTE_KEY_PREDICATES["ensure_12"],
    message=(
        "disabled keypad navigation aliases consumed before text or commands"
    ),
)
# Ignore auto-repeat for commands other than backwards deletion.
@deal.ensure(
    _ROUTE_KEY_PREDICATES["ensure_13"],
    message="other commands never auto-repeat",
)
# Allow enabled backwards deletion to repeat one character operation at a time.
@deal.ensure(
    _ROUTE_KEY_PREDICATES["ensure_14"],
    message="backwards deletion may auto-repeat",
)
# Dispatch a recognized enabled nonrepeating command to its exact action.
@deal.ensure(
    _ROUTE_KEY_PREDICATES["ensure_15"],
    message="enabled single command dispatch",
)
# Consume recognized commands when keyboard shortcuts are disabled.
@deal.ensure(
    _ROUTE_KEY_PREDICATES["ensure_16"], message="disabled commands consumed"
)
# Validate the route tag and payload shape before the editor dispatches it.
@deal.ensure(
    _ROUTE_KEY_PREDICATES["ensure_17"],
    message="one recognized route with payload",
)
# Decide one deterministic route before the GUI dispatches, inserts or ignores
# an event.
def route_key(event: KeyEvent) -> Route:
    """Select exactly one route without modifying a widget or the clipboard."""
    if not event.enabled and (
        event.key in ARROW_KEYS or event.keypad_navigation
    ):
        # Consume physical arrows and native keypad aliases before dispatch
        # or text fallback: Num Lock and modifiers cannot bypass the toggle.
        return "ignore", None
    action = _shortcut(event.key, event.modifier_flags)
    if action is not None:
        # Disabled commands must not fall through to text or native editing.
        if event.enabled and (action == "backspace" or not event.repeat):
            return "action", action
    elif event.modifier_flags in _PLAIN and (
        message := NATIVE_COMMANDS.get(
            (event.key, cast(bool, event.modifier_flags == Mod.ShiftModifier))
        )
    ) is not None:
        return "native", message
    elif accepts_text(event.value, event.key, event.modifier_flags):
        return "text", event.value
    return "ignore", None
