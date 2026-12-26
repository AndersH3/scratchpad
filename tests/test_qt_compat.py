# Tests of native Qt enum resolution and historical binding exports.

"""Native enum and public-binding re-export regressions."""

import unittest
from enum import Enum
from typing import cast

import scratchpad
import scratchpad_keys
import scratchpad_qt
from scratchpad_qt import (
    NO_FOCUS,
    NO_MODIFIER,
    STRONG_FOCUS,
    Mod,
    Qt,
    native_enum_member,
)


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
