# Shared clipboard verification policy and independent Deal witnesses.
"""Check the exact write decision before any destructive operation."""

import unittest
from typing import cast

import deal
from deal.introspection import Ensure

from scratchpad_clipboard import ClipboardResult, verified_text_write
from tests.test_contracts import introspection_api, validate_result


class VerifiedWriteTests(unittest.TestCase):
    """Exercise actual transfer evidence, including malformed injected data."""

    # Each new precondition rejects an independently invalid input.
    def test_write_acceptance_preconditions(self) -> None:
        """Validate bytes, lossless encoding and the evidence-record type."""
        good = ClipboardResult(True, True, b"a", True, False)
        with self.assertRaisesRegex(
            deal.PreContractError, "expected text is bytes"
        ):
            _ = verified_text_write(cast(bytes, cast(object, "a")), good)
        with self.assertRaisesRegex(deal.PreContractError, "valid UTF-8"):
            _ = verified_text_write(b"\xff", good)
        with self.assertRaisesRegex(deal.PreContractError, "ClipboardResult"):
            _ = verified_text_write(
                b"a", cast(ClipboardResult, cast(object, True))
            )

    # Use separate negative observations for every result predicate.
    def test_write_acceptance_independent_witnesses(self) -> None:
        """Challenge each contract against its real acceptance rule."""
        good = ClipboardResult(True, True, b"a", True, False)
        malformed = cast(bool, cast(object, 1))
        witnesses = (
            ("explicit text write decision", b"a", good, 1),
            (
                "reject unverified write",
                b"a",
                good._replace(verified=False),
                True,
            ),
            (
                "reject nonbyte readback",
                b"a",
                good._replace(payload=None),
                True,
            ),
            (
                "reject malformed format flag",
                b"a",
                good._replace(has_formats=malformed),
                True,
            ),
            (
                "reject malformed text flag",
                b"a",
                good._replace(has_text=malformed),
                True,
            ),
            (
                "reject malformed newline flag",
                b"a",
                good._replace(windows_newlines=malformed),
                True,
            ),
            (
                "reject text without formats",
                b"",
                good._replace(has_formats=False, payload=b""),
                True,
            ),
            (
                "reject nonempty formatless data",
                b"a",
                good._replace(has_formats=False, has_text=False),
                True,
            ),
            (
                "reject binary-only write",
                b"a",
                good._replace(has_text=False),
                True,
            ),
            ("reject ordinary mismatch", b"b", good, True),
            (
                "reject other Windows changes",
                b"b",
                good._replace(windows_newlines=True),
                True,
            ),
            ("allow coherent exact write", b"a", good, False),
            (
                "allow verified Windows newlines",
                b"a\nb",
                good._replace(payload=b"a\r\nb", windows_newlines=True),
                False,
            ),
        )
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(verified_text_write)
            if isinstance(item, Ensure)
        }
        self.assertEqual(set(checks), {row[0] for row in witnesses})
        for message, expected, observation, invalid in witnesses:
            with self.subTest(message=message):
                actual = verified_text_write(expected, observation)
                if message == "explicit text write decision":
                    self.assertIs(type(actual), bool)
                else:
                    self.assertNotEqual(actual, invalid)
                with self.assertRaises(deal.PostContractError):
                    validate_result(
                        checks[message], (expected, observation), invalid
                    )

    # Include both native representations of empty text and Windows CRLF.
    def test_coherent_write_acceptance(self) -> None:
        """Accept empty text and verified exact or newline-only writes."""
        for expected, observation, accepted in (
            (b"", ClipboardResult(False, False, b"", True, False), True),
            (b"", ClipboardResult(True, True, b"", True, False), True),
            (b"", ClipboardResult(True, False, None, True, False), False),
            (b"a", ClipboardResult(True, True, b"a", None, False), False),
            (
                b"a\r\nb",
                ClipboardResult(True, True, b"a\nb", True, True),
                True,
            ),
            (
                b"a\nb",
                ClipboardResult(True, True, b"a\r\nb", True, False),
                False,
            ),
        ):
            with self.subTest(expected=expected, observation=observation):
                self.assertIs(
                    verified_text_write(expected, observation), accepted
                )
