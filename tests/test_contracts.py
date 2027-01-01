# Deal introspection inventory, negative controls and pure-policy checks.

"""Contract audit and deliberate negative controls.

Each precondition/postcondition is challenged individually through Deal's
public introspection API. These witnesses establish that the predicates can
reject invalid values; they are not a formal proof of logical independence.
"""

import itertools
import json
import unittest
from collections.abc import Callable, Iterable, Iterator
from dataclasses import replace
from enum import Enum, IntEnum
from pathlib import Path
from typing import Protocol, cast
from unittest.mock import Mock

import deal
import deal.introspection
from deal.introspection import Contract, Ensure, Has, Pre, Raises

from scratchpad_core import (
    Range,
    TypingPlan,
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
    KeyEvent,
    Mod,
    ModifierFlags,
    accepts_text,
    enum_value,
    is_keypad_navigation,
    route_key,
)
from scratchpad_qt import NO_MODIFIER

# The installed Deal 4.24.6 introspection functions accept unannotated
# callables and arguments. Describe the actual subset used by the audit
# without reimplementing validation, replacing witnesses or ignoring errors.


class _IntrospectionAPI(Protocol):
    """Public Deal contract enumeration used by the audit."""

    # Specify the library introspection entry point used to enumerate actual
    # wrappers.
    def get_contracts(
        self, func: Callable[..., object]
    ) -> Iterator[Contract]:
        """Iterate over the original library contract wrappers."""
        raise NotImplementedError

    # Describe access to the original function behind Deal's decorated
    # callable.
    def unwrap(self, func: Callable[..., object]) -> Callable[..., object]:
        """Obtain the original function behind Deal's runtime wrapper."""
        raise NotImplementedError


class _ResultValidator(Protocol):
    """Subset of the native validator used to challenge postconditions."""

    @property
    # Expose the actual wrapper's exception metadata to the inventory audit.
    def exception_type(self) -> type[Exception]:
        """Expose the exception declared by the real contract wrapper."""
        raise NotImplementedError

    # Describe the library operation that checks a hypothetical postcondition
    # result.
    def validate(self, *args: object, result: object) -> None:
        """Validate a hypothetical result against the original predicate."""
        raise NotImplementedError


# A structural assignment checks compatibility against the installed module.
# The interface describes parameter types missing from upstream annotations;
# it does not manufacture a replacement contract object or fake validation.
introspection_api: _IntrospectionAPI = deal.introspection

