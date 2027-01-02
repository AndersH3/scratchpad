<!-- Design rationale, platform behavior and historical refactoring decisions. -->

# Design notes

## Why a direct Scintilla widget?

The scratchpad requires multiple disconnected selections and a minimal,
clipboard-only interface with independent memory-only documents. Starting from a full editor such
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
gates all nine command keys (including Backspace) and the four physical arrow
keys at the keyboard-event boundary. Disabled keys are consumed, not forwarded,
regardless of arrow modifiers, text payload or auto-repeat. Button dispatch
is unaffected. Typing, dedicated Home/End/Page Up/Page Down and mouse selection
remain available. Keypad 2/4/6/8 are blocked with either Num Lock state; keypad
Home/End/Page navigation is also blocked. Qt's keypad modifier is examined
before stripping it. Linux XCB/Wayland native XKB symbols and standard evdev
XKB scancodes provide fallback identification when the modifier is absent.
The fallback is limited to XKB backends and compatible logical keycodes. Direct UTF-8 typing handles composed
text from Qt key events, including supplementary-plane characters. The
normal Qt input method continues to handle composition and committed text.

## Verification

The GUI integration tests use actual QScintilla, with an injectable
clipboard for deterministic cases and real Qt clipboard operations for
round-trip tests. The eight-byte document test exhausts all 256 selection
masks and checks both complement and double inversion. Desktop compositor
and input-method integration need further testing on the target machine.

## Refactoring and contracts

The Qt binding selection and keyboard policy are now in
`scratchpad_keys.py`. The editing widget only executes the chosen route.
`scratchpad_core.py` contains the byte-oriented operations independent of
Qt. Ordinary typing and selection union share the same coalescing algorithm,
with an explicit policy for retaining isolated carets. Python's built-in byte
methods, sorting, `zip`, and `itertools` supply most of the remaining logic.

The two-row toolbar includes four independently clickable auto-repeat arrow
buttons. They invoke the same Scintilla messages as ordinary arrows.
Vertical motion follows Scintilla's wrapped visual lines and desired column;
the application does not implement its own Unicode cursor or layout engine.
They operate with shortcuts enabled or disabled; physical arrow keys do not
operate when shortcuts are off.

Deal checks the eight substantive policy functions at runtime. Contract
predicates use independent properties or case-specific expectations rather
than re-running the production function and comparing it to itself. The
negative-control test invokes each input/output predicate with a violating
case. Native adapters and specification helpers have documented exclusions
in [CONTRACTS.md](CONTRACTS.md). No new file operations or session state were
added.


## Cycle 2 event and contract adapters

The editor installs Qt's event filter on itself and its Scintilla viewport.
Keyboard shortcuts and native keypad metadata are handled before the
standard QWidget focus/command processing; restricted mouse/context/drop
events are consumed or ignored as appropriate. Ordinary mouse selection,
input-method events and other unhandled events remain native. The
dispatcher separates whole-document actions from selection operations.

The typed Deal facade delegates to the installed library; it does not
reimplement validation. Deal's supported short-form mapping preserves the
original route_key argument signature, default flag, and individual
predicate logic. See [STATIC_ANALYSIS.md](STATIC_ANALYSIS.md) for the
before/after checks, including the static extractor and runtime audit.

## Cycle 3 shared Qt interface

All runtime Qt/QScintilla imports and alias definitions originate in
scratchpad_qt.py, rather than repeating the binding selection or common
export names. Python's standard override decorator (or its supported
backport) identifies Qt overrides without changing the callback names.
The exact integer and route signature requirements are intentionally
preserved. See STATIC_ANALYSIS.md for raw counts and limitations.

## Cycle 4 structured route and typing plan

KeyEvent is an immutable dataclass snapshot of the logical key, native
modifier representation, shortcut state, repeat state, text and physical
keypad classification. The Qt adapter constructs it with named fields;
the pure router consumes one record. The SIP modifier property narrows
only the known third-party typing boundary; it does not convert flags.
Deal validates the event record before evaluating the original field
predicates.

The typing planner computes caret positions and total byte-length shift
in one pass. Its original caret predicates now inspect TypingPlan.carets;
the independent predicted-length check inspects TypingPlan.final_length.
The Qt adapter verifies each native replacement's reported inserted byte
count, and checks the resulting document length before installing carets.
A mismatch stops further planned activity and logs only counts. Already
completed native edits cannot be rolled back automatically because undo
is disabled. Length agreement alone does not prove byte-for-byte equality.

## Native tabs

The window owns a QTabWidget, each page an independent, fully configured
QScintilla Editor. Qt owns membership, current selection, focus and
neighbor selection on removal. There is no parallel document registry or
manual text/selection serialization. The historical window.editor accessor
now resolves to the current page. The Create Tab and Delete Tab buttons
precede the existing editing buttons; deleting the last remaining page is
disabled, and removing any other page schedules its native editor for
deletion. The monotonically assigned labels are stable for surviving tabs.
No close button, context menu, tab reorder or keyboard shortcut is added.

One shortcut toggle controls every page and new pages inherit it. Each
editor's keyboard delivery predicate queries the actual current Qt page,
so even a stale key event aimed at an inactive page cannot call a command
on the new page. Clipboard commands carry an explicit originating editor;
a tab change during a clipboard call aborts any subsequent destructive
document edit. A completed clipboard write cannot in general be rolled
back. This protects page isolation, not atomicity or secure erasure.

## Cycle 5 exact-type and audit interfaces

Exact byte geometry is a deliberate built-in int identity requirement,
not ordinary Python isinstance membership: bool, integer subclasses
and objects advertising a different class must not pass. The shared
predicate uses operator.is_ and the range check streams positions through
itertools.chain.from_iterable, map and all without allocating a flattened
list. The original semantics and short-circuit behavior are preserved.

The test-only structural interfaces describe Deal's actual public
introspection and postcondition-validation methods. The audit exercises
the original library objects and now also verifies their unwrap and
exception-type metadata. No production contract wrapper or native editor
method was changed. The remaining Qt callback name and pre-3.12 fallback
diagnostics are recorded rather than suppressed.

## Cycle 6 compatibility and static quality gate

The override import detects API availability instead of branching on the
interpreter version. Only an ImportError selects the established backport.
The development environment pins typing-extensions so BasedPyright can
inspect both paths; runtime dependencies remain unchanged. No required Qt
method has been renamed.

The developer-only scratchpad_quality module runs the five pinned
analyzers using unchanged raw settings, then recognizes only each tool's
exact approved Editor.eventFilter naming diagnostic. The source AST
supplies the current definition line. The owner's exception does not
change other naming rules or allow findings in unrelated methods, and
duplicate matches are not silently accepted. It is a quality gate,
not a replacement for raw analyzer outputs or a component of the GUI.

