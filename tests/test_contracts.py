"""Contract audit and deliberate negative controls.

Each precondition/postcondition is challenged individually through Deal's
public introspection API. These witnesses establish that the predicates can
reject invalid values; they are not a formal proof of logical independence.
"""

import itertools
import random
import unittest
from collections.abc import Callable
from enum import Enum
from typing import cast

import deal
from deal.introspection import Ensure, Has, Pre, Raises, get_contracts

from scratchpad_core import (
    complement,
    normalize,
    selection_bytes,
    typing_carets,
    union_ranges,
)
from scratchpad_keys import (
    ARROW_KEYS,
    NAVIGATION,
    Key,
    Mod,
    ModifierFlags,
    accepts_text,
    enum_value,
    is_keypad_navigation,
    route_key,
)

# Each row names a real decorator and supplies its own invalid input or
# hypothetical incorrect result. Do not execute any incorrect implementation.
N = Mod.NoModifier
SHIFT = Mod.ShiftModifier
CTRL = Mod.ControlModifier
ALT = Mod.AltModifier
META = Mod.MetaModifier
GROUP = Mod.GroupSwitchModifier
A = int(Key.Key_A)
BACK = int(Key.Key_Backspace)
LEFT = int(Key.Key_Left)
TAB = int(Key.Key_Tab)

# Precondition witnesses: the actual decorated function must reject them.
PRE: dict[Callable[..., object], list[tuple[str, tuple[object, ...]]]] = {
    normalize: [("clipboard payload is bytes", ("x",))],
    union_ranges: [
        ("repeatable range snapshot", (None, False)),
        ("pairs of offsets", ([(0,)], False)),
        ("integer byte coordinates", ([(True, 2)], False)),
        ("nonnegative offsets", ([(-1, 2)], False)),
        ("explicit empty-caret policy", ([], 1)),
    ],
    complement: [
        ("repeatable selection snapshot", (None, 2)),
        ("interval pairs", ([(0,)], 2)),
        ("integer positions", ([(False, 2)], 2)),
        ("integer document byte length", ([], 2.5)),
        ("nonnegative document length", ([], -1)),
        ("nonempty ranges inside document", ([(0, 0)], 2)),
        ("already canonical selection union", ([(0, 1), (1, 2)], 2)),
    ],
    selection_bytes: [
        ("byte document", ("abc", [])),
        ("repeatable ranges", (b"abc", None)),
        ("interval pairs", (b"abc", [(0,)])),
        ("integer offsets", (b"abc", [(0, 1.5)])),
        ("no negative indexing", (b"abc", [(-1, 1)])),
        ("nonempty selections", (b"abc", [(1, 1)])),
        ("end within document", (b"abc", [(0, 4)])),
        ("sorted and separated union", (b"abc", [(0, 1), (1, 2)])),
    ],
    typing_carets: [
        ("repeatable ranges", (None, 1, 2)),
        ("interval pairs", ([(0,)], 1, 2)),
        ("integer offsets", ([(0, 1.5)], 1, 2)),
        ("nonnegative integer insertion size", ([], -1, 2)),
        ("nonnegative integer document size", ([], 1, -2)),
        ("valid oriented positions", ([(0, 3)], 1, 2)),
        (
            "coalesced ranges, including standalone carets",
            ([(0, 1), (1, 2)], 1, 2),
        ),
    ],
    accepts_text: [
        ("Qt text is Unicode", (b"a", A, N)),
        ("Qt key code", ("a", "A", N)),
        ("Qt modifier flags", ("a", A, "none")),
    ],
    is_keypad_navigation: [
        ("logical Qt key code", ("2", N, 0, 0, True)),
        (
            "Qt keypad modifier representation",
            (int(Key.Key_2), "none", 0, 0, True),
        ),
        ("nonnegative native virtual key", (int(Key.Key_2), N, -1, 0, True)),
        ("nonnegative native scan code", (int(Key.Key_2), N, 0, -1, True)),
        ("explicit XKB platform flag", (int(Key.Key_2), N, 0, 0, 1)),
    ],
    route_key: [
        (
            "explicit keypad navigation classification",
            (A, N, True, False, "a", 1),
        ),
        ("Qt key code", ("A", N, True, False, "a")),
        ("Qt modifier representation", (A, "none", True, False, "a")),
        ("explicit shortcut state", (A, N, 1, False, "a")),
        ("explicit auto-repeat state", (A, N, True, 0, "a")),
        ("Unicode event payload", (A, N, True, False, b"a")),
    ],
}