# Each row names a real decorator and supplies its own invalid input or
# hypothetical incorrect result. Do not execute any incorrect implementation.
N = NO_MODIFIER
SHIFT = Mod.ShiftModifier
CTRL = Mod.ControlModifier
ALT = Mod.AltModifier
META = Mod.MetaModifier
GROUP = Mod.GroupSwitchModifier
A = int(Key.Key_A)
BACK = int(Key.Key_Backspace)
LEFT = int(Key.Key_Left)
TAB = int(Key.Key_Tab)
_VALID_KEY_EVENT = KeyEvent(A, N, True, False, "a")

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
        ("keyboard event record", (None,)),
        (
            "explicit keypad navigation classification",
            (replace(_VALID_KEY_EVENT, keypad_navigation=1),),
        ),
        ("Qt key code", (replace(_VALID_KEY_EVENT, key="A"),)),
        (
            "Qt modifier representation",
            (replace(_VALID_KEY_EVENT, modifiers="none"),),
        ),
        ("explicit shortcut state", (replace(_VALID_KEY_EVENT, enabled=1),)),
        ("explicit auto-repeat state", (replace(_VALID_KEY_EVENT, repeat=0),)),
        ("Unicode event payload", (replace(_VALID_KEY_EVENT, value=b"a"),)),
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
        ("typing plan record", ([(0, 1)], 1, 2), None),
        (
            "integer final document length",
            ([(0, 1)], 1, 2),
            replace(TypingPlan([(1, 1)], 2), final_length=2.0),
        ),
        (
            "final document length accounts for all replaced bytes",
            ([(0, 1)], 1, 2),
            TypingPlan([(1, 1)], 3),
        ),
        (
            "list for Scintilla",
            ([(0, 1)], 1, 2),
            replace(TypingPlan([(1, 1)], 2), carets=((1, 1),)),
        ),
        (
            "integer coordinate pairs",
            ([(0, 1)], 1, 2),
            replace(TypingPlan([(1, 1)], 2), carets=[(1, 1.5)]),
        ),
        (
            "one caret per edit",
            ([(0, 1)], 1, 2),
            TypingPlan([], 2),
        ),
        (
            "collapse selections after typing",
            ([(0, 1)], 1, 2),
            TypingPlan([(0, 1)], 2),
        ),
        (
            "carets inside resulting document",
            ([(0, 1)], 1, 2),
            TypingPlan([(3, 3)], 2),
        ),
        (
            "first caret follows inserted text",
            ([(0, 1)], 1, 2),
            TypingPlan([(0, 0)], 2),
        ),
        (
            "each later caret preserves intervening unedited bytes",
            ([(0, 1), (2, 3)], 1, 3),
            TypingPlan([(1, 1), (2, 2)], 3),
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
            (KeyEvent(int(Key.Key_2), N, False, False, "2", True),),
            ("text", "2"),
        ),
        (
            "one recognized route with payload",
            (KeyEvent(A, N, True, False, "a"),),
            ("invalid", None),
        ),
        (
            "disabled commands consumed",
            (KeyEvent(A, CTRL, False, False, "a"),),
            ("text", "a"),
        ),
        (
            "enabled single command dispatch",
            (KeyEvent(A, CTRL, True, False, "a"),),
            ("ignore", None),
        ),
        (
            "backwards deletion may auto-repeat",
            (KeyEvent(BACK, N, True, True, ""),),
            ("ignore", None),
        ),
        (
            "other commands never auto-repeat",
            (KeyEvent(A, CTRL, True, True, ""),),
            ("action", "select_all"),
        ),
        (
            "permitted ordinary and extended navigation preserved",
            (KeyEvent(LEFT, SHIFT, True, False, ""),),
            ("ignore", None),
        ),
        (
            (
                "disabled physical arrows consumed "
                "regardless of modifiers or repeat"
            ),
            (KeyEvent(LEFT, SHIFT, False, True, ""),),
            ("native", NAVIGATION[LEFT][True]),
        ),
        (
            "Return and Tab always available",
            (KeyEvent(TAB, N, False, False, "\t"),),
            ("ignore", None),
        ),
        (
            "permitted Unicode input unchanged",
            (KeyEvent(A, N, False, False, "å"),),
            ("text", "a"),
        ),
        (
            "all other events consumed",
            (KeyEvent(A, META, False, False, "a"),),
            ("text", "a"),
        ),
    ],
}


# Use the actual library validation API rather than duplicating predicates in
# tests.
def validate_result(
    contract: _ResultValidator, args: tuple[object, ...], incorrect: object
) -> None:
    """Challenge an individual Deal postcondition with a false result."""
    if contract.exception_type is not deal.PostContractError:
        raise AssertionError("Expected a Deal postcondition contract")
    contract.validate(*args, result=incorrect)


# Expand half-open intervals to independent individual byte positions.
def covered_bytes(ranges: Iterable[Range]) -> set[int]:
    """Compute coverage without depending on the interval merge policy."""
    return {i for a, b in ranges for i in range(a, b)}


