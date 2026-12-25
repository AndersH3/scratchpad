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

Delete Selected deletes the union of the selected ranges without copying.
Delete Backwards and Delete Forward are deliberately different from Delete Selected: the native
SCI_POSITIONBEFORE and SCI_POSITIONAFTER operations identify the neighboring
UTF-8 character at the main caret, and SCI_DELETERANGE deletes only that character. Scintilla adjusts the original selection anchors
and carets after deletion. This avoids the ordinary SCI_DELETEBACK behavior
of deleting the selected text or editing every caret. Direction, main
selection and surviving highlighted text remain intact. Both toolbar buttons
use the shared deletion operation even when keyboard shortcuts are disabled
and support auto-repeat when held down. Delete Forward is mouse-only;
the physical Delete key still invokes Delete Selected, and Backspace invokes Delete Backwards.

## Keyboard policy

Do not rely on filtering a handful of default keys. Clear the complete native
Scintilla command-key map and dispatch only basic navigation/editing and the
nine declared keyboard-bound editing commands. The separate mouse-only shortcut toggle
gates all nine command keys (including Backspace) at the keyboard-event boundary. Disabled
keys are consumed, not forwarded, and button dispatch is unaffected. Typing,
cursor movement and mouse selection remain available. Direct UTF-8 typing handles composed
text from Qt key events, including supplementary-plane characters. The
normal Qt input method continues to handle composition and committed text.

## Verification

The GUI integration tests use actual QScintilla, with an injectable
clipboard for deterministic cases and real Qt clipboard operations for
round-trip tests. The eight-byte document test exhausts all 256 selection
masks and checks both complement and double inversion. Desktop compositor
and input-method integration need further testing on the target machine.