# Postcondition witnesses: (contract label, valid arguments, wrong result).
POST: dict[
    Callable[..., object], list[tuple[str, tuple[object, ...], object]]
] = {
    normalize: [
        ("byte result", (b"a",), "a"),
        ("LF line endings", (b"a\rb",), b"a\rb"),
        ("no initial blank line", (b"a",), b"\na"),
        ("no final blank line", (b"a",), b"a\n"),
        ("trim initial indentation", (b" a",), b" a"),
        ("trim horizontal line endings", (b"a \nb",), b"a \nb"),
        ("blank input becomes empty", (b" \t\r",), b"x"),
        ("nonblank input retains content", (b"a",), b""),
        ("interior line count", (b"a\n\nb",), b"a\nb"),
        ("first line body preserved", (b"a\nb",), b"x\nb"),
        ("last line body and indentation preserved", (b"a\n b",), b"a\nb"),
        (
            "interior bodies, indentation and blank lines preserved",
            (b"a\n b\nc",),
            b"a\nb\nc",
        ),
    ],
    union_ranges: [
        ("editable range list", ([(1, 2)], False), ((1, 2),)),
        ("integer interval tuples", ([(1, 2)], False), [(1, 2.5)]),
        ("forward orientation", ([(1, 2)], True), [(2, 1)]),
        (
            "exclude empty selections when requested",
            ([(1, 1)], False),
            [(1, 1)],
        ),
        ("sorted separated components", ([(1, 3)], False), [(1, 2), (2, 3)]),
        ("every retained input interval covered", ([(1, 4)], False), [(1, 2)]),
        ("no unselected gap introduced", ([(0, 1), (2, 3)], False), [(0, 3)]),
        (
            "every component starts at a source start",
            ([(1, 3)], False),
            [(0, 3)],
        ),
        ("every component ends at a source end", ([(1, 3)], False), [(1, 4)]),
    ],
    complement: [
        ("mutable interval list", ([], 2), ((0, 2),)),
        ("integer interval tuples", ([], 2), [(0, 1.5)]),
        ("no empty or out-of-document gaps", ([], 2), [(0, 0)]),
        ("canonical gap order", ([], 2), [(1, 2), (0, 1)]),
        (
            "selected and inverted ranges do not overlap",
            ([(0, 1)], 2),
            [(0, 1)],
        ),
        ("complete document partition", ([(0, 1)], 2), []),
    ],
    selection_bytes: [
        ("byte output", (b"abc", [(0, 1)]), "a"),
        ("no separator or omitted bytes", (b"abc", [(0, 1), (2, 3)]), b"a c"),
        ("first selected segment", (b"abc", [(0, 1), (2, 3)]), b"xc"),
        ("last selected segment", (b"abc", [(0, 1), (2, 3)]), b"ax"),
        (
            "every intermediate selected segment in order",
            (b"abcde", [(0, 1), (2, 3), (4, 5)]),
            b"axe",
        ),
    ],
    typing_carets: [
        ("list for Scintilla", ([(0, 1)], 1, 2), ((1, 1),)),
        ("integer coordinate pairs", ([(0, 1)], 1, 2), [(1, 1.5)]),
        ("one caret per edit", ([(0, 1)], 1, 2), []),
        ("collapse selections after typing", ([(0, 1)], 1, 2), [(0, 1)]),
        ("carets inside resulting document", ([(0, 1)], 1, 2), [(3, 3)]),
        ("first caret follows inserted text", ([(0, 1)], 1, 2), [(0, 0)]),
        (
            "each later caret preserves intervening unedited bytes",
            ([(0, 1), (2, 3)], 1, 3),
            [(1, 1), (2, 2)],
        ),
    ],
    accepts_text: [
        ("explicit routing decision", ("a", A, N), 1),
        ("empty key text cannot insert", ("", A, N), True),
        ("reject control characters", ("\t", A, N), True),
        ("reject unpaired surrogates", ("\ud800", A, N), True),
        ("unmodified typing", ("a", A, N), False),
        ("shift typing", ("A", A, SHIFT), False),
        ("native AltGr", ("@", A, GROUP), False),
        ("Meta never inserts", ("a", A, META), True),
        (
            "Ctrl+Alt letter command is blocked",
            ("a", A, cast(ModifierFlags, CTRL | ALT)),
            True,
        ),
        (
            "emulated AltGr symbol",
            ("@", A, cast(ModifierFlags, CTRL | ALT)),
            False,
        ),
        (
            "emulated shifted AltGr symbol",
            ("@", A, cast(ModifierFlags, CTRL | ALT) | SHIFT),
            False,
        ),
        ("Control alone never types", ("a", A, CTRL), True),
        ("Alt alone never types", ("a", A, ALT), True),
        (
            "other modifier combinations are not typing",
            ("a", A, cast(ModifierFlags, CTRL | SHIFT)),
            True,
        ),
    ],
    is_keypad_navigation: [
        (
            "boolean keypad navigation classification",
            (int(Key.Key_2), N, 0, 0, True),
            1,
        ),
        (
            "Qt keypad-marked arrow or navigation alias recognized",
            (int(Key.Key_2), Mod.KeypadModifier, 0, 0, False),
            False,
        ),
        (
            "XKB native keypad navigation symbol recognized",
            (int(Key.Key_Home), N, 0xFF95, 0, True),
            False,
        ),
        (
            "XKB Num Lock arrow-position digit alias recognized",
            (int(Key.Key_2), N, 0xFFB2, 0, True),
            False,
        ),
        (
            "XKB keypad arrow position scancode fallback",
            (int(Key.Key_2), N, 0, 88, True),
            False,
        ),
        (
            "XKB keypad corner navigation scancode fallback",
            (int(Key.Key_Home), N, 0, 79, True),
            False,
        ),
        (
            "non-XKB native codes do not imply keypad navigation",
            (int(Key.Key_2), N, 0xFFB2, 88, False),
            True,
        ),
        (
            "XKB events without keypad navigation evidence stay ordinary",
            (int(Key.Key_2), N, 0x32, 11, True),
            True,
        ),
    ],
    route_key: [
        (
            (
                "disabled keypad navigation aliases "
                "consumed before text or commands"
            ),
            (int(Key.Key_2), N, False, False, "2", True),
            ("text", "2"),
        ),
        (
            "one recognized route with payload",
            (A, N, True, False, "a"),
            ("invalid", None),
        ),
        (
            "disabled commands consumed",
            (A, CTRL, False, False, "a"),
            ("text", "a"),
        ),
        (
            "enabled single command dispatch",
            (A, CTRL, True, False, "a"),
            ("ignore", None),
        ),
        (
            "backwards deletion may auto-repeat",
            (BACK, N, True, True, ""),
            ("ignore", None),
        ),
        (
            "other commands never auto-repeat",
            (A, CTRL, True, True, ""),
            ("action", "select_all"),
        ),
        (
            "permitted ordinary and extended navigation preserved",
            (LEFT, SHIFT, True, False, ""),
            ("ignore", None),
        ),
        (
            (
                "disabled physical arrows consumed "
                "regardless of modifiers or repeat"
            ),
            (LEFT, SHIFT, False, True, ""),
            ("native", NAVIGATION[LEFT][True]),
        ),
        (
            "Return and Tab always available",
            (TAB, N, False, False, "\t"),
            ("ignore", None),
        ),
        (
            "permitted Unicode input unchanged",
            (A, N, False, False, "å"),
            ("text", "a"),
        ),
        (
            "all other events consumed",
            (A, META, False, False, "a"),
            ("text", "a"),
        ),
    ],
}


