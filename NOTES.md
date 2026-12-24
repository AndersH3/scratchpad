# Design notes

## Why a direct Scintilla widget?

The scratchpad requires multiple disconnected selections and a minimal,
single-document, clipboard-only interface. Starting from a full editor such
as SciTE or Textadept adds file, session, scripting, configuration and other
application code that must then be removed or disabled.

QScintilla exposes the native Scintilla editing control on Qt. The standalone
application uses the low-level widget directly, avoiding the full editor
shell and high-level editor API. There are no native patches, loaders, or
legacy prototypes in the active implementation.

The upstream Scintilla/QScintilla library is not itself stripped: its shared
library still has functionality beyond the subset we call. Removing internal
code would require maintaining a new library fork, verifying its license
notices and demonstrating that deleted code is unreachable even through text
layout, Unicode, accessibility and platform input. That is deliberately not
part of this first implementation.

## Selection model

Positions are zero-based UTF-8 byte offsets, with half-open intervals.
Selections are sorted, normalized and merged before computing their union or
complement. Adjacent ranges merge, empty carets are excluded from clipboard
selection ranges, and disjoint edits delete from right to left to preserve
offsets. The complement is computed over the whole document, including its
last byte, with no sentinel byte included.

Invert Selection preserves the selected *set*: two inversions restore the
same text selection, not necessarily caret orientation or the main selection.
Typing at multiple separate carets is supported. Clipboard paste and swap
insert once at the first selected range, not once per selection.

## Keyboard policy

Do not rely on filtering a handful of default keys. Clear the complete native
Scintilla command-key map and dispatch only basic navigation/editing and the
seven declared application commands. Direct UTF-8 typing handles composed
text from Qt key events, including supplementary-plane characters. The
normal Qt input method continues to handle composition and committed text.

## Verification

The GUI integration tests use actual QScintilla, with an injectable
clipboard for deterministic cases and real Qt clipboard operations for
round-trip tests. The eight-byte document test exhausts all 256 selection
masks and checks both complement and double inversion. Desktop compositor
and input-method integration need further testing on the target machine.