## Cycle 7 native enum compatibility

Some static analyzers cannot infer the SIP-generated enum attributes in
a dual-binding environment. The selected Qt binding now resolves and
type-checks three native enum members at the compatibility boundary.
Neither the editor nor the tests have to synthesize an enum value.
Direct public imports replace redundant module alias assignments; the
original public Qt objects remain available.

The quality gate permits inspection of the exact installed Qt modules
in Pylint and in a new Prospector profile that inherits the original
profile. The original raw reproduction commands remain available.
No-member diagnostics remain enabled; a temporary negative probe
confirmed genuinely missing members are still reported. The only
approved findings are the existing mandatory Qt callback naming
exceptions. The computer10 follow-up is still required to confirm
dual-binding behavior.

## Cycle 8: validate analyzer reports before accepting them

The quality gate now checks the pinned JSON summaries as well as raw
lists. It checks reported file/module-count lower bounds where present,
verifies the expected Prospector tool roster and effective Qt allow-list,
and rejects invalid counts and diagnostic record shapes. The required
Pylint naming exception matches the actual message, category and symbol
as well as its prior source location. This is fail-closed report
validation, not a new suppression or a change to the analyzer rules.

Per-tool execution is separate from the overall gate and launch or
decoding failures do not skip later analyzers. All normal raw reports
remain visible. These checks cannot prove source coverage or detect
every possible analyzer defect, but incomplete reports cannot pass
solely because their diagnostic list is empty.

## Source comment coverage

All named functions now have explicit preceding source-level purpose
comments; original docstrings and inline notes are still present.
Every Deal attachment has an individual rationale and every dictionary
lambda validator describes its condition. These two layers distinguish
the API guarantee from the predicate implementation. The inventory in
CONTRACTS.md records coverage across source and test modules. The audit
verified identical Python syntax trees and non-comment token streams
relative to the verified previous Git revision; the standard external
license text is unchanged.

## Cycle 9: library-based byte and range policies

Native bytes.splitlines recognizes CR, LF and CRLF without making
two full replacement copies; the normalization policy still trims
horizontal whitespace and removes only outer empty lines. The separate
regex-based contract oracle remains independent. Its first/last
nonblank positions come from lazy forward/reverse enumeration.

The complement operation consumes the canonical range endpoints through
itertools.chain and pairwise, using islice to select alternating gaps.
Intermediate selection validation likewise streams range/offset pairs
rather than allocating redundant lists. These are implementation
refactors, not new editor or clipboard policies.

The scope test prevents a new named source function from being silently
omitted from contract review. It requires either membership in the
runtime Deal audit with 15 or more decorators, or an explicit exemption
under the documented policy. The prior source comment requirements and
all original contract predicates remain intact. The analyzer gate also
scans every root-level Python filename, not only scratchpad-prefixed
files. New subdirectories would require an explicit scope extension.

## Cycle 10: two contract tiers for all concrete application functions

The 15+ pure-policy tier retains its eight original functions and 134
checks. Concrete native operations and smaller shared helpers now use a
5+ tier. The 280 new runtime attachments cover lifecycle, input domain,
byte geometry, represented native values and observable output state.
Clipboard predicates never perform clipboard reads/writes or claim
external I/O to be pure. The native event filter avoids liveness checks
that might access a partially destroyed Qt object; it checks event
shape and relevant routing results instead.

We use the existing Deal chain decorator, and fresh lifecycle forwarding
functions build a new validator for every target. Reusing an already-bound
validator object across different signatures would be incorrect. The
chain definitions live in native, editor and window contract modules
to keep the GUI code focused on native library operations. Shared
keyboard helper code and tables moved out of the larger routing module
while retaining historical import paths. The palette conversion is a
named, directly auditable helper instead of a local function.

All 414 runtime attachments are counted through Deal itself. The scope
regression includes every named source function and explicitly identifies
contract-only validators, protocol declarations, Deal machinery and
development tooling. New contracts may reject malformed direct calls
earlier; valid GUI interactions are unchanged in the offscreen tests.
Runtime validation can add overhead, especially for many selections.

## Windows port (2026-12-27)

The same application is used without a separate source fork or native
Windows API dependency. Qt chooses the Windows platform plugin at runtime.
The Windows launcher uses an isolated wheel-installed PyQt6 environment;
the Debian environment remains unchanged. The Windows clipboard protocol
may represent line endings with CRLF, so write verification accepts only
LF/CRLF equivalence on that platform. Other changes to outgoing bytes fail
verification. The existing Qt portable keypad modifier is supplemented by
four Win32 keypad-digit virtual keys (VK_NUMPAD2/4/6/8), interpreted only
when Qt reports the Windows backend; XKB codes remain isolated to XCB and
Wayland. Logical arrows are still blocked when shortcuts are disabled.