def _validate_result(
    contract: Ensure, args: tuple[object, ...], incorrect: object
) -> None:
    """Challenge an individual Deal postcondition with a false result."""
    contract.validate(*args, result=incorrect)


class ContractTests(unittest.TestCase):
    """Audit Deal contract coverage and independent policy behavior."""

    def test_contract_inventory_and_all_predicate_negative_controls(
        self,
    ) -> None:
        """Verify contract inventory and all predicate negative controls."""
        for function, cases in PRE.items():
            with self.subTest(function=function.__name__):
                contracts = list(get_contracts(function))
                self.assertGreaterEqual(len(contracts), 15)
                pre = {c.message: c for c in contracts if isinstance(c, Pre)}
                post = {
                    c.message: c for c in contracts if isinstance(c, Ensure)
                }
                self.assertEqual(len(pre) + len(post) + 2, len(contracts))
                self.assertEqual(set(pre), {name for name, _ in cases})
                self.assertEqual(
                    set(post), {name for name, _, _ in POST[function]}
                )
                self.assertTrue(
                    any(
                        isinstance(c, Has) and not c.markers for c in contracts
                    )
                )
                self.assertTrue(
                    any(
                        isinstance(c, Raises) and not c.exceptions
                        for c in contracts
                    )
                )
                for name, args in cases:
                    with (
                        self.subTest(pre=name),
                        self.assertRaisesRegex(
                            deal.PreContractError, name.split(",")[0]
                        ),
                    ):
                        _ = function(*args)
                for name, args, incorrect in POST[function]:
                    with self.subTest(ensure=name):
                        # Verify the inputs themselves satisfy every
                        # precondition.
                        _ = function(*args)
                        with self.assertRaises(deal.PostContractError):
                            _validate_result(post[name], args, incorrect)

    def test_route_shape_rejects_malformed_tags(self) -> None:
        """Non-string and unhashable tags fail the shape contract cleanly."""
        shape = next(
            contract
            for contract in get_contracts(route_key)
            if isinstance(contract, Ensure)
            and contract.message == "one recognized route with payload"
        )
        args = (A, N, True, False, "a")
        self.assertEqual(route_key(*args), ("text", "a"))
        malformed: tuple[object, ...] = (
            ([1], None), ({"invalid": True}, None),
            (1, None), ("unknown", None)
        )
        for incorrect in malformed:
            with (
                self.subTest(result=incorrect),
                self.assertRaises(deal.PostContractError),
            ):
                _validate_result(shape, args, incorrect)

    def test_enum_value_accepts_only_integer_enum_payloads(self) -> None:
        """Qt6-style standard Enum values and native Qt5 flags both work."""
        enum_type = Enum("Example", {"INTEGER": 7, "TEXT": "7"})
        self.assertEqual(enum_value(enum_type.INTEGER), 7)
        self.assertEqual(enum_value(CTRL), 0x04000000)
        with self.assertRaisesRegex(TypeError, "must be an integer"):
            _ = enum_value(enum_type.TEXT)

    def test_random_interval_union_complement_and_extraction(self) -> None:
        """Verify random interval union complement and extraction."""
        rng = random.Random(231)
        data = bytes(range(32))
        for _ in range(300):
            raw = [
                (rng.randrange(33), rng.randrange(33))
                for _ in range(rng.randrange(15))
            ]
            expected = {i for a, b in raw for i in range(min(a, b), max(a, b))}
            ranges = union_ranges(raw, False)
            self.assertEqual(
                {i for a, b in ranges for i in range(a, b)}, expected
            )
            gaps = complement(ranges, len(data))
            self.assertEqual(
                {i for a, b in gaps for i in range(a, b)},
                set(range(32)) - expected,
            )
            self.assertEqual(
                selection_bytes(data, ranges),
                bytes(data[i] for i in sorted(expected)),
            )
            with_carets = union_ranges(raw, True)
            for a, b in raw:
                self.assertTrue(
                    any(
                        c <= min(a, b) <= max(a, b) <= d
                        for c, d in with_carets
                    )
                )
            self.assertEqual(
                {i for a, b in with_carets for i in range(a, b)}, expected
            )
            replacement = b"XYZ"
            output = data
            for a, b in reversed(with_carets):
                output = output[:a] + replacement + output[b:]
            carets = typing_carets(with_carets, len(replacement), len(data))
            for a, b in carets:
                self.assertEqual(a, b)
                self.assertEqual(output[a - len(replacement): a], replacement)

    def test_exhaustive_small_normalization_and_idempotence(self) -> None:
        """Verify exhaustive small normalization and idempotence."""
        for size in range(5):
            for chars in itertools.product(b"a \t\r\n\0", repeat=size):
                data = bytes(chars)
                result = normalize(data)
                self.assertEqual(normalize(result), result)
                self.assertEqual(
                    bytes(c for c in result if c not in b" \t\r\n"),
                    bytes(c for c in data if c not in b" \t\r\n"),
                )

    def test_keyboard_policy_combinations(self) -> None:
        """Verify keyboard policy combinations."""
        for flags in itertools.product((False, True), repeat=5):
            mods: ModifierFlags = N
            for bit, flag in zip(
                flags, (SHIFT, CTRL, ALT, META, GROUP), strict=True
            ):
                if bit:
                    mods = cast(ModifierFlags, mods | flag)
            # All combinations must preserve exact Qt flag comparisons.
            for flag in (N, CTRL, ALT):
                self.assertEqual(
                    mods == flag, enum_value(mods) == enum_value(flag)
                )
            for value in ("", "a", "@", "å", "🙂", "\t", "\ud800"):
                decision = accepts_text(value, A, mods)
                for enabled, repeat in itertools.product(
                    (False, True), repeat=2
                ):
                    route, payload = route_key(A, mods, enabled, repeat, value)
                    if route == "text":
                        self.assertTrue(decision)
                        self.assertEqual(payload, value)
                    if not enabled:
                        self.assertNotEqual(route, "action")

    def test_arrow_routes_obey_toggle(self) -> None:
        """Verify arrow routes obey toggle."""
        # Cover all modifier combinations, auto-repeat and even a synthetic
        # printable payload: disabled arrow events must never become typing.
        for flags in itertools.product((False, True), repeat=6):
            mods: ModifierFlags = N
            for bit, flag in zip(
                flags,
                (SHIFT, CTRL, ALT, META, GROUP, Mod.KeypadModifier),
                strict=True,
            ):
                if bit:
                    mods = cast(ModifierFlags, mods | flag)
            for key, repeat, value in itertools.product(
                ARROW_KEYS, (False, True), ("", "x")
            ):
                self.assertEqual(
                    route_key(int(key), mods, False, repeat, value),
                    ("ignore", None),
                )
        for key, mods, repeat in itertools.product(
            ARROW_KEYS, (N, SHIFT), (False, True)
        ):
            self.assertEqual(
                route_key(int(key), mods, True, repeat, ""),
                ("native", NAVIGATION[key][mods == SHIFT]),
            )
        # The request applies only to arrow keys, not Home/End/Page navigation.
        for key in (
            Key.Key_Home,
            Key.Key_End,
            Key.Key_PageUp,
            Key.Key_PageDown,
        ):
            for mods in (N, SHIFT):
                self.assertEqual(
                    route_key(int(key), mods, False, False, ""),
                    ("native", NAVIGATION[key][mods == SHIFT]),
                )

    def test_keypad_aliases_and_native_fallback(self) -> None:
        """Verify keypad aliases and native fallback."""
        # The keycodes are independently specified by the XKB evdev map.
        for digit, keysym, scancode in (
            (2, 0xFFB2, 88),
            (4, 0xFFB4, 83),
            (6, 0xFFB6, 85),
            (8, 0xFFB8, 80),
        ):
            key = ord(str(digit))
            for mods, native, scan, xkb in (
                (Mod.KeypadModifier, 0, 0, False),
                (N, keysym, 0, True),
                (N, 0, scancode, True),
                (SHIFT, keysym, scancode, True),
            ):
                self.assertTrue(
                    is_keypad_navigation(key, mods, native, scan, xkb)
                )
                for repeat in (False, True):
                    self.assertEqual(
                        route_key(key, N, False, repeat, str(digit), True),
                        ("ignore", None),
                    )
                    self.assertEqual(
                        route_key(key, N, True, repeat, str(digit), True),
                        ("text", str(digit)),
                    )
            self.assertFalse(
                is_keypad_navigation(key, N, digit + 48, digit + 9, True)
            )
            self.assertFalse(
                is_keypad_navigation(key, N, keysym, scancode, False)
            )
            self.assertEqual(
                route_key(key, N, False, False, str(digit)),
                ("text", str(digit)),
            )
        for key, keysym, scan in (
            (Key.Key_Home, 0xFF95, 79),
            (Key.Key_End, 0xFF9C, 87),
            (Key.Key_PageUp, 0xFF9A, 81),
            (Key.Key_PageDown, 0xFF9B, 89),
        ):
            self.assertTrue(
                is_keypad_navigation(int(key), N, keysym, scan, True)
            )
            self.assertEqual(
                route_key(int(key), N, False, False, "", True),
                ("ignore", None),
            )
            self.assertEqual(
                route_key(int(key), N, False, False, ""),
                ("native", NAVIGATION[key][0]),
            )
        for key in (
            Key.Key_0,
            Key.Key_1,
            Key.Key_3,
            Key.Key_5,
            Key.Key_7,
            Key.Key_9,
            Key.Key_Plus,
        ):
            self.assertFalse(
                is_keypad_navigation(int(key), Mod.KeypadModifier, 0, 0, True)
            )

    def test_route_keyword_binding_and_default_keypad_state(self) -> None:
        """Deal binds named inputs and fills the omitted optional argument."""
        self.assertEqual(
            route_key(
                key=A, modifiers=N, enabled=False, repeat=False, value="a"
            ),
            ("text", "a"),
        )
        self.assertEqual(
            route_key(
                key=A,
                modifiers=N,
                enabled=False,
                repeat=False,
                value="a",
                keypad_navigation=True,
            ),
            ("ignore", None),
        )
        # Use a deliberately invalid runtime value through the existing
        # generic test boundary, rather than weakening the typed public API.
        check = cast(Callable[..., object], route_key)
        with self.assertRaisesRegex(
            deal.PreContractError, "explicit keypad navigation classification"
        ):
            _ = check(
                key=A,
                modifiers=N,
                enabled=False,
                repeat=False,
                value="a",
                keypad_navigation="invalid",
            )
