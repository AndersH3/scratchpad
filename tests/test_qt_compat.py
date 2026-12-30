# Tests of native Qt enum resolution and historical binding exports.

"""Native enum and public-binding re-export regressions."""

import builtins
import runpy
import unittest
from collections.abc import Callable
from dataclasses import FrozenInstanceError, fields
from enum import Enum
from pathlib import Path
from typing import cast
from unittest.mock import patch

import deal
from deal.introspection import Ensure, Reason

import scratchpad
import scratchpad_keys
import scratchpad_qt
from scratchpad_compat import override
from scratchpad_key_helpers import enum_value
from scratchpad_keys import KeyEvent
from scratchpad_qt import (
    NO_FOCUS,
    NO_MODIFIER,
    STRONG_FOCUS,
    Mod,
    ModifierFlags,
    Qt,
    native_enum_member,
)
from tests.test_contracts import introspection_api, validate_result


class QtCompatibilityTests(unittest.TestCase):
    """The adapter preserves actual Qt values and fails for invalid names."""

    # Compare adapter values directly with the selected library's own native
    # enum members.
    def test_native_enum_members_are_not_replacements(self) -> None:
        """Match the exact values and types exported by the selected Qt."""
        for enum_type, name, value in (
            (Mod, "NoModifier", NO_MODIFIER),
            (Qt.FocusPolicy, "NoFocus", NO_FOCUS),
            (Qt.FocusPolicy, "StrongFocus", STRONG_FOCUS),
        ):
            with self.subTest(name=name):
                native = cast(object, getattr(enum_type, name))
                self.assertEqual(value, native)
                self.assertIs(type(value), type(native))
                self.assertIsInstance(value, enum_type)

    # Challenge the real adapter with an absent member and an attribute of the
    # wrong type.
    def test_enum_lookup_rejects_absent_or_nonmember_attributes(self) -> None:
        """Check failures independently of an analyzer's inference."""
        sample = Enum("Sample", {"MEMBER": 1})
        self.assertIs(native_enum_member(sample, "MEMBER"), sample.MEMBER)
        with self.assertRaises(AttributeError):
            _ = native_enum_member(sample, "MISSING")
        with self.assertRaises(TypeError):
            _ = native_enum_member(sample, "__name__")

    # Verify old import paths still refer to the same native Qt objects.
    def test_legacy_binding_exports_are_identical(self) -> None:
        """Historical public modules continue exposing the same Qt objects."""
        for name in scratchpad_qt.__all__:
            with self.subTest(name=name):
                native = cast(object, getattr(scratchpad_qt, name))
                legacy = cast(object, getattr(scratchpad_keys, name))
                self.assertIs(legacy, native)
                self.assertIs(cast(object, getattr(scratchpad, name)), native)

    # Both import failures must remain visible with platform-specific guidance.
    def test_missing_both_bindings_explains_qscintilla(self) -> None:
        """A missing QScintilla module is not reported only as missing Qt5."""
        original = cast(Callable[..., object], builtins.__import__)

        # Intercept only module-level binding imports in an isolated execution.
        def missing(name: str, *args: object, **kwargs: object) -> object:
            """Model Qt6 without Qsci and a missing Qt5 installation."""
            if name == "PyQt6":
                raise ImportError("cannot import Qsci")
            if name == "PyQt5":
                raise ModuleNotFoundError("No module named PyQt5")
            return original(name, *args, **kwargs)

        path = Path(scratchpad_qt.__file__)
        with (
            patch("builtins.__import__", side_effect=missing),
            self.assertRaisesRegex(
                ImportError,
                r"python3-qscintilla-qt6.*Ubuntu.*python3-pyqt5\.qsci"
                + r".*python3-pyqt6\.qsci.*cannot import Qsci"
                + r".*No module named PyQt5",
            ),
        ):
            _ = runpy.run_path(str(path))

    # Exact integer conversion canonicalizes bool payloads and retains flags.
    def test_enum_integer_conversion_and_witnesses(self) -> None:
        """Exercise the integer protocol and both binding representations."""
        sample = Enum("Sample", {"ONE": True})
        converted = enum_value(sample.ONE)
        self.assertIs(type(converted), int)
        self.assertEqual(converted, 1)
        flags = cast(ModifierFlags, Mod.ControlModifier | Mod.ShiftModifier)
        self.assertEqual(enum_value(flags), 0x06000000)
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(enum_value)
            if isinstance(item, Ensure)
        }
        with self.assertRaises(deal.PostContractError):
            validate_result(
                checks["converted key representation is integer-valued"],
                (sample.ONE,), True,
            )
        # Only Qt5 has a separate combined-flags integer wrapper.
        if not isinstance(flags, (Enum, int)):
            with self.assertRaises(deal.PostContractError):
                validate_result(
                    checks[
                        "native combined flags preserve their numeric value"
                    ],
                    (flags,), 0,
                )

    # Python's Enum member table differentiates aliases and later attributes.
    def test_native_enum_declared_member_identity(self) -> None:
        """Accept real aliases, reject unrelated classes and fake members."""
        sample = Enum("Sample", {"ONE": 1, "ALIAS": 1, "OTHER": 2})
        self.assertIs(native_enum_member(sample, "ALIAS"), sample.ONE)
        with (
            patch.object(sample, "IMPOSTOR", sample.ONE, create=True),
            self.assertRaisesRegex(TypeError, "not a declared member"),
        ):
            _ = native_enum_member(sample, "IMPOSTOR")
        with self.assertRaisesRegex(deal.PreContractError, "lookup type"):
            _ = native_enum_member(str, "upper")
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(native_enum_member)
            if isinstance(item, Ensure)
        }
        with self.assertRaises(deal.PostContractError):
            validate_result(
                checks["Python enum value matches declared member"],
                (sample, "ALIAS"), sample.OTHER,
            )
        if not issubclass(Qt.FocusPolicy, Enum):
            with self.assertRaises(deal.PostContractError):
                validate_result(
                    checks["legacy native enum value matches requested name"],
                    (Qt.FocusPolicy, "NoFocus"), STRONG_FOCUS,
                )

    # Exercise the frozen, slotted event with a real combined Qt modifier.
    def test_builtin_modifier_descriptor_preserves_event_field(self) -> None:
        """A slotted event exposes the original flags as a read-only view."""
        flags = cast(ModifierFlags, Mod.ControlModifier | Mod.ShiftModifier)
        event = KeyEvent(65, flags, True, False, "a")
        self.assertFalse(hasattr(event, "__dict__"))
        self.assertRaises(
            FrozenInstanceError, setattr, event, "modifiers", NO_MODIFIER
        )
        self.assertIs(event.modifier_flags, flags)
        descriptor = KeyEvent.modifier_flags
        self.assertIsInstance(descriptor, property)
        self.assertIsNone(descriptor.fset)
        self.assertNotIn(
            "modifier_flags", [field.name for field in fields(event)]
        )
        self.assertEqual(enum_value(event.modifier_flags), 0x06000000)

    # Challenge both native lookup exception specifications independently.
    def test_enum_member_exception_reasons(self) -> None:
        """Separate missing names, non-member attributes and aliases."""
        sample = Enum("Sample", {"ONE": 1, "ALIAS": 1})
        reasons = {
            item.event: cast(Callable[..., None], item.validate)
            for item in introspection_api.get_contracts(native_enum_member)
            if isinstance(item, Reason)
        }
        reasons[AttributeError](sample, "MISSING")
        reasons[TypeError](sample, "__name__")
        for event in (AttributeError, TypeError):
            with self.subTest(event=event), self.assertRaises(
                deal.ReasonContractError
            ):
                reasons[event](sample, "ALIAS")
        self.assertIs(native_enum_member(sample, "ALIAS"), sample.ONE)

    # Numeric conversion cannot use overridden int conversion.
    def test_enum_integer_protocol_and_exception_reason(self) -> None:
        """Check integer conversion and reject an unwarranted type error."""
        class MisleadingInt(int):
            """An integer whose ordinary int() conversion is misleading."""

            @override
            # The exact index protocol ignores the overridden coercion.
            def __int__(self) -> int:
                """Return an unrelated number to challenge int() coercion."""
                return 99

        number = MisleadingInt(7)
        self.assertEqual(int(number), 99)
        self.assertEqual(enum_value(number), 7)
        sample = Enum("Sample", {"NUMBER": number, "TEXT": "7"})
        self.assertEqual(enum_value(sample.NUMBER), 7)
        reason = next(
            cast(Callable[..., None], item.validate)
            for item in introspection_api.get_contracts(enum_value)
            if isinstance(item, Reason) and item.event is TypeError
        )
        reason(sample.TEXT)
        with self.assertRaises(deal.ReasonContractError):
            reason(sample.NUMBER)
        with self.assertRaisesRegex(TypeError, "must be an integer"):
            _ = enum_value(sample.TEXT)

    # The new optional invariant checks actual native zero values at startup.
    def test_native_enum_numeric_invariant(self) -> None:
        """Preserve aliases and enforce a supplied native integer invariant."""
        sample = Enum("Sample", {"ZERO": 0, "ALIAS": 0, "TEXT": "zero"})
        self.assertIs(native_enum_member(sample, "ALIAS", 0), sample.ZERO)
        self.assertIs(native_enum_member(sample, "TEXT"), sample.TEXT)
        self.assertEqual(native_enum_member(Mod, "NoModifier", 0), NO_MODIFIER)
        self.assertEqual(
            native_enum_member(Qt.FocusPolicy, "NoFocus", 0), NO_FOCUS
        )
        with self.assertRaisesRegex(deal.PreContractError, "exact int"):
            _ = native_enum_member(
                sample, "ZERO", cast(int, cast(object, False))
            )
        for name, expected in (("ZERO", 1), ("TEXT", 0)):
            with self.subTest(name=name), self.assertRaisesRegex(
                ValueError, "expected integer"
            ):
                _ = native_enum_member(sample, name, expected)

        checks = {
            item.message: item
            for item in introspection_api.get_contracts(native_enum_member)
            if isinstance(item, Ensure)
        }
        with self.assertRaises(deal.PostContractError):
            validate_result(
                checks["native member matches expected int"],
                (sample, "ZERO", 0), sample.TEXT,
            )
        reason = next(
            cast(Callable[..., None], item.validate)
            for item in introspection_api.get_contracts(native_enum_member)
            if isinstance(item, Reason) and item.event is ValueError
        )
        reason(sample, "ZERO", 1)
        reason(sample, "TEXT", 0)
        for name, expected in (("ZERO", 0), ("MISSING", 0), ("TEXT", None)):
            with self.subTest(name=name), self.assertRaises(
                deal.ReasonContractError
            ):
                reason(sample, name, expected)

    # An equal integer from a different subclass is not the named SIP type.
    def test_legacy_member_exact_type_witness(self) -> None:
        """Distinguish a named legacy integer from an equal subclass value."""
        class Legacy(int):
            """A legacy-style integer enum class."""

        class Other(Legacy):
            """A different integer-derived type with the same numeric value."""

        member = Legacy(7)
        with patch.object(Legacy, "ITEM", member, create=True):
            self.assertIs(native_enum_member(Legacy, "ITEM", 7), member)
            check = next(
                item for item in introspection_api.get_contracts(
                    native_enum_member
                )
                if isinstance(item, Ensure)
                and item.message == "legacy native member exact type"
            )
            with self.assertRaises(deal.PostContractError):
                validate_result(check, (Legacy, "ITEM"), Other(7))