class ContractTests(unittest.TestCase):
    """Audit Deal contract coverage and independent policy behavior."""

    # Verify every declared contract and challenge each individual predicate
    # with a witness.
    def test_contract_inventory_and_all_predicate_negative_controls(
        self,
    ) -> None:
        """Verify contract inventory and all predicate negative controls."""
        for function, cases in PRE.items():
            with self.subTest(function=function.__name__):
                post = self._assert_inventory(function, cases)
                self._challenge_predicates(function, cases, post)

    # Check the actual Deal metadata before running independent witnesses.
    def _assert_inventory(
        self, function: Callable[..., object],
        cases: list[tuple[str, tuple[object, ...]]],
    ) -> dict[str | None, Ensure]:
        """Require the full declared pre/post/effect/exception inventory."""
        self.assertIsNot(introspection_api.unwrap(function), function)
        contracts = list(introspection_api.get_contracts(function))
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
        self._assert_effects_and_exceptions(contracts)
        return post

    # Independently inspect effect and exception metadata; do not infer
    # these from the counts or names of the pre- and postconditions.
    def _assert_effects_and_exceptions(
        self, contracts: list[Contract]
    ) -> None:
        """Require exactly one pure effect and one empty exception contract."""
        self.assertEqual(
            [c.markers for c in contracts if isinstance(c, Has)],
            [frozenset()],
        )
        self.assertEqual(
            [c.exceptions for c in contracts if isinstance(c, Raises)],
            [()],
        )

    # Run every original negative witness against its corresponding wrapper.
    def _challenge_predicates(
        self, function: Callable[..., object],
        cases: list[tuple[str, tuple[object, ...]]],
        post: dict[str | None, Ensure],
    ) -> None:
        """Challenge every precondition and hypothetical incorrect result."""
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
                    validate_result(post[name], args, incorrect)

    # Ensure malformed and unhashable route tags fail cleanly before payload
    # use.
    def test_route_shape_rejects_malformed_tags(self) -> None:
        """Non-string and unhashable tags fail the shape contract cleanly."""
        shape = next(
            contract
            for contract in introspection_api.get_contracts(route_key)
            if isinstance(contract, Ensure)
            and contract.message == "one recognized route with payload"
        )
        args = (_VALID_KEY_EVENT,)
        self.assertEqual(route_key(*args), ("text", "a"))
        malformed: tuple[object, ...] = (
            ([1], None),
            ({"invalid": True}, None),
            (1, None),
            ("unknown", None),
        )
        for incorrect in malformed:
            with (
                self.subTest(result=incorrect),
                self.assertRaises(deal.PostContractError),
            ):
                validate_result(shape, args, incorrect)

    # Check native flags and standard Python enum representations at the
    # compatibility boundary.
    def test_enum_value_accepts_only_integer_enum_payloads(self) -> None:
        """Qt6-style standard Enum values and native Qt5 flags both work."""
        enum_type = Enum("Example", {"INTEGER": 7, "TEXT": "7"})
        self.assertEqual(enum_value(enum_type.INTEGER), 7)
        self.assertEqual(enum_value(CTRL), 0x04000000)
        with self.assertRaisesRegex(TypeError, "must be an integer"):
            _ = enum_value(enum_type.TEXT)

    # Exercise deceptive coordinate objects as well as integer subclasses and
    # booleans.
    def test_byte_geometry_requires_exact_builtin_int(self) -> None:
        """Reject subclasses and proxies that pass isinstance checks."""

        class IntegerSubclass(int):
            """An ordinary int subclass is not an exact native byte offset."""

        enum_type = IntEnum("ByteOffset", {"ONE": 1})
        impostors: tuple[object, ...] = (
            IntegerSubclass(1),
            enum_type.ONE,
            Mock(spec=int),
        )
        for impostor in impostors:
            with self.subTest(kind=type(impostor).__name__):
                # Deliberately bypass static typing to challenge the actual
                # Deal boundary. A mock can advertise an unrelated __class__.
                self.assertIsInstance(impostor, int)
                invalid = cast(int, impostor)
                with self.assertRaisesRegex(
                    deal.PreContractError, "integer document byte length"
                ):
                    _ = complement([], invalid)
                with self.assertRaisesRegex(
                    deal.PreContractError, "integer byte coordinates"
                ):
                    _ = union_ranges([(0, invalid)], False)
                with self.assertRaisesRegex(
                    deal.PreContractError, "integer insertion size"
                ):
                    _ = typing_carets([], invalid, 1)
        # Ordinary integer values remain acceptable, including zero.
        self.assertEqual(complement([], 1), [(0, 1)])
        self.assertEqual(union_ranges([(0, 1)], False), [(0, 1)])
        self.assertEqual(typing_carets([], 0, 1), TypingPlan([], 1))

    # Compare every frozen and systematic case against the independent
    # byte coverage and edit-result oracles used by the historic test.
    def _assert_interval_case(self, raw: list[Range]) -> None:
        """Exercise the original union, complement and typing assertions."""
        data = bytes(range(32))
        expected = covered_bytes((min(a, b), max(a, b)) for a, b in raw)
        ranges = union_ranges(raw, False)
        self.assertEqual(
            covered_bytes(ranges), expected
        )
        gaps = complement(ranges, len(data))
        self.assertEqual(
            covered_bytes(gaps),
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
            covered_bytes(with_carets), expected
        )
        replacement = b"XYZ"
        output = data
        for a, b in reversed(with_carets):
            output = output[:a] + replacement + output[b:]
        plan = typing_carets(with_carets, len(replacement), len(data))
        self.assertEqual(plan.final_length, len(output))
        for a, b in plan.carets:
            self.assertEqual(a, b)
            self.assertEqual(output[a - len(replacement):a], replacement)

    # Freeze the exact historic inputs so a future Python version cannot
    # silently change the sampled cases or their order.
    def test_frozen_interval_union_complement_and_extraction(self) -> None:
        """Replay all 300 formerly seeded interval cases."""
        fixture = Path(__file__).with_name("interval_cases.json")
        corpus = cast(
            dict[str, object], json.loads(fixture.read_text(encoding="utf-8"))
        )
        cases = cast(list[list[list[int]]], corpus["cases"])
        self.assertEqual(len(cases), 300)
        self.assertEqual(sum(map(len, cases)), 2177)
        for case in cases:
            self.assertTrue(all(len(pair) == 2 for pair in case))
            self._assert_interval_case([(pair[0], pair[1]) for pair in case])

    # Cover every possible single directed interval in the 32-byte
    # document, including reversed endpoints and every empty caret.
    def test_all_directed_single_intervals(self) -> None:
        """Guarantee coverage of every ordered pair of byte endpoints."""
        for a, b in itertools.product(range(33), repeat=2):
            self._assert_interval_case([(a, b)])

    # Check predicted caret positions and final length for edits at both byte
    # boundaries.
    def test_typing_plan_empty_and_boundary_edits(self) -> None:
        """Predict byte lengths for edits at both document boundaries."""
        self.assertEqual(typing_carets([], 3, 9), TypingPlan([], 9))
        self.assertEqual(
            typing_carets([(0, 0)], 4, 0), TypingPlan([(4, 4)], 4)
        )
        self.assertEqual(
            typing_carets([(0, 2), (4, 5)], 0, 5),
            TypingPlan([(0, 0), (2, 2)], 2),
        )
        self.assertEqual(
            typing_carets([(0, 1), (3, 3)], 2, 3),
            TypingPlan([(2, 2), (6, 6)], 6),
        )

    # Challenge small byte sequences and verify repeating normalization is
    # stable.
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

    # Compare library-based byte splitting with the prior two-replace
    # algorithm in all byte values and sensitive newline contexts.
    def test_library_normalization_preserves_all_byte_values(self) -> None:
        """Check CR/LF, NUL, vertical whitespace and arbitrary bytes."""
        for value in range(256):
            byte = bytes((value,))
            for data in (
                byte,
                b" \r\n" + byte + b"\r",
                b"a\r" + byte + b"\nb",
                b"\t" + byte + b"\r\n\t\n",
            ):
                with self.subTest(value=value, data=data):
                    lines = data.replace(b"\r\n", b"\n").replace(
                        b"\r", b"\n"
                    ).split(b"\n")
                    expected = b"\n".join(
                        line.rstrip(b" \t") for line in lines
                    ).strip(b" \t\n")
                    self.assertEqual(normalize(data), expected)

    # Exercise empty, edge-adjacent, and many disconnected ranges with
    # reusable tuples as well as lists.
    def test_streaming_complement_and_selection_boundaries(self) -> None:
        """Check the library iterator paths against independent byte sets."""
        data = bytes(range(256))
        for ranges in (
            (), ((0, 256),), ((0, 1), (255, 256)),
            tuple((i, i + 1) for i in range(0, 256, 3)),
        ):
            with self.subTest(ranges=ranges):
                selected = covered_bytes(ranges)
                expected = set(range(len(data))) - selected
                self.assertEqual(
                    {i for a, b in complement(ranges, len(data))
                     for i in range(a, b)},
                    expected,
                )
                self.assertEqual(
                    selection_bytes(data, ranges),
                    bytes(data[i] for i in sorted(selected)),
                )

    # Exercise permitted and rejected modifier and Unicode combinations
    # explicitly.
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
                    route, payload = route_key(
                        KeyEvent(A, mods, enabled, repeat, value)
                    )
                    if route == "text":
                        self.assertTrue(decision)
                        self.assertEqual(payload, value)
                    if not enabled:
                        self.assertNotEqual(route, "action")

    # Verify movement routing is conditioned on the shortcut toggle for plain
    # and extended arrows.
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
                    route_key(KeyEvent(int(key), mods, False, repeat, value)),
                    ("ignore", None),
                )
        for key, mods, repeat in itertools.product(
            ARROW_KEYS, (N, SHIFT), (False, True)
        ):
            self.assertEqual(
                route_key(KeyEvent(int(key), mods, True, repeat, "")),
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
                    route_key(KeyEvent(int(key), mods, False, False, "")),
                    ("native", NAVIGATION[key][mods == SHIFT]),
                )

    # Challenge native keysym and scancode evidence, including ambiguous
    # ordinary digits.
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
                        route_key(
                            KeyEvent(key, N, False, repeat, str(digit), True)
                        ),
                        ("ignore", None),
                    )
                    self.assertEqual(
                        route_key(
                            KeyEvent(key, N, True, repeat, str(digit), True)
                        ),
                        ("text", str(digit)),
                    )
            self.assertFalse(
                is_keypad_navigation(key, N, digit + 48, digit + 9, True)
            )
            self.assertFalse(
                is_keypad_navigation(key, N, keysym, scancode, False)
            )
            self.assertEqual(
                route_key(KeyEvent(key, N, False, False, str(digit))),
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
                route_key(KeyEvent(int(key), N, False, False, "", True)),
                ("ignore", None),
            )
            self.assertEqual(
                route_key(KeyEvent(int(key), N, False, False, "")),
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

    # Verify the currently supported KeyEvent construction and default
    # classification behavior.
    def test_route_keyword_binding_and_default_keypad_state(self) -> None:
        """Keyword binding and default keypad state remain explicit."""
        event = KeyEvent(
            key=A, modifiers=N, enabled=False, repeat=False, value="a"
        )
        self.assertFalse(event.keypad_navigation)
        self.assertEqual(route_key(event=event), ("text", "a"))
        alias = replace(event, keypad_navigation=True)
        self.assertEqual(route_key(event=alias), ("ignore", None))
        self.assertFalse(event.keypad_navigation)
        # The frozen record's fields are runtime contract inputs.
        invalid = replace(event, keypad_navigation="invalid")
        with self.assertRaisesRegex(
            deal.PreContractError, "explicit keypad navigation classification"
        ):
            _ = route_key(event=invalid)