The optional PyInstaller one-folder build is a local deployment option,
not a new editing engine. The workflow checks Windows runtime and build
behavior without publishing an executable. The Qt6 wheels were tested
offscreen on Linux, then verified on Windows Server 2025 in
[run 52060019191](https://github.com/AndersH3/scratchpad/actions/runs/52060019191):
104 offscreen tests, 15 native clipboard tests, portable EXE build and
native startup smoke test passed. A physical Windows 11 desktop still
needs manual keyboard, input-method, clipboard and high-DPI checks.

## Explicit Deal decorator visibility (2026-12-28)

Cycle 11 implements the owner's request to make the five-contract minimum
inspectable at each concrete function. Cycle 10's named Deal chains
already attached real validators, but the protected methods displayed
only one group decorator. Every applicable callable now shows each
actual Deal declaration, including its purpose comment. Shared typed
predicate tables remain reusable. Each decorator creates a fresh
validator and the previous order is preserved (Deal's chain applies
left-to-right; Python applies decorators bottom-up). Four unnecessary
lifecycle forwarding factories and the unused chain alias were removed.

The native clipboard adapter, palette conversion and Scintilla editor
now live in `scratchpad_editor.py`; the tabbed window and toolbar
remain in `scratchpad.py`. Existing editor/clipboard import paths are
re-exported by the entry point. The stable logging namespace remains
`scratchpad`. The developer gate relocates only the exact already-approved
Qt callback name exception; no new exception is allowed. The AST gate
counts direct annotations and compares them against Deal introspection,
including the captured page callback on real tabs. Counts: 98 named
production functions, 54 covered, 44 explicitly exempt special
functions, and 414 direct contracts. No contracts were added solely to
inflate counts.

## Cycle 12: zero executable exemptions (2026-12-28)

The owner revoked the earlier exemption categories. There are now 84
executable named functions: 14 in the 15+ tier and 70 in the 5+ tier.
All 685 Deal attachments are individual commented declarations, verified
at runtime. The 44 former exemptions resolve to 30 newly contracted
functions, five eliminated executable helpers, and nine actual type-only
declarations. Test functions and anonymous predicate expressions are
outside the owner-defined executable scope, not exemptions for
application/development functions.

The original eight policies and their 118 negative controls are
retained. Type-only interface stubs and direct aliases replace runtime
protocol methods and Deal forwarding. Shared range/plan types and the
byte/geometry specifications now sit in independent modules to avoid
imports cycling through the core. Analyzer schema parsing is separated
from subprocess orchestration without changing the gate's public
entry points. No file or keyboard command, tab behavior or clipboard
protocol is introduced. The owner should note that direct invalid calls
can now fail at a contract; validation is not a proof, and nested
Deal checks are suspended as documented in CONTRACTS.md.

## Cycle 13: fifteen-contract migration (2026-12-28)

The owner requested a minimum of fifteen meaningful, non-tautological,
non-duplicate contracts on every executable named function. On being
asked about very small helpers, the owner specifically approved replacing
redundant helpers with library operations, applying 15+ wherever
meaningful, and recording the remaining blockers without artificial
contracts. The target is not universally attained.

There are 79 executable named functions (previously 84); 42 meet 15+
(previously 14), 37 fall short, and 945 individually commented direct
Deal attachments (previously 685). The audit now rejects unclassified
functions, losses below recorded floors, exact duplicate decorator
expressions and duplicate messages. It checks runtime attachment counts
and the separately instantiated native closure. The full shortfall
inventory and per-function rationales are in CONTRACTS.md.

Changes include independently checked editor UTF-8 byte and selection
geometry, native configuration, tabs and toolbar state, tab-local
clipboard transaction postconditions, reusable range-source coverage,
line-envelope and report verification. Clipboard transactions are moved
to scratchpad_transactions.py without wrappers; checks read no extra
clipboard payload. Standard-library identity comparison and Qt's
application/thread queries replace three tiny helpers. One native
navigation/edit lookup table replaces two keyboard helpers while the
original independent policy checks remain. The quality file inventory
ignores non-file .py paths; the narrowly approved Pylint diagnostic
requires an exact integer line, not a JSON Boolean. Type-only
TransactionWindow describes the two native window capabilities without
an executable protocol body. Qt clicked(bool) requires the retained
signal adapter; replacing it with an unadapted partial was tested and
failed because of Qt's extra clicked argument.

117 unittest methods pass with real native QScintilla under Qt5 and
Qt6 on Linux offscreen. Compilation passes. The original 118 predicate
witnesses remain, and new regressions check actual Deal union coverage,
duplicate declarations and a Boolean diagnostic line. Native Windows,
physical desktop clipboard/IME behavior and large-document performance
were not independently retested. Extra checks can increase runtime cost.
The numerical inventory and exact-duplicate check do not establish
mathematical independence of all predicates or formal correctness;
not every new predicate has its own negative witness.

## Cycle 14: contract consolidation and native invariants (2026-12-28)

Parent: `b74cd1678d31cda458b9598552b659dcbf379d5ea7b912a499c4778b6883b886`.

The owner asked to continue toward 15 meaningful Deal contracts per
executable production/development function, without invented restrictions
or artificial padding. All functions remain audited. The number of
functions below 15 fell from 37 to 21 (43.2%); 51 of 72 now meet the
target (70.8%, previously 42 of 79 or 53.2%). There are 968 direct
attachments, up from 945. The remaining 21 specific blockers and counts
are listed in CONTRACTS.md.

- One role-aware line-body comparison replaces three nearly identical
  specification functions. Each original normalization predicate retains
  its independent first/middle/last role.
- Validate each keyboard route's actual payload, not merely its tag and
  length: declared command names, permitted native messages as exact
  integers, insertable Unicode or the exact ignore sentinel.
- Eliminate the two Qt clicked(bool) adapters by accepting the native
  check-state parameter directly in the contracted dispatcher; Qt ignores
  its return value. Arrow button commands share the native movement table.
- Instead of constructing an active-page closure per tab, use the native
  QTabWidget.currentWidget identity. Internal Editor constructor callers
  now pass the container (or None) rather than a callable. This is an
  intentional internal API change; documented GUI controls are unchanged.
- Native checks verify the four selection-dependent buttons independently,
  native EOF and final-line geometry, merged range source endpoints and
  the actual style-zero foreground, background, size and font.
- Reject duplicate, nested or asynchronous callback candidates and
  malformed Flake8 locations before approving the one permitted N802
  naming exception. Move diagnostic parsing and clipboard boundaries to
  cohesive modules while retaining historical import aliases.
- The typed KeyEvent flag accessor remains necessary: removing it produced
  unknown-type diagnostics because Qt5's SIP flag stubs are incomplete.
  It preserves the native object without copying or conversion.

The owner previously reported all 117 cycle-13 tests passing on computer10
in 5.576 seconds, with the same raw 1/0/0/0/1 analyzer counts. Cycle 14
locally passes 120 tests under Python 3.13.5 with PyQt 5.15.11 / Qt
5.15.15 / QScintilla 2.14.1 (10.641 s), and PyQt 6.12.2 / Qt 6.12.0 /
QScintilla 2.14.1 (16.169 s), both using real native offscreen widgets.
Compilation and the inventory, explanatory-comment and exact-duplicate
checks pass. The original 118 predicate witnesses remain; additional
cases exercise wrong payloads, ambiguous diagnostic identities, endpoint
provenance, native button states and palette failures. Not every predicate
has an individual negative witness; the inventory is not a proof of
logical independence or correctness. Native Windows, actual physical
Wayland/X11 input and clipboard ownership, and large-document performance
are not independently revalidated in this cycle. New native and AST
checks increase runtime cost.

### Combined analyzer comparison

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

The five-analyzer gate exits 0; raw Pylint score is 9.996809189534142/10.
The raw findings remain the two owner-approved mandatory Qt callback
names. No new suppression, dependency or license change was introduced.
A further 50% raw reduction is not meaningful while only these fixed
callback naming findings remain. The actionable count stays zero.

## Cycle 15: library reuse and contract consolidation (2026-12-28)

Parent: `1a43402a5682a7f595245b39d16b7c2490af0e07b3e5fda9550872d357e36152`.

The owner asked to continue the migration toward 15 meaningful Deal
contracts per executable named production/development function, eliminating
redundant helpers rather than padding predicates. The inventory now covers
65 functions: 55 meet 15+ (84.6%, previously 51 of 72 or 70.8%), and ten
remain below target (down from 21, a 52.4% reduction). All functions have
at least five direct contracts. Seven net functions were removed, leaving
954 direct attachments compared with 968 previously. The original 51
qualifying functions all remain qualified, and surviving functions retain
their previous counts and contract diagnostic labels or gain checks.

- Use the native QScintilla QColor overload rather than a separate RGB
  packing helper; test asymmetric RGB channels on both Qt bindings.
  The historical palette_color utility import is intentionally retired.
- Use the standard regular-expression engine and ASCII case-fold table
  instead of two redundant helpers; compare every Unicode code point
  with the independent Unicode category oracle. Add nine exact shortcut
  binding contracts and negative witnesses.
- Consolidate three interval predicates into range_check with explicit
  shape, exact-integer and separation modes. Preserve the separate
  application-level caller predicates; malformed numeric pairs return
  False instead of failing a nested precondition.
- Replace a UTF-8 helper with the standard library codec's exact byte
  round trip; invalid bytes are rejected before clipboard write, and
  valid U+FFFD remains valid. No additional clipboard read is required.
- Consolidate report_object and report_count into typed report_value
  validation, including exact counts, object keys, diagnostic arrays and
  nonblank text; reject malformed analyzer values without fabricating data.
- Enforce canonical, unambiguous source names, path containment and
  distinct resolved targets in analysis_files. Known outside symlinks
  and duplicate aliases are rejected; concurrent path mutation is not
  solved. No source-analysis rules or tool scopes are suppressed.

The owner's computer10 logs confirmed the cycle-14 120-test suite twice
(6.221 and 6.294 s) with the same raw 1/0/0/0/1 findings and zero actionable.
Cycle 15 locally passes 126 tests, under Python 3.13.5 with PyQt 5.15.11 /
Qt 5.15.15 / QScintilla 2.14.1 (12.013 s) and PyQt 6.12.2 / Qt 6.12.0 /
QScintilla 2.14.1 (9.886 s), using real offscreen widgets. Compilation,
source-comment coverage, direct contract counts and duplicate-expression
and label checks pass. The original 118 witnesses are byte-identical.
Not all added predicates have separate falsifying witnesses, and exact
syntactic distinctness is not a proof of semantic independence. Qt GUI
behavior is intended to be unchanged; the listed helper migrations change
Python utility interfaces. No new dependency or analyzer suppression
was added. Native Windows, real desktop input/clipboard ownership and
large-document performance were not independently revalidated.

### Combined analyzer comparison

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

The combined gate exits 0. Pylint's raw score is 9.99687792694349/10.
Only the two expected, owner-approved Qt eventFilter naming diagnostics
remain; no additional exceptions or filtering were introduced.

## Cycle 16: observable clipboard and analyzer outcomes (2026-12-29)

Parent: `385d145a7dc38289173f9ab6f532c79a9814f2a8f33c0a0ca348b9071c5094ea`.

The owner's computer10 log confirms cycle 15: all 126 tests passed in
6.921 seconds, raw analyzer counts 1/0/0/0/1, Pylint score
9.99687792694349 and zero actionable findings. The continuation reduces
remaining 15-contract shortfalls from ten to five (50.0%). The source
inventory now records 63 executable named functions, of which 58
(92.1%) meet 15+; all have at least five direct contracts. Total direct
attachments rise from 954 to 976. All 55 previously qualifying functions
still qualify. The unified clipboard interface removes duplicate
capability checks in calling contracts; distinct read/write predicates
are replaced by actual observation-based checks.

- Replace the cached native clipboard constructor, read and write
  implementations with a stateless clipboard_transfer function. It acquires Qt's
  clipboard on the application thread, optionally writes text, observes
  MIME once and retains format/text flags, byte payload, verification
  and Windows newline fallback in a standard-library NamedTuple.
  Contracts do not reread external clipboard contents. Valid empty
  text, nontext-only data, UTF-8 and Windows CRLF/LF handling remain
  distinct. This is not an atomic system clipboard transaction.
- Migrate the injected test backend, callable capability checks and all
  transaction callers. Preserve the test hooks for reentrant tab
  changes and check that native verification inspects MIME exactly once.
  The Clipboard class and its read/write/qt interface are retired in
  favor of clipboard_transfer(data=None) and ClipboardResult. The
  direct callable avoids an unnecessary one-method stateless class.
- Strengthen the active-page boundary with native tab ownership,
  thread, membership, writable/UTF-8/undo/drop checks. Add a direct
  declared-command guard on the inner dispatcher and verify injected
  clipboard identity at construction.
- Return an immutable GateResult from developer main, including the
  actual file inventory, callback line, ordered per-analyzer outcomes
  and aggregate exit_code. Reject missing tools, false pass statuses
  and invalid callback location in direct result checks. CLI exit
  status and raw diagnostics remain unchanged.

Cycle 16 locally passes 130 tests under Python 3.13.5 with PyQt 5.15.11 /
Qt 5.15.15 / QScintilla 2.14.1 (9.755 s) and PyQt 6.12.2 / Qt 6.12.0 /
QScintilla 2.14.1 (12.266 s), using real offscreen native widgets.
The original 118 pure-policy negative witnesses remain byte-identical.
New tests falsify selected transfer, native active-page and aggregate
gate contracts; not all new predicates have distinct negative witnesses.
Source comments, duplicate expressions/labels and runtime contract
inventory are tested. A finite suite does not prove correctness or
logical independence, or establish real-desktop and Windows behavior
or large-document performance. No new dependency, license change or
analyzer suppression is introduced.

### Combined analyzer comparison

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

The combined gate exits 0. Pylint's raw score is 9.99692023406221/10.
Only the two owner-approved Qt eventFilter naming diagnostics remain.

## Cycle 17: Clear Clipboard, Clear Tab and Rename Tab (2026-12-29)

Parent: `6bdfade3f920f2cc7dbe8ba78376b2fe282e1d5885266de7ea780fd87a3271b0`.

The owner requested three new buttons. The toolbar now contains twenty
buttons, with Create Tab and Delete Tab still first. Clear Tab,
Rename Tab and Clear Clipboard follow; the existing editing commands and
shortcut bindings are unchanged. The shortcut toggle and arrow controls
occupy a compact third row. All three additional commands are mouse-only
and usable with keyboard shortcuts off.

- Clear Clipboard calls native QClipboard.clear(), removing text and
  other MIME formats from the standard clipboard. It verifies one
  observation contains no formats, not merely an empty textual value.
  Empty-byte writes (including swaps with empty outgoing text) now use
  the same native clear path. Clipboard ownership can change later;
  this does not clear clipboard-manager histories or the X11 primary
  selection and is not secure erasure.
- Clear Tab reuses contracted native replacement, discarding the entire
  active document without closing or renaming it, changing the clipboard
  or editing other pages. The caret and all selections collapse to byte
  zero. Like Delete Tab, clearing does not prompt for confirmation.
- Rename Tab uses Qt QInputDialog and QMessageBox. It trims the proposed
  title, rejects blank, duplicate or control-character-containing names,
  and doubles literal ampersands in the native label to avoid keyboard
  mnemonics. Names are unique case-sensitively. The originating page and
  original title are rechecked after the dialog's nested event loop;
  a canceled or stale rename does not modify a page. The dialog has its
  own normal text-entry keys; scratchpad editing shortcuts are unchanged.
  New generated tab names skip occupied names.
- The screenshot at assets/scratchpad.png was regenerated from the actual
  Qt5 application using QWidget.grab() on Linux/offscreen at Qt scale 2,
  with a blank demonstration page renamed Notes and another tab for
  illustration (2080 × 960 PNG). The previous owner-supplied screenshot
  remains in Git history. The application still launches with one blank
  Tab 1; no example contents are saved or loaded.

The owner's attached computer10 log verifies cycle 16: 130 tests passed
in 7.631 seconds and raw 1/0/0/0/1 with zero actionable findings (Pylint
9.99692023406221). This feature revision has 64 executable named
functions, 59 at 15+ and five remaining shortfalls. There are 996 direct
Deal attachments (+20): the new rename function has 17; existing
clipboard and dispatch functions gain three. All surviving direct
contract counts are preserved or increased; the five previous small
adapter shortfalls are unchanged. The 118 original pure-policy
negative witnesses remain byte-identical.

Local verification uses real native widgets offscreen, Python 3.13.5:
PyQt 5.15.11 / Qt 5.15.15 / QScintilla 2.14.1: 140 tests passed
(21.324 s); PyQt 6.12.2 / Qt 6.12.0 / QScintilla 2.14.1: 140 tests
passed (19.463 s). Compilation and direct contract inventory,
duplicate-expression/label and source-explanation tests pass. Tests
include real native rename dialog acceptance, invalid and canceled
names, reentrant tab switching, default name collisions, disabled
shortcuts, literal ampersands and MIME clearing with failed verification.
Selected new contract predicates have direct negative witnesses. These
checks do not prove mathematical independence, correctness, or actual
native Windows and real desktop clipboard behavior. No new dependency,
license change or analyzer suppression was introduced.

### Combined analyzer comparison

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

The combined gate exits 0. Pylint raw score: 9.997072599531617/10.
Only the previously approved mandatory Qt callback naming findings remain.

## Cycle 18: restore two-click clipboard swap (2026-12-29)

The owner reported that entering `test` and clicking Swap Clipboard
twice left the tab blank. Cycle 17 inadvertently routed both explicit
Clear Clipboard and ordinary empty text writes through QClipboard.clear().
A clear can be delayed or leave advertised empty-text MIME formats;
the stricter clear verification then rejects the second swap. The old
code fails both new regressions with a simulated delayed native clear
and an empty-text MIME snapshot. This reproduces the symptom, not the
specific compositor behavior on the owner's desktop.

Separate the two requests: None reads, bytes (including b"") write
plain text via QClipboard.setText(), and the literal "clear" invokes
QClipboard.clear() with strict absence-of-MIME verification.
The injected ClipboardAccess type and test backend follow this boundary.
The swap transaction still reads before writing, verifies the outgoing
text, rechecks the originating tab and only then replaces the document.
Clear Clipboard still removes binary MIME formats. No extra buffer,
retry loop, new dependency or shortcut change is introduced.
All 996 direct Deal attachments remain, including 21 on clipboard_transfer;
five contract-count shortfalls remain unchanged.


## Cycle 19: contracts for two successive clipboard swaps (2026-12-29)

The owner requested explicit Deal contracts covering two swaps. With
initial tab D and textual clipboard C, the first successful whole-tab
swap produces N(C), N(D) and the second produces N(D), N(C), where N
is the existing normalization. CRLF transport equivalence is allowed.
The property assumes the same unchanged tab and no intervening clipboard
change. It does not recover whitespace discarded by N.

The native transaction now returns an immutable SwapReceipt or None.
The dispatcher converts receipt presence to the existing Boolean
command outcome. Actual document bytes before/after and the one
verified clipboard write observation are used by the runtime
postconditions, including exact unselected-byte preservation for
Swap Selected. A stale outgoing snapshot or a reentrant same-tab edit
aborts the original replacement. The clipboard write may already have
occurred. No receipt is cached between user clicks; this avoids hidden
text history. The extra byte snapshots/checks add some runtime overhead.

Five Deal postconditions on the test-only observe_round_trip callable
check both real command outcomes, each first-exchange direction, and
each second-exchange restoration. Negative witnesses challenge all five
and every new production predicate. The new regression also exercises
reentrant changes within one tab. There are now 27 direct contracts on
swap and 1002 production/development contracts (64 functions, 59 at
15+; five shortfalls remain), plus the five test-only pair contracts.


## Cycle 20: mixed swap sequence contracts (2026-12-29)

The owner initially reported that `testtset` with the final four
characters selected became `test` after Swap Selected and remained
`test` after Swap Clipboard. Assuming a cleared clipboard and final
`tset` selection, the second operation should leave `tset` and the
clipboard should contain `test`. The parent produced the expected
values locally with native Qt5/Qt6 offscreen widgets. The owner then
confirmed that the actual desktop sequence worked and requested the
Deal contracts regardless.

The mixed-swap tests use actual toolbar clicks and event processing,
five explicit Deal postconditions (with individual negative witnesses),
and cases for empty/nonempty incoming clipboard, disconnected selections,
Unicode and both shortcut modes. The manual diagnostic probe considered
during investigation was removed before commit because it was no longer
necessary. No production application logic or contract is changed.


## Cycle 21: bounded native reads and missing dependency diagnosis (2026-12-29)

The owner asked to continue refactoring and contract coverage, then
reported a missing PyQt6.Qsci import on computer5 (Fedora 45/SecureBlue,
Python 3.15), with PyQt5 absent. A second RPM transaction attempted to
install Debian-only package names and failed. Fedora's matching package
is python3-qscintilla-qt6; the README now includes the appropriate
rpm-ostree install/reboot and native import verification. The binding
fallback reports both initial import errors and the relevant package
names, without mixing Qt versions. The host package installation
itself has not yet been verified.

Editor.contents now accepts an optional half-open span. Plain Copy
requests only selected byte ranges; Cut still captures the complete
native document and checks it after clipboard write to avoid deleting
from a reentrantly changed same tab. The raw Scintilla range message
uses the installed QScintilla writable-buffer overload; the high-level
QScintilla widget was deliberately not substituted. Seven distinct
input contracts bring the reader to 15; the five existing output checks
track the requested extent. The full native buffer and all 118 original
negative predicate controls are preserved where applicable. The
modifier accessor was experimentally removed but restored because
BasedPyright reported 33 warnings from incomplete Qt5 SIP types.
Four small-function shortfalls remain; no padding.


## Cycle 22: native startup boundary, paste receipts and enum contracts (2026-12-29)

The owner requested further refactoring and contract coverage. The
legacy exported main() is retained while approval for replacing
its callable API remains pending. A separate start_application
function returns the actual Qt application and visible scratchpad
window; 19 explained contracts validate startup without pretending
to predict the subsequent arbitrary event loop. Tests invoke startup
in fresh subprocesses, verify synthetic file paths and Qt options
are ignored, challenge every predicate and run the actual native
event loop with a timer-controlled nonzero exit. The direct main()
contract count remains five; delegated checks are not counted twice.

Paste now captures the originating document, union and caret before
clipboard access. A reentrant change invalidates the requested edit
rather than mutating stale offsets. Successful paste returns transient
native before/after evidence to six direct postconditions, replacing
the private Boolean outcome check; public command dispatch continues
returning Boolean outcomes. This adds five net direct attachments.
Extra full-document snapshots increase paste memory/time costs but
avoid stale edits; no history is retained. Native enum conversion
uses operator.index and exact built-in integer results, including
Boolean enum payloads. Enum lookup distinguishes declared aliases
from dynamically added lookalike attributes; both compatibility
helpers have new read-only and value checks. Four sub-15 functions
remain; their combined gap falls from 40 to 34.


## Cycle 23: built-in modifier accessor and Cut/Copy evidence (2026-12-29)

The owner verified cycle 22 at 9cb6c49 on computer10: 162 tests
passed in 9.053 seconds, raw analyzer counts 1/0/0/0/1 and zero
actionable findings; the Wayland launch returned to the shell with
no reported exception. The owner then requested more refactoring
and contract coverage.

Replace KeyEvent.modifier_flags's application getter with the
actual standard-library property(attrgetter("modifiers")) and a
type-only descriptor declaration. Earlier direct data-field trials
failed strict typing; a bare property trial similarly gave 34
BasedPyright warnings. The typed descriptor preserves the existing
instance and class attribute semantics without adding an analyzer
suppression or a runtime custom descriptor. Five getter contracts
and its three predicates disappear with the eliminated function.
No counted executable application function is made exempt. The
existing route input-contract coverage of native flags is unchanged.

Use the Python Enum declared member table directly and distinguish
missing-name AttributeErrors and nonmember TypeErrors with Deal
reason contracts.
The integer converter compares the underlying integer using
int.__int__, not potentially overridden coercion/equality, and
specifies the noninteger-payload TypeError. The adapters have eight
and eleven contracts respectively, not padded to fifteen.

Cut/Copy emits transient observed receipt data; its public command
result remains Boolean. Exact outgoing normalized clipboard text,
read-back success, selected extent, cut-only native before/after
data and final caret are contracted. Cut aborts if reentrant
clipboard handling changes the selected union, document or page;
a write may already have happened. Copy still uses only bounded
reads, while Cut now takes an additional full-document snapshot
after deletion. No cross-command state is introduced. Nine new
receipt checks replace the previous Boolean check (+8). There are
64 executable named functions, 61 at 15+, and 1045 contracts
(+6 net). Three shortfalls remain, total deficit 21 rather than 34.


## Cycle 24: selected swap guards and shared write verification (2026-12-29)

The owner confirmed cycle 23 at 2416175 on computer10: 170 tests
passed in 9.059 seconds; the five analyzers reported 1/0/0/0/1
raw findings and zero actionable findings. The owner requested
further refactoring and contract coverage.

The selected swap path now declares its scope explicitly. Snapshot
the actual selected union before the potentially reentrant read,
after read and after write. Abort on changed selection, source bytes,
page or mutable range input. Whole swap deliberately ignores
selections, including when the selected union covers the whole tab.
The successful receipt records the three selection observations
only for selected scope and the native final caret for both scopes.
The three new scope preconditions and six new receipt checks
are individually challenged. Invalid UTF-8 input is rejected before
writing the outgoing text. Contradictory writes must pass a new
shared verified_text_write policy before document mutation, used
by Copy/Cut and Swap, with 18 direct contracts covering MIME
coherence, explicit verification and exact/Windows read-back.
A rejected write may already have changed the clipboard. No
persistent history or OS-atomic transaction is introduced.

The owner was asked about replacing the internal enum lookup with
a batch interface. Instead this revision preserves the existing
single-member API, adds an optional numeric invariant used to
verify the two required native zero constants, and verifies the
legacy named member type and underlying integer. A distinct
ValueError reason specifies mismatch. This brings native_enum_member
to 15. The main integer-return API is retained; three new contracts
protect main-thread startup, argument sequence and native C-int
representability. Main and enum_value remain at eight contracts,
with no fabricated event-loop claims or unrelated enum restrictions.

There are 1079 direct production/development contracts (+34), 63
of 65 functions at 15+, two remaining shortfalls, and aggregate
deficit 14 instead of 21. New tests preserve all previous 118
negative controls and both original sequence test files.

## Cycle 25: two tab-local native zoom controls (2026-12-29)

The owner requested + and - buttons to change text size in the current
tab. Place them next to the navigation arrows with descriptive tooltips
and accessible names. They have no keyboard accelerator, work with
shortcuts on or off, and do not repeat while held. The existing nine
command keys and editing key policy remain unchanged.

Use the actual native SCI_ZOOMIN/SCI_ZOOMOUT messages and SCI_GETZOOM
rather than maintaining a parallel font-size model. Both native stacks
observed offsets -10 through +20; a button pressed at its native limit
does nothing. Fresh tabs use the default offset zero. Switching, clearing
or renaming a tab retains its offset, while deleting it discards the
offset with the tab. There is no disk persistence.

scratchpad_zoom.change_zoom has four preconditions and twelve individually
explained postconditions. The receipt stores original selection/document
metadata and actual before/after offsets for one call; no text copy is
needed. The constructor also verifies the initial native offset. The
source inventory totals 1096 direct production/development contracts,
64 of 66 functions at 15+, and two documented eight-contract shortfalls.
The original 118 negative witnesses and ten sequence-only Deal checks
remain intact. The new README screenshot is an actual offscreen Qt5
capture; the owner's previous screenshot is preserved in assets.

## Cycle 26: nine-analyzer coverage (2027-01-01)

The owner requested all nine analysis tools. The developer-only
requirements and combined analysis runner now include Radon, Vulture,
Bandit and standalone Pyflakes alongside the existing five. No runtime
editor dependency or behavior changes. Native tool exit codes and raw
reports remain visible. Radon's C-F grades are treated as complexity
review findings, not as failed analysis; all Vulture candidates and
all Bandit warnings remain reportable without new exceptions.
Three individual report-parser contracts and three regression tests
check the added formats and preserve the existing Qt naming exception.
See STATIC_ANALYSIS.md for the measured baselines and results.

## Cycle 27: complexity, static predicate declarations and process reuse

The owner confirmed the nine-tool baseline on computer10 and asked to
continue the reduction cycles. Convert eleven private predicate tables
(138 numbered dictionary fields) into immutable typed tuples, preserving
each callable signature, predicate expression, Deal attachment order
and message. The individual Vulture warnings were declaration false
positives, not dead contract implementations. Other imported predicate
tables are left unchanged for separate review.

Use structural AST and route matching, a shared source glob iteration
and unsafe-name pattern, shared independent deletion and byte-coverage
test oracles, and shared contract metadata extraction. All previous
negative witnesses and test cases remain. Use one standard-library
subprocess launch boundary for the nine analyzer modules and isolated
startup tests. It records the actual argv, native status and both
captured text streams and invokes Python directly without a shell.
Twelve input and four output checks have independent negative witnesses;
the 17th direct contract declares I/O effects. No editor behavior or
dependency changes, new suppressions or changes to the analysis policy.


## Cycle 28: isolated analyzer launches and complete predicate-table cleanup

The owner confirmed the cycle 27 computer10 transcript and directed that
the three remaining low-severity Bandit findings stay unapproved.
Convert all 33 remaining numbered predicate dictionaries to immutable
fixed-arity tuples, preserving each callable and all 197 individual
decorator references. Share the single delete-tab predicate between
window policy tables without losing any attachment. Use an explicit
native route lookup keyed by the full modifier mask, and divide the
developer report parser into distinct Prospector evidence and Radon
counting boundaries. Separate effect/exception metadata inspection in
the tests, retaining all previous witnesses.

Harden the analyzer runner by using Python -I for installed analyzer
modules and -E for the local startup module, whose imports must still
resolve the actual working tree. Retain the fixed module roster,
shell=False, exact argv observation, captured output and timeout
interface. Test a same-named shadow module in the working directory
and PYTHONPATH against the real installed Ruff. This reduces interpreter
module-shadowing risk, not all risks of executing developer tools on
untrusted code. The seeded, noncryptographic interval test remains
unchanged. No Bandit finding is suppressed or approved.


## Cycle 29: shared clipboard observation and immutable swap targets

The computer10 transcript confirmed the cycle 28 results at feacbba.
Keep the native MIME acquisition and optional clipboard mutation in
clipboard_transfer; derive the receipt in observe_clipboard from exactly
one MIME object. A missing or format-less MIME object yields empty bytes.
Read, explicit clear and text write retain their different verification
outcomes, including Windows newline-only comparison.

Capture the original document, target intervals and (for selected scope)
native selected union in a SwapTarget record. Observe the active page,
document, caller range sequence and selection in that order before
accepting either reentrant clipboard boundary. Reject a stale page before
touching it; do not read its selection for whole-tab scope. Preserve the
actual observations in the original successful swap receipt. Canonicalize
the ordered non-overlapping target for the existing contracted byte
extraction policy, including zero-width whole-tab targets. This introduces
additional pure validation work; it does not change native edit ordering.

Both helpers have direct runtime contracts; the existing outer boundaries
retain their contracts unchanged. Real Qt offscreen regressions challenge
missing and empty MIME objects, mutated caller ranges, moved selections
and changed document bytes. The native clipboard is not a transactional
storage system: a successful write followed by a stale target still
leaves the outgoing clipboard value, as in the previous design.


## Cycle 30: indexed report errors and reproducible interval coverage

The computer10 cycle 29 archive reproduced all four unapproved findings
and all 199 passing tests at 74db2a9. The report parser now scans a
single mapping or array through a common first-failure boundary. A
non-mapping record is identified by its zero-based record position;
a non-textual key is also identified by its zero-based position in
mapping iteration order. Error messages retain their original type
and prefix with these coordinates appended (key=None means the
record is not a mapping). No report values or key contents are
printed. The successful report-value API still returns the original
object unchanged. The 15 new direct contracts include a specific
negative witness for every precondition and postcondition.

Freeze the 300 historical Random(231) interval inputs as a data
fixture, independently comparing the 2177 original pairs and 19 empty
cases to the old generator. All earlier per-case assertions are
retained by AST comparison. The systematic additional test explicitly
tries all 33 by 33 ordered endpoint pairs, including every reversed
interval and every empty caret in the 32-byte document. The fixture
removes dependence on the runtime PRNG sequence for reproduction; it
is a test-coverage and repeatability improvement, not a security fix.
Neither subprocess warning is suppressed or approved.



## Cycle 31: bounded analyzer execution and unconditional module roster

Computer10 independently validated 347f3ec: all 202 tests passed in
10.435 seconds and the two unapproved Bandit findings were reproduced.
Set a 600-second direct child timeout for each of the nine configured
analyzers. This AI-selected deadline accommodates slow systems and
complicated analysis without intentionally aborting normal runs.
On timeout, preserve partial stdout and stderr as diagnostic
representations (including bytes), report failed execution rather than
fabricate zero findings, and run every subsequent analyzer. This is
not a cross-platform process-tree containment mechanism.

Enforce the existing module allowlist inside run_python_module itself,
rather than relying exclusively on optional runtime contract checks.
The original Deal precondition and all other decorators remain.
A real child-process test produces both output streams and times out;
an unwrapped-call test proves the roster check survives bypassing Deal;
a synthetic gate test checks the deadline on every tool, verifies
partial evidence and requires all later tools to run. The existing
launch/decoding failure regression is grouped with the new gate timeout
test. The app's normal GUI paths and compatibility APIs are unchanged.

Neither B404 nor B603 is suppressed or approved. Replacing or hiding the
necessary subprocess API purely to lower these generic security-review
counts is not justified. The remaining two contract-count shortfalls
are not padded.


## Cycle 32: reset zoom and always on top

Computer10 reproduced cycle 31 at d5a871f: 205 tests passed in
13.675 seconds and the analyzer finding counts matched.
Add the mouse-only 0 button next to + and - to set the active
Scintilla view offset to zero while retaining its document,
base font, selections and other view evidence. It reports no
change if already zero; each inactive page keeps its offset.

Add a checkable Always on Top: On/Off control. Toggle the actual
Qt WindowStaysOnTopHint rather than relying on the check state.
Reapply visibility, window state and normal geometry after flags
change, preserve the local focus widget, and request activation
only if the window was active before. Some window managers may
ignore requested stacking, positioning or activation; offscreen
Qt cannot reactivate a recreated platform window. The button
is initially off, does not persist between launches and has no
keyboard accelerator. Offscreen tests verify the widget and
QWindow flags, remembered focus, normal geometry, hidden-window
visibility, maximized state, and editor preservation.

The new native window module separates its toolbar/tab/input
responsibilities from the application entry point. The public
Scratchpad class, start_application and main imports continue to
work from scratchpad.py. The moved methods keep their decorator
ASTs; the module-qualified audit names reflect their new location.
A new screenshot is captured from the real Qt5 widget with sample
text, both controls and the topmost flag switched on.


With the two added Python paths the analyzed scope reaches 51 files,
crossing the installed Bandit progress-display threshold of 50.
Bandit's stdout progress bar otherwise contaminates its JSON report.
Use the pinned CLI's quiet JSON mode for report formatting only.
A live clean/dirty test compares ordinary and quiet JSON reports
apart from timestamps, including metrics, complete finding records
and native exit statuses. No security check or finding is suppressed.

## Cycle 33: exact Bandit scope and executable identity

Computer10 independently reproduced cycle 32 at 08357c0: all 214
tests passed in 14.958 seconds, and the nine raw analyzer counts matched.

Require the Bandit report's normalized file identities to equal the
invocation's requested scope, not merely meet a count. Read every
per-file severity/confidence vector and independently reconcile both
classifications against actual finding records. Require aggregate metric
sums to agree and reject analysis errors, nosec counts and skipped
tests. An incomplete or contradictory report fails the gate rather than
becoming clean. No rule selection, exemption or threshold is changed.
The development-only runner also rejects a relative or empty interpreter
path before starting a child process. Neither generic subprocess finding
is removed. The two small compatibility adapters remain below 15
contracts; no padding or public API change was attempted.

## Cycle 34: independent Radon source inventory

Computer10 independently reproduced cycle 33 at f2f9a21: all 223
tests passed in 15.702 seconds, and the nine analyzer counts matched.
A Radon report could omit a source file or substitute a declaration
without the existing count parser detecting the change. Parse the actual
requested Python sources into ASTs and reconcile the normalized outer
function, class and method identities against the pinned CLI report,
including kind, name, one-based line and zero-based column. Files with
no outer blocks are omitted by Radon itself. Class methods repeated
inside class records and function-local closures are not counted again.
Validate the exact A-F grade boundaries against the raw numerical
complexity scores without changing the C-F review threshold. Preserve
the legacy report-count API for its existing direct callers. The
stronger gate checks scope and internal consistency, not independent
complexity computations. The two generic subprocess warnings remain unapproved; the two small
compatibility-function contract shortfalls remain unresolved.

## Cycle 35: per-category diagnostic evidence

Computer10 independently reproduced cycle 34 at 46d71de: all 232
tests passed in 24.342 seconds, and the nine analyzer counts matched.
A Pylint or BasedPyright summary could redistribute findings between
categories while retaining the same aggregate count. An otherwise
approved Pylint naming diagnostic could then pass despite the summary
claiming it was an error. Reconcile the complete ordered vector of
reported categories with independent counts from the actual diagnostic
records. Reject unknown/missing categories, invalid counts and
category substitutions. Preserve the original minimum-file/module
semantics because Pylint can include imported modules. Do not suppress
the two generic subprocess warnings or pad the two small compatibility
functions with artificial contracts.

## Cycle 36: unambiguous JSON object members

Computer10 independently reproduced cycle 35 at 671f9f1: 239 tests
passed in 24.171 seconds, and all nine raw counts and gate status
matched. A mocked Pylint report could contain an initial unapproved
diagnostic array followed by a repeated messages key holding only
the approved Qt naming diagnostic. The default JSON decoder discarded
the earlier array before the category reconciliation ever ran.
Use a shared object-pairs hook to reject repeated decoded member names
in every JSON object, including nested reports and equivalent Unicode
escape spellings. Keep original member values and insertion order for
valid reports, and maintain the untouched raw output and fail-closed
continuation through all nine tools. No analyzer selection, threshold
or approval changes. This does not implement a complete stricter JSON
dialect: non-finite values in unused fields and excessively nested
reports remain separate validation concerns.

## Cycle 37: project-wide test contracts and shell verification

Computer10 reproduced cycle 36 at 47d08bb: all 249 tests passed in
27.009 seconds with the same nine raw counts and gate exit 1.
The owner expanded the fifteen-contract requirement explicitly to the
test suite and requested ShellCheck plus Bash syntax checks of every
shell script. Do not grandfather the prior test-side exemption.
The same-scope parent inventory had 392 named functions, 78 qualified,
314 shortfalls and 4684 missing direct attachments. Cycle 37 observes
395 functions, 83 qualifying and 4654 missing, including 310 test-side
and two original production shortfalls. Keep the strict audit red until
these are resolved; do not invent predicates merely to raise counts.
A source inventory is evidence of direct declarations, not mathematical
proof of independence. The runtime audit confirms the five newly
qualified functions (one audit function, three fixtures and one test).

Recursively discover project-authored .py files, pruning generated
environment/cache/build directories. The two .pyi files contain ten
type-only signatures, not executable named functions. Check both with
all nine tools separately; run Vulture with actual consumers present.
Correct three Ruff stub findings and one Flake8 line-length finding.
Five Vulture declaration-only candidates remain visible; Radon ignores
.pyi files natively. Extract the installation test's inner Bash program
into its own script; check all five .sh paths with both ShellCheck and
bash -n. The Linux CI now runs the shell gate and strict contract audit
(the latter intentionally fails until all shortfalls are resolved).

## Cycle 38: context-preserving swap sequence contracts

Computer10 independently reproduced cycle 37 at b423c28: 251 tests
passed in 28.196 seconds, the strict project audit and stub gate both
exited 1, and all five shell scripts passed ShellCheck 0.10.0 and bash -n.
Both existing swap sequence observers now have fifteen direct contracts,
combining the five original exchange conditions with ten independent
native context preservation conditions. Group immutable tab and policy
state rather than using an oversized record. Consolidate shared observers
and preservation predicates in tests/swap_context.py and the regression
methods in tests/test_swap_contracts.py; retain all original cases and
method names, including both previously separate mixed-swap tests.
Capture a nonempty inactive tab and selection, different zooms and the
topmost setting in both native integrations. Challenge each new
preservation validator at both intermediate and final observation, and
verify the ten shared snapshot output validators and five prerequisites.
Three regression methods each carry fifteen direct evidence-coverage
contracts. No production source or analyzer approval changes.
