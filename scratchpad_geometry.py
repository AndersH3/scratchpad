# Shared byte offset and edit-plan value types for policies and specifications.
"""Data-only geometric types, with no executable application functions."""

from dataclasses import dataclass

Range = tuple[int, int]
Ranges = list[Range] | tuple[Range, ...]


@dataclass(frozen=True, slots=True)
class TypingPlan:
    """Planned caret positions and expected byte length after all edits.

    The caret list retains the Scintilla adapter's document-order format.
    The independent length prediction is verified against the actual
    document before the editor restores the planned positions.
    """

    carets: list[Range]
    final_length: int
