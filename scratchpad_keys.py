# Keyboard allowlist, Unicode typing, keypad detection and command routing.

"""Command tables and contracted keyboard policy.

Keeping the allowlist separate makes the application easier to audit:
both mouse and keyboard cursor motion use the same native message IDs.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from operator import attrgetter
from typing import TYPE_CHECKING, ClassVar, Literal, cast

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
    ASCII_KEY_FOLDS,
    EDIT_KEYS,
    INSERTABLE_TEXT,
    KEYPAD_ARROW_DIGITS,
    NATIVE_COMMANDS,
    NAVIGATION,
    SHORTCUTS,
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
from scratchpad_route_contracts import validate_route as _valid_route

if TYPE_CHECKING:
    from scratchpad_types import ReadOnlyAccessor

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
# Fixed-order immutable predicate table; each slot retains its signature.
_ACCEPTS_TEXT_PREDICATES: tuple[
    Callable[[str, int, object], bool],
    Callable[[str, object, ModifierFlags], bool],
    Callable[[object, int, ModifierFlags], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, bool], bool],
    Callable[[str, int, ModifierFlags, object], bool],
] = (
    # Accept only native Qt modifier values or the native combined-flag type.
    lambda value, key, modifiers: isinstance(
        modifiers, (Mod, type(NO_MODIFIER | Mod.ShiftModifier))
    ),
    # Require the integer logical key used to look up commands.
    lambda value, key, modifiers: isinstance(key, int),
    # Require a Python Unicode string as the event's text payload.
    lambda value, key, modifiers: isinstance(value, str),
    # If modifiers are outside the known policies and have neither GroupSwitch
    # nor Meta, reject insertion.
    lambda value, key, modifiers, result: (
        modifiers
        in _PLAIN + _EMULATED_ALTGR + (Mod.ControlModifier, Mod.AltModifier)
        or bool(modifiers & (Mod.GroupSwitchModifier | Mod.MetaModifier))
        or (not result)
    ),
    # If the numeric modifier is exactly Alt, require a false result.
    lambda value, key, modifiers, result: (
        enum_value(modifiers) != enum_value(Mod.AltModifier) or not result
    ),
    # If the numeric modifier is exactly Control, require a false result.
    lambda value, key, modifiers, result: (
        enum_value(modifiers) != enum_value(Mod.ControlModifier) or not result
    ),
    # Accept ordinary nonmatching-letter text with emulated AltGr plus Shift.
    lambda value, key, modifiers, result: (
        not (
            (INSERTABLE_TEXT.fullmatch(value) is not None)
            and modifiers == _ALTGR | Mod.ShiftModifier
            and value.casefold() != ASCII_KEY_FOLDS.get(key)
        )
        or result
    ),
    # Accept ordinary nonmatching-letter text with emulated AltGr.
    lambda value, key, modifiers, result: (
        not (
            (INSERTABLE_TEXT.fullmatch(value) is not None)
            and modifiers == _ALTGR
            and value.casefold() != ASCII_KEY_FOLDS.get(key)
        )
        or result
    ),
    # Reject ordinary text matching its ASCII key under emulated AltGr
    # combinations.
    lambda value, key, modifiers, result: (
        not (
            (INSERTABLE_TEXT.fullmatch(value) is not None)
            and modifiers in _EMULATED_ALTGR
            and (value.casefold() == ASCII_KEY_FOLDS.get(key))
        )
        or not result
    ),
    # Require a false result when the Meta bit is present.
    lambda value, key, modifiers, result: (
        not bool(modifiers & Mod.MetaModifier) or not result
    ),
    # Accept ordinary GroupSwitch text unless the Meta bit is also present.
    lambda value, key, modifiers, result: (
        not (
            (INSERTABLE_TEXT.fullmatch(value) is not None)
            and bool(modifiers & Mod.GroupSwitchModifier)
            and (not bool(modifiers & Mod.MetaModifier))
        )
        or result
    ),
    # Require a true result for ordinary text with exactly Shift.
    lambda value, key, modifiers, result: (
        not (
            INSERTABLE_TEXT.fullmatch(value) is not None
            and modifiers == Mod.ShiftModifier
        )
        or result
    ),
    # Require a true result for ordinary text with no modifier.
    lambda value, key, modifiers, result: (
        not (
            INSERTABLE_TEXT.fullmatch(value) is not None
            and modifiers == NO_MODIFIER
        ) or result
    ),
    # Reject a payload containing a Unicode surrogate-category code point.
    lambda value, key, modifiers, result: (
        not any(unicodedata.category(c) == "Cs" for c in value) or not result
    ),
    # Reject a payload containing a Unicode control-category code point.
    lambda value, key, modifiers, result: (
        not any(unicodedata.category(c) == "Cc" for c in value) or not result
    ),
    # Require a false result whenever the text payload is empty.
    lambda value, key, modifiers, result: (
        bool(value) or not result
    ),
    # Require the typing classification to be a Boolean.
    lambda value, key, modifiers, result: isinstance(
        result, bool
    ),
)


# Require real Qt modifier flags before evaluating modifier combinations.
@deal.pre(_ACCEPTS_TEXT_PREDICATES[0], message="Qt modifier flags")
# Require the integer logical key used by the command tables.
@deal.pre(_ACCEPTS_TEXT_PREDICATES[1], message="Qt key code")
# Require Unicode text so character-category checks are well defined.
@deal.pre(_ACCEPTS_TEXT_PREDICATES[2], message="Qt text is Unicode")
# Declare a pure classification; no event dispatch or text insertion occurs.
@deal.has()
# Declare no application exceptions for a valid Qt event snapshot.
@deal.raises()
# Reject modifier combinations not covered by the explicit typing policies.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[3],
    message="other modifier combinations are not typing",
)
# Reject Alt-only events so menu or command gestures cannot insert text.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[4], message="Alt alone never types"
)
# Reject Control-only events so unbound shortcuts cannot insert letters.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[5], message="Control alone never types"
)
# Allow genuine shifted AltGr symbols while excluding matching ASCII commands.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[6],
    message="emulated shifted AltGr symbol",
)
# Allow an emulated AltGr symbol without confusing it with a letter shortcut.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[7], message="emulated AltGr symbol"
)
# Reject Ctrl+Alt letter gestures even when Qt supplies ordinary text.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[8],
    message="Ctrl+Alt letter command is blocked",
)
# Reject every Meta combination, including otherwise valid AltGr input.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[9], message="Meta never inserts"
)
# Accept genuine GroupSwitch text only when Meta is not also present.
@deal.ensure(_ACCEPTS_TEXT_PREDICATES[10], message="native AltGr")
# Accept ordinary Shift text, preserving uppercase and shifted symbols.
@deal.ensure(_ACCEPTS_TEXT_PREDICATES[11], message="shift typing")
# Accept ordinary unmodified Unicode so normal typing remains available.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[12], message="unmodified typing"
)
# Reject surrogate code points that cannot be encoded as valid UTF-8 text.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[13], message="reject unpaired surrogates"
)
# Reject control code points; Return and Tab are routed separately.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[14], message="reject control characters"
)
# An empty event payload describes no text to insert.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[15],
    message="empty key text cannot insert",
)
# Require a Boolean classification rather than an ambiguous truthy result.
@deal.ensure(
    _ACCEPTS_TEXT_PREDICATES[16], message="explicit routing decision"
)
# Enforce the typing allowlist before arbitrary Qt key text reaches the
# document.
def accepts_text(value: str, key: int, modifiers: ModifierFlags) -> bool:
    """Decide whether an event represents ordinary Unicode input.

    The explicit allowlist prevents ordinary Ctrl/Alt combinations from
    accidentally inserting text after the command-key bindings are cleared.
    """
    if INSERTABLE_TEXT.fullmatch(value) is None:
        return False
    if modifiers in _PLAIN:
        return True
    if bool(modifiers & Mod.GroupSwitchModifier) and not bool(
        modifiers & Mod.MetaModifier
    ):
        return True
    if modifiers in _EMULATED_ALTGR:
        return value.casefold() != ASCII_KEY_FOLDS.get(key)
    return False


# Fixed-order immutable predicate table; each slot retains its signature.
_IS_KEYPAD_NAVIGATION_PREDICATES: tuple[
    Callable[[int, ModifierFlags, int, int, object], bool],
    Callable[[int, ModifierFlags, int, object, bool], bool],
    Callable[[int, ModifierFlags, object, int, bool], bool],
    Callable[[int, object, int, int, bool], bool],
    Callable[[object, ModifierFlags, int, int, bool], bool],
    Callable[[int, ModifierFlags, int, int, bool, bool], bool],
    Callable[[int, ModifierFlags, int, int, bool, bool], bool],
    Callable[[int, ModifierFlags, int, int, bool, bool], bool],
    Callable[[int, ModifierFlags, int, int, bool, bool], bool],
    Callable[[int, ModifierFlags, int, int, bool, bool], bool],
    Callable[[int, ModifierFlags, int, int, bool, bool], bool],
    Callable[[int, ModifierFlags, int, int, bool, bool], bool],
    Callable[[int, ModifierFlags, int, int, bool, object], bool],
] = (
    # Require the XKB backend decision to be a Boolean.
    lambda key, modifiers, keysym, scancode, xkb: isinstance(
        xkb, bool
    ),
    # Require the physical scan code to be an integer at least zero.
    lambda key, modifiers, keysym, scancode, xkb: (
        isinstance(scancode, int) and scancode >= 0
    ),
    # Require the native virtual key to be an integer at least zero.
    lambda key, modifiers, keysym, scancode, xkb: (
        isinstance(keysym, int) and keysym >= 0
    ),
    # Accept native modifier values or the native combined-flag type.
    lambda key, modifiers, keysym, scancode, xkb: isinstance(
        modifiers, (Mod, type(NO_MODIFIER | Mod.ShiftModifier))
    ),
    # Require the logical key to be an integer.
    lambda key, modifiers, keysym, scancode, xkb: isinstance(
        key, int
    ),
    # When XKB is active and no supported keypad evidence exists, require a
    # false result.
    lambda key, modifiers, keysym, scancode, xkb, result: (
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
    lambda key, modifiers, keysym, scancode, xkb, result: (
        xkb
        or bool(
            bool(modifiers & Mod.KeypadModifier)
            and key in _KEYPAD_NAVIGATION_KEYS
        )
        or (not result)
    ),
    # Accept an XKB corner scan code paired with a compatible navigation key.
    lambda key, modifiers, keysym, scancode, xkb, result: (
        not (xkb and key in NAVIGATION and (scancode in _XKB_CORNER_SCANCODES))
        or result
    ),
    # Accept an XKB arrow scan code paired with a plausible logical key.
    lambda key, modifiers, keysym, scancode, xkb, result: (
        not (
            xkb
            and key in _XKB_ARROW_CANDIDATES
            and (scancode in _XKB_ARROW_SCANCODES)
        )
        or result
    ),
    # Accept an XKB keysym explicitly identifying a keypad arrow-position
    # digit.
    lambda key, modifiers, keysym, scancode, xkb, result: (
        not (xkb and keysym in _XKB_KEYPAD_ARROW_DIGITS) or result
    ),
    # Accept an XKB keysym explicitly identifying keypad navigation.
    lambda key, modifiers, keysym, scancode, xkb, result: (
        not (xkb and keysym in _XKB_KEYPAD_NAVIGATION) or result
    ),
    # Accept the Qt keypad flag only when paired with a supported logical key.
    lambda key, modifiers, keysym, scancode, xkb, result: (
        not (
            bool(modifiers & Mod.KeypadModifier)
            and key in _KEYPAD_NAVIGATION_KEYS
        )
        or result
    ),
    # Require the keypad classification to be a Boolean.
    lambda key, modifiers, keysym, scancode, xkb, result: (
        isinstance(result, bool)
    ),
)


# Require an explicit Boolean platform decision before interpreting XKB codes.
@deal.pre(
    _IS_KEYPAD_NAVIGATION_PREDICATES[0],
    message="explicit XKB platform flag",
)
# Allow zero for missing scancodes but reject negative or noninteger codes.
@deal.pre(
    _IS_KEYPAD_NAVIGATION_PREDICATES[1],
    message="nonnegative native scan code",
)
# Allow zero for missing native keysyms but reject invalid negative codes.
@deal.pre(
    _IS_KEYPAD_NAVIGATION_PREDICATES[2],
    message="nonnegative native virtual key",
)
# Require native Qt flags so the portable KeypadModifier test is meaningful.
@deal.pre(
    _IS_KEYPAD_NAVIGATION_PREDICATES[3],
    message="Qt keypad modifier representation",
)
# Require the integer logical key used to corroborate physical keypad identity.
@deal.pre(
    _IS_KEYPAD_NAVIGATION_PREDICATES[4], message="logical Qt key code"
)
# Declare a pure classification, independent of widgets or keyboard state.
@deal.has()
# Declare no application exceptions for valid native key metadata.
@deal.raises()
# Do not block ordinary keys when none of the supported XKB signals matches.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES[5],
    message="XKB events without keypad navigation evidence stay ordinary",
)
# Do not interpret XKB numbers as keypad evidence on a different backend.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES[6],
    message="non-XKB native codes do not imply keypad navigation",
)
# Recognize keypad corner positions only with a compatible navigation key.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES[7],
    message="XKB keypad corner navigation scancode fallback",
)
# Recognize physical arrow positions when the logical key is a plausible alias.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES[8],
    message="XKB keypad arrow position scancode fallback",
)
# Recognize Num Lock digit aliases from their XKB keypad-specific keysyms.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES[9],
    message="XKB Num Lock arrow-position digit alias recognized",
)
# Recognize explicit native keypad navigation keysyms even without Qt flags.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES[10],
    message="XKB native keypad navigation symbol recognized",
)
# Honor Qt's portable keypad flag only for the supported navigation keys.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES[11],
    message="Qt keypad-marked arrow or navigation alias recognized",
)
# Return a real Boolean for deterministic downstream shortcut suppression.
@deal.ensure(
    _IS_KEYPAD_NAVIGATION_PREDICATES[12],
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


Route = (
    tuple[Literal["action"], str]
    | tuple[Literal["native"], int]
    | tuple[Literal["text"], str]
    | tuple[Literal["ignore"], None]
)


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

    # Describe the public alias to type checkers without adding a field.
    if TYPE_CHECKING:
        modifier_flags: ClassVar[ReadOnlyAccessor[KeyEvent, ModifierFlags]]


# CPython 3.14.3 inspects inline property getters for Python closures when
# creating slots. Install the C-level getter on the finished class and give
# the descriptor the same name it would receive in the class body.
if not TYPE_CHECKING:
    KeyEvent.modifier_flags = property(attrgetter("modifiers"))
    KeyEvent.modifier_flags.__set_name__(KeyEvent, "modifier_flags")


_RoutePre = Callable[[KeyEvent], bool]
_RoutePost = Callable[[KeyEvent, object], bool]


# Index native movement by the complete modifier mask, not a Boolean
# shift projection which could accept an unsupported modifier combination.
_NATIVE_ROUTES: dict[tuple[int, ModifierFlags], int] = {
    (key, _PLAIN[shifted]): message
    for (key, shifted), message in NATIVE_COMMANDS.items()
}


# Fixed-order immutable predicate table; each slot retains its signature.
_ROUTE_KEY_PREDICATES: tuple[
    Callable[[object], bool],
    _RoutePre,
    _RoutePre,
    _RoutePre,
    _RoutePre,
    _RoutePre,
    _RoutePre,
    _RoutePost,
    _RoutePost,
    _RoutePost,
    _RoutePost,
    _RoutePost,
    _RoutePost,
    _RoutePost,
    _RoutePost,
    _RoutePost,
    _RoutePost,
    _RoutePost,
] = (
    # Check the outer KeyEvent type before validating dependent event fields.
    lambda event: isinstance(event, KeyEvent),
    # Require the record's text payload to be a Unicode string.
    lambda event: isinstance(cast(object, event.value), str),
    # Require its auto-repeat state to be a Boolean.
    lambda event: isinstance(cast(object, event.repeat), bool),
    # Require its shortcut toggle state to be a Boolean.
    lambda event: isinstance(cast(object, event.enabled), bool),
    # Require the stored modifier flags to have the selected native Qt
    # representation.
    lambda event: isinstance(
        cast(object, event.modifier_flags),
        (Mod, type(NO_MODIFIER | Mod.ShiftModifier)),
    ),
    # Require its logical key code to be an integer.
    lambda event: isinstance(cast(object, event.key), int),
    # Require its keypad navigation classification to be a Boolean.
    lambda event: isinstance(
        cast(object, event.keypad_navigation), bool
    ),
    # If no supported shortcut, navigation, edit or text route applies, require
    # the ignore route.
    lambda event, result: (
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
    lambda event, result: (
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
    lambda event, result: (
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
    lambda event, result: (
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
    lambda event, result: (
        event.enabled
        or event.key not in ARROW_KEYS
        or result == ("ignore", None)
    ),
    # If shortcuts are off and a keypad alias is not a physical arrow, require
    # ignore.
    lambda event, result: (
        event.enabled
        or not event.keypad_navigation
        or event.key in ARROW_KEYS
        or (result == ("ignore", None))
    ),
    # If enabled and repeating a command other than backspace, require ignore.
    lambda event, result: (
        not (
            _shortcut(event.key, event.modifier_flags)
            not in (None, "backspace")
            and event.enabled
            and event.repeat
        )
        or result == ("ignore", None)
    ),
    # If enabled and repeating backspace, require its action route.
    lambda event, result: (
        not (
            _shortcut(event.key, event.modifier_flags) == "backspace"
            and event.enabled
            and event.repeat
        )
        or result == ("action", "backspace")
    ),
    # If enabled and not repeating a recognized command, return that exact
    # action.
    lambda event, result: (
        not (
            _shortcut(event.key, event.modifier_flags) is not None
            and event.enabled
            and (not event.repeat)
        )
        or result == ("action", _shortcut(event.key, event.modifier_flags))
    ),
    # If disabled and the event matches a recognized command, require ignore.
    lambda event, result: (
        not (
            _shortcut(event.key, event.modifier_flags) is not None
            and (not event.enabled)
        )
        or result == ("ignore", None)
    ),
    # Delegate tag and payload validation for the returned route.
    lambda event, result: _valid_route(result),
)


# Validate Unicode payloads before deciding which events can insert text.
@deal.pre(_ROUTE_KEY_PREDICATES[1], message="Unicode event payload")
# Require an explicit repeat flag so held keys cannot silently repeat commands.
@deal.pre(
    _ROUTE_KEY_PREDICATES[2], message="explicit auto-repeat state"
)
# Require an explicit shortcut toggle rather than implicit truthiness.
@deal.pre(_ROUTE_KEY_PREDICATES[3], message="explicit shortcut state")
# Require compatible native Qt flags before matching the shortcut allowlist.
@deal.pre(
    _ROUTE_KEY_PREDICATES[4], message="Qt modifier representation"
)
# Require an integer logical code for deterministic key-table lookup.
@deal.pre(_ROUTE_KEY_PREDICATES[5], message="Qt key code")
# Require the explicit keypad classification before routing ambiguous digits.
@deal.pre(
    _ROUTE_KEY_PREDICATES[6],
    message="explicit keypad navigation classification",
)
# Validate event record shape first so dependent field access is safe.
@deal.pre(_ROUTE_KEY_PREDICATES[0], message="keyboard event record")
# Declare routing as pure; the editor executes the selected action separately.
@deal.has()
# Declare no application exceptions for a valid keyboard event record.
@deal.raises()
# Consume unsupported events instead of passing them to hidden native commands.
@deal.ensure(
    _ROUTE_KEY_PREDICATES[7], message="all other events consumed"
)
# Preserve the exact permitted Unicode payload rather than rewriting text.
@deal.ensure(
    _ROUTE_KEY_PREDICATES[8],
    message="permitted Unicode input unchanged",
)
# Keep unmodified Return and Tab available except blocked keypad navigation.
@deal.ensure(
    _ROUTE_KEY_PREDICATES[9],
    message="Return and Tab always available",
)
# Return the matching Scintilla movement or extension command when permitted.
@deal.ensure(
    _ROUTE_KEY_PREDICATES[10],
    message="permitted ordinary and extended navigation preserved",
)
# When shortcuts are off, consume physical arrows even with modifiers or
# repeat.
@deal.ensure(
    _ROUTE_KEY_PREDICATES[11],
    message=(
        "disabled physical arrows consumed regardless of modifiers or repeat"
    ),
)
# Block keypad navigation aliases before they can become digits or commands.
@deal.ensure(
    _ROUTE_KEY_PREDICATES[12],
    message=(
        "disabled keypad navigation aliases consumed before text or commands"
    ),
)
# Ignore auto-repeat for commands other than backwards deletion.
@deal.ensure(
    _ROUTE_KEY_PREDICATES[13],
    message="other commands never auto-repeat",
)
# Allow enabled backwards deletion to repeat one character operation at a time.
@deal.ensure(
    _ROUTE_KEY_PREDICATES[14],
    message="backwards deletion may auto-repeat",
)
# Dispatch a recognized enabled nonrepeating command to its exact action.
@deal.ensure(
    _ROUTE_KEY_PREDICATES[15],
    message="enabled single command dispatch",
)
# Consume recognized commands when keyboard shortcuts are disabled.
@deal.ensure(
    _ROUTE_KEY_PREDICATES[16], message="disabled commands consumed"
)
# Validate the route tag and payload shape before the editor dispatches it.
@deal.ensure(
    _ROUTE_KEY_PREDICATES[17],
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
    elif (
        message := _NATIVE_ROUTES.get(
            (event.key, event.modifier_flags)
        )
    ) is not None:
        return "native", message
    elif accepts_text(event.value, event.key, event.modifier_flags):
        return "text", event.value
    return "ignore", None
