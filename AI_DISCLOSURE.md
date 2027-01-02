<!-- AI-assisted project provenance, verification history and file-integrity records. -->

# AI disclosure — Scratchpad

- Project: [AndersH3/scratchpad](https://github.com/AndersH3/scratchpad)
- Date of this revision: 2027-01-02 (UTC)
- AI systems: Google Gemini (original design and ZIP generation; exact
  model/version unknown), and OpenAI ChatGPT (GPT-6.2, subsequent
  implementation and this disclosure), with a Python shell, GitHub
  connector, browser and web research tools.
- Requested and directed by: Anders Hellström (repository owner).
- Starting Git revision:
  `dc539d1dd50ee1032371f3efde3947d5e08abd792ac401b6114b2a460b0c1654`

## Scope and provenance

### Original design and ZIP generation — Google Gemini (2026-12-24)

The original scratchpad project was developed in a conversation between
**Anders Hellström** (requirements, design direction and repository owner)
and **Google Gemini** (AI research, suggested designs, prototype code,
configuration and archive generation). The repository owner identified
the participants and supplied the original archive to OpenAI ChatGPT for
import into GitHub.

Primary source: [Minimal GUI Editors — shared Google Gemini conversation](https://share.gemini.google/cueGwS5C2okM).
ChatGPT opened and reviewed all twelve prompt/response exchanges on
2026-12-27. The shared page displays creation on December 24, 2026 at
10:58 AM and publication on December 27, 2026 at 06:13 AM (the page
does not specify the time zone). Its displayed mode is "Everyday help";
the exact Gemini model/version is not disclosed by the shared page.
The page labels the participants "You" and "Gemini"; the identification
of "You" as Anders Hellström is confirmed by the repository owner.

The original conversation established the following design history:

- Anders wanted the smallest maintainable open-source GUI editor in
  application code, excluding the size of dependencies. Gemini compared
  existing editing engines and proposed using library functionality.
- Anders specified a replacement for the normal menu: five buttons for
  Cut, Copy, Paste, Select All and Invert Selection. Gemini identified
  disconnected selection ranges as the key technical requirement,
  initially provided a Tkinter prototype, and proposed Textadept with
  Scintilla for native multiple selections.
- At Anders's request, Gemini developed a Textadept Lua configuration
  and illustrative GTK 3 and Qt 5/6 toolbar integration snippets.
  Anders specified a clipboard-only scratchpad rather than a file
  editor, chiefly exchanging text with text fields and online editors.
  He requested trimming both leading and trailing whitespace/newlines;
  Gemini's finalized design normalized line endings, removed spaces
  and tabs before line breaks, and trimmed those boundary characters.
- In turn 12 Anders asked Gemini to put the work in
  `AndersH3/scratchpad`. Gemini stated that it could not access GitHub
  and instead generated `scratchpad.zip` using Python's standard
  `zipfile` module. Its displayed execution output reports a successful
  ZIP integrity check, a Python syntax parse of the Tkinter prototype,
  seven archive members and a total archive size of 7,959 bytes.
  The snippets were proposed integration code, not evidence that
  Gemini built or tested a complete modified Textadept application.

### Original artifact identity and import verification (2026-12-27)

The user-provided original `scratchpad.zip` was retrieved from the
earlier conversation's saved upload. ChatGPT computed the following
identifiers from the actual archive bytes:

- Filename: `scratchpad.zip`
- Size: 7,959 bytes
- SHA-256: `be8ae05d3168bbce71059b24f7486eb0b66f261c1c6a570fd7e19c48dce4e87b`
- MD5 (legacy identifier only): `5fd4e64d51990080f82137555f990815`
- ZIP CRC/integrity check: passed for every member.

The repository's [historical ZIP import commit](https://github.com/AndersH3/scratchpad/commit/d795410721ba722d9fa84462baf0c02efff245f0eab4768ca4184711fb18f882)
(`Import scratchpad project from ZIP archive`, 2026-12-24T10:43:55Z) records
the seven paths below. ChatGPT retrieved the files at that exact
historical revision and compared the decompressed ZIP member bytes with
the corresponding Git file bytes. All seven matched byte for byte;
their sizes also match Gemini's displayed archive-generation output.
The original archive members and their SHA-256 identifiers are:

| Original ZIP member | Uncompressed bytes | SHA-256 |
|---|---:|---|
| `README.md` | 4176 | `dee60acf664ad0f0c54299eb416183f4bf90f616af887b3b32a894b695761de8` |
| `init.lua` | 4637 | `51d8e5b21d0ca51ccacca66bb0557008abb791a8d9accd92045a988de9bd97be` |
| `patches/gtk_toolbar.c` | 1880 | `4ddb31f626a6fca81601b1912099a6aace49d946f0b7287fa2348393ef58170d` |
| `patches/qt_toolbar.cpp` | 1640 | `0a3aaadcc3b57ebacfd3f9f59f1200179ec6661fbf7cbb0a3ba47f685f02c9d4` |
| `prototypes/tkinter_scratchpad.py` | 2341 | `47b73aadb056f7ef6b7ba12fcfb5e33b432fc9bc86680f8ceb0b29205496225e` |
| `NOTES.md` | 1656 | `8cad5601b601119db42ea8d207b4806b708cd8847299c74b461322e51f3a9b55` |
| `.gitignore` | 65 | `ea23702afe7df5be4f9f38ff85cd6b8bfba16e387e333176c8dbcc269ccf9564` |

This provides direct evidence connecting the owner-supplied ZIP,
the shared Gemini conversation's inventory, and the historical Git
import. It does not establish the origin or ownership of every line
of code, certify the accuracy of Gemini's upstream software claims,
or independently verify that the remote share's downloadable ZIP
has the same archive hash (the local user-provided archive was used).
The imported material remains recoverable from Git history.

### Subsequent implementation — OpenAI ChatGPT

After import, Anders directed the subsequent development, including a
standalone Python/QScintilla implementation using Scintilla, changes to
the toolbar, clipboard and selection behavior, keyboard routing, tab
support, code refactoring, Deal contracts, static analysis, regression
tests, documentation and the Windows port. These changes were developed
with OpenAI ChatGPT assistance and are described in the revision history
below. This is distinct from Google's Gemini-generated original ZIP.
The project uses existing third-party libraries; see [CREDITS.md](CREDITS.md)
and [LICENSE](LICENSE). Neither AI attribution nor the archive comparison
implies independent verification of all licensing, authorship or
correctness claims.

The 2026-12-27 provenance update changed only this disclosure. The
application source, tests and other files, and their integrity table,
were unchanged. No application tests were rerun for that documentation-only
revision.

For the preceding refactoring revision, the AI read the parent repository
files and generated or modified the source and documentation. The AI designed the two-row button layout,
native arrow button wiring, module boundaries, range-merging refactor, event
routing, contract predicates, contract audit and regression tests; it wrote
the installation instructions, design notes, credits, and this disclosure.
The user specified the application requirements and clarified that the
minimum is 15 meaningful Deal contracts **per applicable nontrivial
function**, with documented exceptions for trivial wrappers. The AI
classified pure application policies as the contract boundaries and
documented the remaining Qt adapters, I/O orchestration, and specification
helpers separately. The classifications and contract quality remain
subject to human review.

The arrow buttons use built-in Scintilla commands, and unmodified movement
may collapse a selection. The AI chose auto-repeat, labeled accessible
directions, and two toolbar rows. The user did not prescribe a specific
arrangement. In an earlier follow-up revision, the user explicitly requested
that physical arrows stop working when shortcuts are off. The AI changed
the keyboard-only routing policy, added a distinct Deal postcondition and
regression tests, corrected the previous toolbar comparison test to enable
shortcuts before each keyboard baseline, updated the toggle tooltip and
documentation, and recomputed the file hashes. Home, End and page navigation
retain their existing behavior on the dedicated navigation keys.

In the preceding revision the user reported that keypad arrows still worked when
shortcuts were off. The AI identified the loss of the keypad modifier
prior to routing and added a portable keypad classification plus Linux
XKB keysym and standard physical scan-code fallbacks. Both Num Lock modes
of the four arrow positions (2, 4, 6, 8) are blocked while shortcuts are off,
along with keypad Home/End/Page navigation. Dedicated Home/End/Page keys
and ordinary number-row digits remain usable. The AI selected this broader
keypad-navigation policy to prevent alternate navigation paths; other
keypad digits and operators are unaffected. The user reported that the application now works on computer10; the exact
physical event representation has not been captured. Native mapping references
are in CREDITS.md.

## Static-analysis revision, cycle 1 (2026-12-26)

The user requested correction of findings, targeting a 50% raw reduction
per analyzer and cycle. The AI performed the refactor, typed predicate
records and interface definitions, formatting, test-fixture annotations,
reproducible tool configuration and documentation. It selected PyQt5
stubs as the primary type-check target because they match the available
Debian environment; the Qt6 runtime fallback was retained but was not
tested here. The AI did not change the user's intended toolbar, typing,
selection or keypad policy. Changes to Qt event signatures handle absent
events explicitly; the clipboard/viewport adapters reject unexpected
unavailability with an explicit error. Existing exact-integer validation
and contract-only parameters are retained.

All five raw diagnostic totals improved by at least 70% using the original
analysis scope and tool settings: Pylint 140 to 28, Prospector 30 to 9,
BasedPyright 2245 to 276 (42 errors to zero), Ruff 19 to zero, Flake8 243
to 13. All 59 tests passed on real offscreen Qt5 widgets with installed
Deal 4.24.6. The 130 executable contracts and negative controls remain;
the PRE/POST tables were verified by AST after removing typing-only casts.
See STATIC_ANALYSIS.md for exact versions, residual findings and limitations.
No suppression was introduced. There was no independent human code review
or live Wayland/Qt6 test of the revised code.

## Static-analysis revision, cycle 2 (2026-12-26)

The user asked to continue refactoring and target a 50% reduction per
analyzer. The AI selected Qt's native event-filter interface for the editor
and viewport, consolidated the restricted event paths, separated command
dispatch, and explicitly blocked middle-button double clicks in addition
to the previous press/release restriction. It introduced a typed facade
that delegates to Deal's actual decorators and migrated route validators
to Deal's own short-form mapping while preserving the original API,
predicate meanings and messages. It reorganized the existing 53 GUI
tests into feature modules, extracted shared QtTest fixtures, clarified
ignored native command results and strengthened action assertions. The AI
added two regression tests, updated this disclosure, contract exceptions,
credits/notes as appropriate and documentation, and recomputed file hashes.

Before this revision the user supplied computer10 terminal output showing
all 59 cycle-1 tests passed and a Wayland launch with platform mouse-grab
notices. The AI did not directly operate that desktop. Cycle 2 used the
same Python 3.13.5 / Qt5 / QScintilla / Deal environment, with all 61 tests
passing and compilation succeeding. All static-analysis targets were met:
Pylint 28 to 6, Prospector 9 to 4, BasedPyright 276 to 17 (zero errors),
Ruff remains zero, Flake8 13 to 1. All eleven Python files were analyzed,
with the original rule settings and no diagnostic suppressions. The Deal
static extractor recognized the same 130 contracts in order with unchanged
messages; AST comparisons verified all 107 inline predicate bodies after
inverting the short-form mapping, and the PRE/POST witness tables are
unchanged. See STATIC_ANALYSIS.md. The remaining 17 BasedPyright warnings
and required Qt callback naming are not hidden. Qt6 and actual Wayland
interaction with the new event filter remain unverified by the AI.

## Static-analysis revision, cycle 3 (2026-12-26)

Starting commit: `ea4960f0b3286192d7afe2720a1cb39b20b5d681266466ea57f8038954fd8c32`. The AI selected a shared Qt
binding module, retained the old export name sets, introduced the standard
override decorator with a conditional typing-extensions backport on
Python 3.10/3.11, clarified numeric modifier comparisons and untrusted
tuple checks, added two regression tests, and updated the documentation
and hashes. The user supplied computer10 terminal output confirming all
61 cycle-2 tests passed and a clean Wayland launch/exit. Cycle 3 itself
was tested on real offscreen Qt5 widgets; all 63 tests and compilation
passed. The AI compared Deal static extraction and predicate-record
ASTs, confirming all 130 contracts and their messages/order, 114 original
negative controls and 16 marker declarations remain; two modifier
predicates intentionally use numeric equality. The existing PRE/POST
tables are unchanged.

Pylint 6 to 5, Prospector 4 to 4, BasedPyright 17 to 7 (zero errors),
Ruff remains zero, Flake8 remains 1. Three raw targets were not met;
the AI chose to preserve required Qt names, strict integer validation,
the contract-only parameter and public route signature rather than
introduce suppressions or incompatible changes. See STATIC_ANALYSIS.md.
Qt6 and Python 3.10/3.11 runtime behavior were not independently tested.

## Static-analysis revision, cycle 4 (2026-12-26)

Starting commit: `45ee60477be475ae7642ab5c13383e88767424d265ee436874eaf3d08e6554b5`. The user reported all
63 cycle-3 tests passing on computer10 in 1.871 seconds and a clean
Wayland application launch/exit. The repository owner explicitly
approved the breaking Python helper API changes: the new KeyEvent input
record and TypingPlan return record. The AI authored the code migration,
the native inserted-byte/final-length checks, typing/protocol boundary
updates, three extra test methods, four new individually challenged Deal
predicates, documentation and updated file hashes. The AI selected the
standard-library dataclasses and logging implementation, and chose to
stop further planned edits/caret restoration, rather than attempt unsafe
automatic rollback when a native failure is observed. Native editing is
not transactional; length agreement does not prove byte equality.

All 66 offscreen Qt5 tests and Python compilation passed. Deal static and
runtime checks retain the original 130 contracts plus four new contracts
across eight functions, preserve existing predicate meaning and all 114
original negative witness values; 118 negative controls now pass, plus
16 effect/exception declarations. A differential check of 86,016
keyboard events and 6,000 randomized caret cases matched the preceding
revision's output hashes. See STATIC_ANALYSIS.md for the method and
remaining raw diagnostic counts. Pylint 5 to 2, Prospector 4 to 1,
BasedPyright 7 to 3 (zero errors), Ruff 0 to 0 and Flake8 1 to 1. The sole
Flake8 result is retained because Qt requires the eventFilter name. No
diagnostics were suppressed. Cycle 4 was not tested on computer10's live
Wayland desktop, against Qt6 or on Python 3.10/3.11. No external source
was copied or additional runtime dependency introduced.

## Tab feature revision (2026-12-26)

Starting commit: `a0f707670aaf396c9b314ed8f22834586fe9701fcd8460aa8cc7ff591795fea4`. The user supplied
computer10 output confirming all 66 cycle-4 tests passed (1.652 seconds)
and a clean Wayland launch/exit. The user expressly requested tab
support with Create Tab and Delete Tab at the beginning of the button
row. The AI selected Qt's native QTabWidget and independent native
QScintilla editors, the 17-button layout, stable sequential tab labels,
a protected final tab, immediate deletion without confirmation for other
tabs, and the adjacent-tab selection policy. The existing shortcut
toggle is window-wide, new tabs inherit its state, tab management has no
new keyboard shortcuts, and no file I/O, session persistence or undo
was added. Clipboard exchanges use the originating page and abort
destructive document mutation if the active page changes during
clipboard access; already completed clipboard writes cannot be rolled
back reliably.

The AI authored the widget and dispatch changes, updated the previous
toolbar-count regression and added eleven tests covering native tab
behavior, focus, isolation, native deletion, shared shortcut/clipboard
policy and injected tab changes during clipboard calls. All 77 tests
and compilation passed. All 134 runtime contracts and 118 negative
controls were retained without modifying the contracted policy
functions or the contract-audit test. All five analyzer raw counts match
cycle 4 (2, 1, 3, 0, 1 respectively, including zero BasedPyright errors),
with no new suppressions. The AI updated documentation, licensing
credits and file hashes. This feature was verified offscreen on Qt5;
it has not been manually verified on computer10's Wayland desktop, Qt6,
or Python 3.10/3.11. No additional runtime dependency was introduced.

## Static-analysis revision, cycle 5 (2026-12-26)

Starting commit: `78ac9e3c756b092f2c22aa904ee67dfad707da6f4bd471266809a844d89cabae`.
The user supplied computer10 terminal output confirming 77 tests passing
in 1.763 seconds and Wayland launch/exit with Qt platform mouse-grab
warnings. The user requested another refactoring cycle with a 50%
reduction target for each analyzer. The AI verified the baseline against
GitHub, reran the same five tools on fourteen Python files before and
after edits, and authored the exact-type library-utility refactor and
typed Deal-audit interfaces. The standard-library identity function is
an equivalent spelling of the original strict type check, not a bug fix.
The AI also added one contract regression covering integer subclasses,
integer enums and a class-spoofing proxy, and checked all existing
witnesses and contracts. The AI chose to keep Qt's required eventFilter
name and the pre-3.12 override fallback intact rather than alter
external behavior or suppress findings. Pylint, Prospector, BasedPyright,
Ruff and Flake8 respectively changed from 2, 1, 3, 0, 1 to 1, 0, 1, 0, 1.
Flake8 did not meet the 50% target; Ruff was already clear.
No new dependency, analyzer setting, UI change or contract weakening
was introduced.

Verification: 78 tests and compilation passed; all 134 contracts and
118 original negative controls were retained. The two original witness
tables and the contracted function definitions were compared by AST.
The two integer specification helpers returned identical booleans in
38,627 differential cases. All original production modules other than
scratchpad_core.py are byte-identical to the baseline. The AI updated
the documentation and exact file hashes. Test results reflect local
offscreen Qt5, not live Wayland, Qt6, or Python 3.10/3.11. The user has
not yet independently tested cycle 5.

## Static-analysis revision, cycle 6 (2026-12-26)

Starting commit: `fb73f9ee2025281514535800ab4d70e2e44c747187909412a16cb9bc96b20313`.
The user supplied a computer10 log confirming all 78 tests passed in
1.759 seconds and Wayland launch/exit with Qt platform mouse-grab warnings.
The user requested continued 50%-per-category refactoring and expressly
approved only the required Qt callback naming exception, with original
raw findings retained. The AI selected API feature detection for the
override compatibility import and pinned the existing typing-extensions
library in the optional analysis environment to make both imports
statically visible. The AI implemented and tested the development-only
combined analyzer gate, exact AST-derived exception classification and
six gate regressions. The gate accepts at most one diagnostic per tool
for the named Qt override, never suppresses a rule and keeps raw output
and exit statuses visible. The application does not import the gate.

The baseline was verified against all GitHub blobs and rerun with the
same analysis environment. Raw counts changed from 1/0/1/0/1 to
1/0/0/0/1 (Pylint/Prospector/BasedPyright/Ruff/Flake8). Both residual
naming diagnostics are approved; actionable findings are zero.
The raw Pylint and Flake8 targets were not met. The AI did not change the
native callback or analyzer rules. The 84 tests and compilation passed;
all original 134 contracts and 118 original negative controls remain
unchanged, as do the GUI, keyboard, core and contract facade. The
development package was copied from an existing verified installed
distribution only into the analysis venv, not the repository.
Runtime requirements were unchanged. The AI tested the standard override
without site packages and the real fallback under a simulated absent
standard API; actual 3.10/3.11, Qt6 and live Wayland testing of cycle 6
was not performed. The AI updated the documentation, credits, contract
scope and file hashes.

## Static-analysis revision, cycle 7 (2026-12-26)

Starting commit: `635ab06aa52e0905791861f0a2c2bec8ef960bb2ae2c19f3d9f081318a6964fa`.
The owner supplied computer10 native-extension analyzer diagnostics:
the original Pylint/Prospector runs reported 160/156 findings and the
subsequent explicit allow-list Pylint run reported 42 (38 enum-member
and four naming findings). The owner also reported all 84 tests
passed on computer10. The AI chose to resolve validated native enum
members centrally, use direct Qt imports with explicit legacy exports,
and add a native-aware Prospector profile and exact Qt extension
allow-list to the development gate. It designed and implemented three
new compatibility tests. The gate loads explicitly listed trusted Qt
extensions during analysis; no diagnostics are suppressed. The
existing mandatory callback exception is unchanged.

The AI verified the starting repository blobs and ran all five tools,
the full gate, compilation and all 87 tests in the local Qt5 offscreen
environment. The original-settings and native-aware raw counts are
both 1/0/0/0/1; the complete gate exits 0 with zero actionable findings.
A separate temporary negative probe demonstrated that the two
native-aware analyzers still report genuinely missing members.
All 134 contracts and 118 original individual negative controls
remain. No new runtime dependency or GUI behavior was introduced.
The AI updated the source documentation, contract inventory narrative,
analysis report and exact file hashes. The user did not specify the
implementation choices; they were made by the AI. Actual computer10
post-change analyzer results, Qt6 and real Wayland GUI operation have
not been independently verified for this revision; no measured
50% reduction on that machine is claimed.

## Computer10 verification follow-up (2026-12-26)

Starting commit: `9b7b18075ce14791b5551d06ea390201f03f89f986862296e39d505b49eac7b9`.
The owner supplied a terminal transcript of a successful fast-forward,
all five analyzers, gate exit 0, and all 87 tests passing in 1.779
seconds on computer10. The AI reviewed the transcript and verified all
29 starting repository file blobs. The AI chose to record the aggregated
results and the transcript's integrity identifiers in STATIC_ANALYSIS.md,
without publishing the raw transcript or its local paths. The reported
native-aware raw results were 1/0/0/0/1, with zero actionable findings
for all five tools, matching the earlier local result. The previous
cycle's computer10 results and the intermediate Pylint run are compared
separately because extension introspection settings changed. The raw
Qt callback naming findings remain visible. The AI updated only
README, STATIC_ANALYSIS and this disclosure (including file hashes).
No application behavior or dependency, contract, test, or analyzer
configuration was modified. The computer10 test run was offscreen
and its selected Qt binding is not identified in the transcript;
this is not independent Qt6-only or live Wayland verification.

## Static-analysis revision, cycle 8 (2026-12-26)

Starting commit: `c3fea85befe298b4133aafd2dad3778d797bd773931bcabe6e51404f5c22ddeb`.
The owner requested further refactoring targeting 50% reduction per
category. Since cycle 7 had no actionable findings, the AI elected to
correct weaknesses in the developer quality gate instead of changing
lint rules, suppressing diagnostics or altering the Qt API. The AI
verified all 29 baseline Git blobs, identified summary/count and
execution-failure handling gaps, designed the per-tool execution and
report-validation refactor, and expanded the gate tests. The stricter
gate checks required counts and reported scope, expected Prospector
tools and effective allow-list, diagnostic object types and exact
Pylint exception metadata. A failed subprocess cannot skip later
analyzers. Test fixtures were expanded for the pinned report schemas.

The AI ran all five analyzers, the combined gate, compilation and
93 tests in the local PyQt5 offscreen environment. The raw counts
remain 1/0/0/0/1 and no actionable findings remain; the 50% raw target
is not met for the two mandatory-name diagnostics. All application
code, dependencies, analyzer rule settings, 134 Deal contracts and
118 original negative controls are unchanged. The AI replayed the
five raw analyzer reports from the owner's cycle 7 computer10 log
through the new parser, preserving their counts; that does not
constitute a fresh computer10 analyzer run. The AI also demonstrated
that the old parser accepted an inconsistent empty report, which the
new regressions reject. Qt6-only and actual Wayland testing were not
performed. The AI chose the developer-gate refactoring, added six
tests, and updated the documentation and file-integrity digests.

## Cycle 8 computer10 verification follow-up (2026-12-26)

Starting commit: `d68b43d505adf2b18e2c0cc9e13216f5c21b925806e0fee1007b3a39165b8d15`.
The owner supplied a terminal transcript showing a fast-forward to
that commit, the five analyzer outputs, quality-gate exit 0 and all
93 tests passing in 1.765 seconds on computer10. The AI reviewed the
transcript and verified all 29 starting repository file blobs. The
raw counts are 1/0/0/0/1, with zero actionable findings, matching the
local cycle 8 verification. The AI elected to add only the aggregate
results and transcript-integrity identifiers to STATIC_ANALYSIS.md,
update README and update this disclosure including the file hashes.
The raw transcript and its local paths are not published. Application
code, tests, the contract inventory, dependencies and analyzer rules
are unchanged. The transcript demonstrates offscreen verification on
computer10, not a separate Qt6-only test or a live Wayland launch.
No independent execution on the physical computer was performed by
the AI.

## Source documentation revision (2026-12-26)

Starting commit: `083368354182b8e07155f91b5c3a1efcd176907cd43f5c1dea6901635931d5c5`.
The owner requested explanatory comments for all Deal contracts,
functions and files. The AI inspected all 29 baseline files and
verified their Git blob IDs. It authored 207 named-function purpose
comments, 111 predicate-lambda condition explanations and 134
individual Deal decorator rationales; it added purpose headers to 28
files. The AI chose to preserve the standard AGPL-3.0 LICENSE verbatim,
and documented the sole header exception in the credits and contract
inventory. The AI kept the existing Python docstrings and did not
alter executable syntax, any contractual logic or the assertion suite.

The AI checked that each definition, lambda and decorator has an
adjacent source comment. The 17 original and edited Python syntax trees
and non-comment token streams were compared for exact equality
(disregarding source positions, comments, non-significant newlines and
encoding tokens). The five pinned analyzers, quality gate, 93 tests and
compilation were rerun locally. The original 134 contracts and 118
negative controls are retained. The raw counts remain 1/0/0/0/1 and
the two approved callback naming findings are visible with zero
actionable findings. This confirms syntactic and tested behavior
preservation, not a formal proof of comment accuracy or independent
live Wayland, Qt6-only or computer10 behavior. The AI updated the
per-file inventory, project documentation and integrity table.

## Source documentation computer10 verification follow-up (2026-12-26)

Starting commit: `401bbcd66cdf079637071a77ea4e87d7f393950881a7158ce723685d5ae526e4`.
The owner supplied a terminal transcript of the fast-forward, five
analyzer outputs and all 93 tests passing in 1.786 seconds on
computer10. The AI reviewed the transcript, verified all 29 starting
Git blob identities and replayed the reported outputs through the
current analyzer parser, reconstructing a successful combined gate
decision. The transcript itself does not print the aggregate exit
status. The raw counts were 1/0/0/0/1 with zero actionable findings.
The AI chose to record the aggregate results and transcript integrity
identifiers without publishing the raw log or local paths. Only
README, STATIC_ANALYSIS and this disclosure (including its file
integrity table) changed. All application code, comments, contracts,
tests, dependencies and analyzer configuration remain intact. The
offscreen transcript does not identify the selected Qt binding and
is not live Wayland or separate Qt6-only testing.

## Cycle 9: library refactoring and contract-scope audit (2026-12-26)

The owner requested further refactoring, more library use and a check
of the 15-contract minimum. The AI verified all 29 starting file blobs
and chose to use existing Python standard-library byte and iterator
operations (bytes.splitlines, next, enumerate, reversed, itertools.chain,
pairwise and islice) to avoid redundant copies and intermediate lists.
The exact implementation choices were not specified by the owner.
The independent regex-based normalization oracle remains in place.

The owner explicitly confirmed retaining the documented exceptions
and requiring 15+ meaningful contracts on every applicable nontrivial
production function, with an audit of every exemption. The AI therefore
retained the applicability policy rather than padding wrappers,
protocols, I/O adapters, test helpers or validators with arbitrary
contracts. It inventoried all 85 named
production functions, recorded 77 specific exemptions with reasons,
and verified that the eight applicable policy functions have 15–20
actual Deal contracts each (134 total). Another 128 named test/fixture
functions and 111 predicate lambdas are outside the policy threshold.
This is not literal 15-contract coverage of every Python function.
The exemption decisions remain subject to maintainer review.

The AI added two property regressions and three scope/comment checks,
expanded root-level analyzer discovery to all Python filenames and
updated the documentation and integrity table. Comparison of syntax
trees confirmed the 134 original decorator expressions, 111 predicate
lambdas and both original negative-witness tables are unchanged.
The functions themselves are intentionally refactored, so this is
not a claim of whole-program AST equivalence. No dependency or analyzer
rule change, new suppression, new GUI feature or actual user clipboard
data was introduced.

The AI ran 197,608 normalization comparisons, 4,095 exhaustive short
selection cases and a small illustrative unwrapped-policy memory
benchmark, then ran all 98 unittest tests, Python compilation and all
five analyzers. The gate exited 0, with raw counts 1/0/0/0/1 and zero
actionable findings. The benchmark excludes Deal runtime overhead and
native memory; see STATIC_ANALYSIS.md for exact results. This is local
offscreen Qt5 verification, not a new run on computer10 or a live
Wayland/Qt6 validation.

## Cycle 10: concrete helper and native adapter contracts (2026-12-27)

The owner asked for at least five contracts on concrete production
functions previously below the 15-contract tier, and explanations for
every contract. The owner explicitly reconfirmed the special exceptions
for protocols, validators, Deal's own forwarding machinery and tests.
The AI verified the 30 starting file blobs against the Git tree and
chose the particular new input, output, lifecycle, native state and
effect/exception checks. It constructed both tiers' exhaustive scope
audit with named exemptions and retained the original eight policy
functions, 134 attached contracts, original predicate dictionaries and
118 original negative-control witnesses by syntax-tree comparison.

The AI added 280 runtime contract attachments to 46 concrete native
and smaller helper boundaries (5–9 apiece), bringing the runtime total
to 414 on 54 functions. It used actual installed Deal chain and
introspection machinery, with fresh lifecycle validators for each
target rather than sharing already-bound mutable validator instances.
Typed short-signature namespaces use the AttrDict mapping passed by
Deal. Concrete keyboard helper and table definitions moved to
scratchpad_key_helpers, retaining scratchpad_keys public imports.
The clipboard interface declaration moved to the shared native
boundary and is still available from scratchpad. The palette mapping
was made a separately auditable function. Validator-only code and
per-method chain definitions were separated into three modules.
No third-party library source was copied or vendored.

The AI designed and wrote the predicates, introductory and explanatory
comments, scope and negative-regression tests, documentation, and the
updated file-integrity table. It explicitly classified all 102 root
module named functions (8 at 15+, 46 at 5+, 48 named exceptions; test
and predicate definitions are also commented). It tested the actual
runtime attachment counts with Deal introspection, audited comment
locations for 236 named functions, 272 lambda predicates and 323
distinct source contract declarations, retained the original 118
negative controls and added four boundary/scope tests. It used the
five pinned analyzers unchanged and all 102 tests and Python
compilation passed. The gate exited 0 (raw counts 1/0/0/0/1; zero
actionable findings). No new suppression or dependency was added.

The AI selected these implementation and organizational changes without
the owner specifying each individual boundary or predicate. New
input checks can reject malformed calls earlier than the prior native
code; valid interaction behavior was checked in real offscreen Qt5
widgets. No validator calls the OS clipboard to verify a result, or
claims GUI mutations are pure. The additional checks may add runtime
overhead. Not every one of the 280 new attachments has an independently
failing witness; representative new controls and the original full
negative-control audit are evidence, not proof of logical independence
or all possible native behaviors. The owner reported a successful
cycle 9 computer10 offscreen and Wayland run, but cycle 10 has not
yet been tested on computer10's live desktop or computer5's Python
3.15/Qt6 setup. No independent human review or formal proof is claimed.

## README screenshot revision (2026-12-27)

The owner supplied a screenshot of the running Scratchpad application as
`scratchpad.png.gz` and requested that it appear in the README. The AI
decompressed the supplied file, verified it was a valid 2127 × 1032 RGB
PNG, visually inspected a scaled preview and stored the original PNG bytes
without cropping, retouching or generation at `assets/scratchpad.png`.
The AI chose placement below the introductory paragraphs, wrote descriptive
alternative text, and updated the text-header audit description because the
PNG is a binary asset. The original compressed upload is not included.
No application source, contracts, tests or analyzer configuration changed.

The owner also supplied a computer10 transcript showing a fast-forward to
cycle 10 (0951301), zero actionable findings in all five analyzers (one
approved Qt naming finding each in Pylint and Flake8), and all 102 offscreen
tests passing in 3.563 seconds. This is owner-reported verification for the
parent revision, not an independent AI test of the physical desktop.
The screenshot revision changes only documentation and the image.

## Windows port revision (2026-12-27)

The owner requested a Windows port. The AI chose Windows 11 x64 and
CPython 3.13 with a pinned PyQt6 6.12.2 / Qt6 6.12.1 / SIP 13.13.1 /
QScintilla 2.14.1 wheel environment rather than fork the editor. The
same tabbed application, raw Scintilla widget, Deal 4.24.6, keyboard
allowlist, 414 runtime contracts and source-scope exemptions remain.
The AI added a Windows-only newline representation comparison to the
clipboard write adapter and a backend-guarded fallback for documented
Win32 keypad virtual-key values (VK_NUMPAD2/4/6/8). It wrote two regression
tests, extended the existing text-header audit and added Windows setup,
launch, optional PyInstaller build scripts and a Windows CI workflow.
No new production Python function or contract-count exemption was added;
every existing function retains its contracts. The AI chose pinned
wheel dependencies, an unsigned one-folder local executable build and
not to publish binary artifacts before Windows verification and review
of redistribution license obligations. The user did not specify these
implementation details.

Verification by the AI: installed the exact pinned Qt6 runtime wheels
on Linux CPython 3.13.5 (PyQt6 6.12.2, Qt runtime 6.12.1, Qt compiled
version 6.12.0, QScintilla 2.14.1, SIP 13.13.1 and Deal 4.24.6).
All 104 tests passed offscreen in 4.522 seconds with this stack and in
4.495 seconds with the existing Debian PyQt5 stack. The complete
five-analyzer gate exited 0: raw counts 1, 0, 0, 0, 1 with the same
two approved Qt naming exceptions and zero actionable findings.
The AI resolved/downloaded every pinned Windows x64 wheel for CPython
3.13, including the Windows-specific PE and Win32 builder dependencies.
The equivalent PyInstaller 6.22.3 one-folder Linux build completed and
the offscreen executable stayed running until intentionally terminated
after eight seconds. This was an ELF executable, not a Windows PE
executable. The first build attempt identified a spec-relative data
path issue; the commands were corrected and the build repeated
successfully. The AI checked workflow syntax and pinned the two actions
to verified upstream commit identifiers. The workflow is configured to
test Windows offscreen, exercise the native clipboard, build and start
the unsigned exe; no native Windows run has been completed by the AI.
The local batch scripts and physical Windows keyboard, IME, clipboard
interoperation, high-DPI behavior, code signing and portability to
other Windows architectures require actual Windows testing. The
existing Linux screenshot is retained and is not a screenshot of Windows.

Upstream references consulted:
- [Windows virtual key definitions](https://learn.microsoft.com/en-us/windows/win32/inputdev/virtual-key-codes).
- [PyQt6](https://pypi.org/project/PyQt6/6.12.2/),
  [Qt6](https://pypi.org/project/PyQt6-Qt6/6.12.1/),
  [SIP](https://pypi.org/project/PyQt6-sip/13.13.1/) and
  [QScintilla](https://pypi.org/project/PyQt6-QScintilla/2.14.1/)
  package and wheel metadata.
- [PyInstaller usage](https://pyinstaller.org/en/stable/usage.html)
  and [Windows hosted runners](https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job).

## Windows workflow checkout follow-up (2026-12-27)

Windows runner job 160969622523 (workflow run 52059689962) started on
Windows Server 2025 but failed at checkout, before installing Python
or testing any application code: the runner's git fetch returned exit
128 and could not find the remote event commit ref. The AI changed
the checkout input to the event's explicitly named branch ref and
added a logged `git rev-parse HEAD` for traceability. Branch-ref
checkout tests the revision resolved at checkout, which can be newer
than the triggering event if the branch advances concurrently. No
application source, tests, contracts or requirements were changed.
Native Windows results remain pending.

## Windows workflow Git object-format follow-up (2026-12-27)

Retry run 52059827931 (job 160970081166) resolved the branch ref but
Git reported `mismatched algorithms: client sha1; server sha256`.
The AI added a pre-checkout step that sets `GIT_DEFAULT_HASH` from
the event identifier's length (64 hex digits for SHA-256, 40 for
SHA-1), according to the [Git documentation](https://git-scm.com/docs/git).
It now requires the actual checked-out revision to equal the event
SHA before any tests, avoiding inadvertent tests of a concurrently
advanced branch. The change is solely workflow infrastructure; both
native Windows attempts failed before any Python tests. Local test
and contract counts are unchanged.

## Windows verification succeeded (2026-12-27)

The AI retrieved and examined the native Windows Server 2025 x64
[workflow run 52060019191](https://github.com/AndersH3/scratchpad/actions/runs/52060019191),
job 160970670727. The Git object-format correction worked: the runner
printed identical checked-out and expected event commit IDs
`1f093c7f22b3b3010f24e897d14c87328d330fed0d445cfc12985f35a4284810`. The log confirms successful
installation of the exact pinned runtime wheels and no broken pip
requirements. The full offscreen suite reported 104 tests in 2.833
seconds; the native Windows clipboard suite reported 15 tests in
4.262 seconds. Both steps passed. The optional build script installed
the pinned PyInstaller 6.22.3 and builder dependencies and produced
`dist-windows/Scratchpad/Scratchpad.exe`; the native startup process
remained alive for ten seconds and the workflow completed successfully.
The binary was built on a disposable runner and was not uploaded,
signed or tested on a second Windows machine. The AI updated the
documentation and integrity table to reflect this result without
changing application code, dependencies, tests, or workflow. Actual
Windows 11 desktop interaction, physical keypad/AltGr, IME and
high-DPI behavior still require human verification. The README image
remains the owner-supplied Linux screenshot.

## Cycle 11: individual contract declarations (2026-12-28)

The owner pointed out that trivial functions such as
`Scratchpad._build_toolbar` appeared to carry fewer than five Deal
contracts. The AI inspected the actual installed Deal introspection
results and found that the earlier seven runtime checks were concealed
behind one chain annotation. To make the minimum independently
inspectable, the AI expanded all 35 grouped annotations into direct
individual, purpose-commented Deal decorators, reversing the source
ordering where required to preserve runtime order. Shared predicate
tables retain their original validator bodies and are now accessible
under public typed table names. No tautological or extra contracts
were added to increase the count.

The AI separated the native clipboard and editor classes and palette
conversion into `scratchpad_editor.py` to keep both application modules
manageable. The tabbed window and toolbar remain in `scratchpad.py`.
The existing historical import paths for the relocated callables
remain available; their Python defining module changes. The stable
logging namespace remains `scratchpad`. Four obsolete lifecycle
forwarders and the unused chain export were removed. The original
contract-disclosure and Gemini provenance sections remain intact
apart from clarifying their historical scope.

Verification: direct source and runtime counts agree at 414
attachments across 54 concrete functions (eight 15+ functions and
46 5+ functions); 44 special exemptions remain individually named.
The 53 non-closure functions have the same 409 ordered runtime
contract types, messages, effect markers and exception declarations
as before; the page-local closure's five contracts are unchanged.
All typed native predicate-table values and original application
bodies were compared by AST (ignoring the relocated logger reference
and decorator syntax). The eight pure policy functions and helpers
and original 118 negative-witness tests remain byte-identical.
Three tests were added, and both Linux offscreen Qt5 and Qt6 test
suites passed all 107 tests. Python compilation and a short Qt6
entry-point smoke check succeeded. The five-analyzer gate exited 0
with raw counts 1/0/0/0/1 (Pylint, Prospector, BasedPyright, Ruff,
Flake8), zero actionable findings. The same two previously approved
Qt naming findings now identify the exact relocated callback; no
additional exception or suppression was added. This source inspection
does not prove logical independence of all predicates or complete
native desktop correctness. Native Windows and Wayland were not
retested for this revision. See CONTRACTS.md and STATIC_ANALYSIS.md.

## Cycle 12: zero executable-function exemptions (2026-12-28)

Starting revision: `b7b81395efc05ac78168b2befe13bcafb10c5e9e9fe4e105897b04211ea3f2b8`.

Anders Hellström requested that the previous 44 named exemptions be
removed, and explicitly confirmed that the new contract audit covers
all executable named production and development functions, while
type-only protocol signatures must become declarations and tests and
anonymous predicate specifications remain outside that audit. ChatGPT
designed and implemented this revision, using the installed Deal API,
Python AST and standard library types/iterators, the repository's
existing Qt/Scintilla adapters and the existing analyzer tools.

The AI removed three executable forwarding functions and two local
predicate helpers, moved nine type-only signatures to .pyi declarations,
and added direct contracts to the 30 remaining executable functions
previously listed as exempt. It extracted reusable value types and
geometry specifications and the analyzer report parser into separate
modules. The real installed Deal runtime attaches 685 individual
contracts to 84 concrete functions (14 at 15+, 70 at 5+), with zero
exemptions. The original 414 attachments and original 118 negative
controls remain. There are seven new tests, including a stub-body audit
and six direct specification/report/native tests. Every new contract
and named function or predicate specification is commented.

The final Linux offscreen unittest suite passed all 114 tests on
Python 3.13.5, Qt 5.15.15/PyQt5 5.15.11, QScintilla 2.14.1, and
on Qt 6.12.0/PyQt6 6.12.2, QScintilla 2.14.1, with Deal 4.24.6.
The five-analyzer gate retained raw counts 1/0/0/0/1 and zero actionable
findings. That includes only the previously approved Qt callback
naming exceptions; no rule suppression was added. Compiler and stub
checks passed. Native Windows behavior was not independently retested
during this revision. Deal does not enforce nested validators recursively;
only representative newly added predicates have negative witnesses.
The checks do not constitute a formal proof or exhaustive validation of
every new declaration. The project owner remains responsible for review
and for approving releases.

## Cycle 13: fifteen-contract migration (2026-12-28)

Starting revision: `dadbefdfeee25acdef2c9c70eee07761cffb731b93cb23ce5647d802faa9181b`.

ChatGPT designed, implemented, tested and documented these edits using
the installed Deal, Qt, QScintilla, Python standard library and pinned
analyzers. Anders Hellström specified the contract target and the
clarified handling of irreducible shortfalls. The earlier Google Gemini
origin and attribution remain unchanged.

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

The five-analyzer gate retains raw counts 1/0/0/0/1 and zero actionable
findings. The only two approved findings remain Qt's required callback
name. No new dependency, analyzer suppression or license change was
introduced. The added specification comments, inventory, checks and
refactoring are AI-authored. No independent human review or formal
verification has been performed.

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

ChatGPT authored this cycle's refactoring, specifications, tests, source
comments, documentation and manifest using Python, Deal, native Qt and
QScintilla, standard-library modules and the existing GitHub connector.
Anders Hellström specified and directed the work; the original Google
Gemini provenance is unchanged. No independent human audit of this
revision or formal verification is claimed.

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

OpenAI ChatGPT (GPT-6.2) authored the cycle-15 refactoring, tests,
inventory, documentation and verification commands at Anders Hellström's
direction. This record distinguishes AI-executed local checks from the
owner's reported computer10 checks. No independent human source or
contract audit is claimed. Original Gemini provenance remains unchanged.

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

OpenAI ChatGPT (GPT-6.2) authored the cycle-16 implementation,
tests, documentation and source/integrity audits in response to Anders
Hellström's continuing instructions and verification report. Clipboard
and gate helper API migrations are AI-made design decisions, not
separately human-audited changes. Original Gemini provenance remains
unchanged.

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

OpenAI ChatGPT (GPT-6.2) authored the feature implementation, native
screenshot capture, automated tests, inventory and documentation at
Anders Hellström's direction. The mouse-only policy, nonblank unique
title validation, no-confirmation clearing and three-row layout are
AI implementation decisions consistent with the existing mouse-operated
scratchpad. The computer10 verification relates to the parent commit;
the 140-test and analyzer reports above are AI-executed local checks.
No human source or contract audit is claimed. Original Gemini
provenance is unchanged.

## Owner-supplied README screenshot (2026-12-29)

At Anders Hellström's request, OpenAI ChatGPT (GPT-6.2) replaced the
cycle-17 offscreen screenshot with the owner's uploaded
`scratchpad3.png.gz`. The gzip stream was validated and decompressed
to `assets/scratchpad.png`; its PNG bytes were preserved without
cropping, retouching, or image generation. The image is 2120 × 1000
pixels and shows the twenty buttons and a single blank tab in the
running application. The README's alternative text and this disclosure
were updated to reflect that provenance. The previous screenshot and
historical cycle-17 disclosure remain in Git history.

Parent: `83c0328cd1302d0dca6bbbbf86d269af902fbdc36805fc4b61c6d7c608cc5afd`.

The original compressed upload was 86,336 bytes, with SHA-256
`d5699eb4bc409c7d5eed2bdaf9c544f3c562eaaad11287708fa29264e78a3821`
and MD5 `4a715862fbb7af3f7096880cf6398462`. The compressed file is
not included in the repository; the exact decompressed image is
identified in the current file-integrity table below. Only the image,
README and disclosure changed. No application source, contracts, tests
or dependencies were changed, and the software test suite was not
rerun for this documentation-only revision.

## Cycle 18: clipboard swap regression correction (2026-12-29)

Parent: `bb4693675bdee04d30b2acc686768cb5db4c637f15aef870894d87f10f18fcc8`.

Anders Hellström reported that entering "test" and clicking Swap
Clipboard twice left the document blank rather than restoring the
text. OpenAI ChatGPT (GPT-6.2) traced the cycle-17 regression to the
shared empty-write/native-clear branch. Clear Clipboard must remove
all advertised MIME formats; an ordinary empty outgoing text value
must instead be written through Qt's normal setText operation.
A platform-dependent clear may leave stale MIME data or an advertised
empty text format, which made the previous strict verification fail
and prevented the second document replacement.

The AI separated the requests with a typed ClipboardRequest: None
for read, bytes (including b"") for text write, and the literal
"clear" for native clear. The toolbar and the injected test clipboard
backend use this explicit request. The existing one-observation
verification, Windows newline equivalence, tab-origin safeguards,
normalization and nontext rejection remain. The stricter native clear
contract remains applied only to the explicit request. The ordinary
write contracts again accept exact empty read-back. No clipboard-history
cache, new runtime dependency, new shortcut or GUI layout change
was introduced. The owner-supplied screenshot remains byte-identical.

Two new regression tests failed against the previous implementation:
one models delayed native clear while keeping Qt's real text write,
read and toolbar behavior, and the other checks a native MIME
observation advertising empty text. The two-click regression now
passes for ASCII "test" and multibyte Unicode, with shortcuts enabled
and disabled. The clear, invalid-request and empty-write witnesses
exercise the maintained contract distinction. The original 118
negative predicate controls are byte-identical.

The full native offscreen suites passed: Qt5 142 tests (11.392 s),
Qt6 142 tests (10.431 s), with the same Python 3.13.5/Qt/QScintilla
stacks as cycle 17. There are still 996 direct Deal attachments over
64 named executable production and development functions; 59 meet
the 15-contract target, and five shortfalls remain. Clipboard transfer
retains 21 direct attachments. No original contract count was reduced.
The new regression reproduced the symptom under a simulated delayed
clear, not the owner's actual Wayland compositor. Real desktop and
native Windows behavior still need confirmation, and clipboard
exchanges remain non-atomic. The AI cannot establish recovery of text
already lost by the earlier implementation.

The final combined static analysis gate exits 0. Raw counts for
Pylint, Prospector, BasedPyright, Ruff and Flake8 were 1/0/0/0/1;
only the pre-approved Qt callback naming findings remain. Pylint
score: 9.997101449275362/10. No suppression was introduced.

## Cycle 19: two successive clipboard swap contracts (2026-12-29)

Parent: `f9513af4775f017413f655d00127c429cf7afdea885b1b18644fe7de2307a099`.

Anders Hellström supplied a successful fast-forward and launch log on
computer10 for cycle 18 and requested one or more Deal contracts
covering two successive clipboard swaps. The launch log is not a
separate user-side assertion that the earlier defect was fixed.

OpenAI ChatGPT (GPT-6.2) added an immutable SwapReceipt to the
existing production transaction. The receipt records actual document
bytes before and after, original clipboard bytes, and the single
native outgoing clipboard write observation. The new evidence module
separates the byte-level specifications from the native dispatcher.
The previous Boolean return contract is replaced by a receipt-or-None
contract, and the GUI dispatcher maps receipt presence back to the
existing Boolean API. There is no change to buttons, shortcuts or
clipboard normalization. Stale outgoing snapshots and reentrant edits
to the original tab during clipboard access now cause the replacement
to abort. A clipboard write may already have occurred on failure.

Six success-receipt postconditions verify result shape, successful
write verification, textual MIME evidence, original selected bytes,
the exact normalized outgoing clipboard content (Windows CRLF
transport equivalence only), and exact document content with all
unselected bytes retained. One precondition requires an explicit
replacement interval, including (0, 0) for an empty whole tab. The
replaced Boolean postcondition accounts for the net addition of six:
swap has 27 direct contracts (16 preconditions, 11 postconditions).
The project has 1002 production/development attachments on 64 named
functions; 59 reach 15+, and five shortfalls remain.

The regression helper observe_round_trip performs two actual GUI
dispatches and captures initial, first and second document/clipboard
states. Five explicit Deal postconditions require successful commands,
correct first-exchange directions, and restoration of both original
normalized values on the second exchange. Each is challenged with an
individual negative witness, including false success with lost text.
A deliberately faulty dispatcher executes only the first command and
claims success on the second; the decorated observer rejects the result.
All new production predicates have negative witnesses. Tests cover
empty values in both directions, ASCII, Unicode, embedded NUL,
whitespace normalization, both shortcut modes and same-tab reentrant
clipboard callbacks. The five test-only decorators are counted
separately from the 1002 production/development contracts, giving
1007 source-level Deal decorators in total. The original 118
negative predicate controls remain byte-identical.

The local Linux offscreen Qt5 suite passed 146 tests (9.824 s); Qt6
passed 146 tests (9.305 s), on the prior Python 3.13.5/QScintilla
stacks. Compilation and the scope/comment audits passed. No new
dependency, analyzer suppression or screenshot change was introduced.
The extra snapshots and verification add runtime overhead on large
documents. The receipts are temporary within each command; no hidden
text or cross-click history is retained. The explicit two-command
contracts run in the regression suite, while production validates
each individual exchange. The two-swap property assumes successful
commands on the same unchanged tab, no intervening clipboard change,
and the normalization policy (not restoration of trimmed whitespace).
Offscreen tests cannot establish atomic external clipboard ownership
or native Windows/Wayland behavior; no formal proof or independent
human code audit is claimed.

The final combined five-analyzer gate exits 0; raw counts remain
1/0/0/0/1 (Pylint, Prospector, BasedPyright, Ruff, Flake8), with only
the previously approved Qt callback naming exceptions and zero
actionable findings. Pylint raw score: 9.997192588433464/10.

## Cycle 20: mixed swap sequence contracts (2026-12-29)

Parent: `857742e767ce9641d41adf4bba807eabd5eb5de13026a7654bc57226c15a7487`.

Anders Hellström initially reported that Swap Selected followed by Swap
Clipboard left "test" in his tab after both operations when using
"testtset" with the final four characters selected. The expected
successive states with an initially empty clipboard are (test, tset)
and (tset, test) for tab and clipboard. OpenAI ChatGPT (GPT-6.2)
exercised the exact sequence against the unchanged cycle-19 code
using native Qt5 and Qt6 offscreen widgets; both produced the expected
states. The owner then confirmed it worked on his actual desktop,
that the clipboard contained "tset" after the first swap, and requested
a Deal contract nevertheless.

The AI added tests/test_mixed_swaps.py, which observes both real toolbar
buttons through Qt mouse events and processes GUI events before
recording the document and clipboard after each click. Five test-only
Deal postconditions verify the selection and text domain, exact first
selected replacement preserving unselected bytes, first clipboard
matching the original selected text, second tab matching that selected
text, and second clipboard matching the normalized intermediate
document. All five have individual negative witnesses, including an
incorrect final "test" document. Cases include empty/nonempty
clipboard, disconnected selections, Unicode and both shortcut modes.

A manual Wayland diagnostic probe considered during the investigation
was discarded before the commit after the owner's confirmation.
No production fix is necessary or claimed. Production continues to
validate each individual exchange without retaining cross-click text
history; the explicit two-command postconditions run in the test
suite. All production files and existing 1002 direct production/
development Deal attachments remain byte-identical. There are ten
test-only postconditions (five previous whole-swap and five new mixed
swap), 1012 source-level Deal decorators in all. The existing 64
production/development functions, 59 meeting the 15+ target and five
shortfalls are unchanged. The original 118 negative predicate controls
and screenshot are byte-identical. No dependency, license, shortcut,
UI, or analyzer suppression change is introduced.

The final complete suites passed in Qt5 (148 tests, 17.278 s) and
Qt6 (148 tests, 18.461 s) using real QScintilla widgets on the Linux
offscreen platform. Python compilation and the existing contract audit
passed. Native Windows and real Wayland clipboard ownership were not
independently tested by the AI in this cycle. The complete five-analyzer
gate exited 0; raw counts were 1/0/0/0/1 in configured analyzer order,
with only the approved Qt callback naming diagnostics and zero
actionable findings. Pylint raw score: 9.997232216994188/10.

## Cycle 21: bounded native reads and Fedora setup (2026-12-29)

Parent: `f738aa29eaf8f954810bcb6a3e4f98127fadb200f4809a73a30b0c7a4823ee4c`.
Anders Hellström confirmed the parent passed 148 tests on computer10
in 8.218 seconds, then asked OpenAI ChatGPT (GPT-6.2) for further
refactoring and contract coverage. During work he supplied a computer5
traceback showing PyQt6.Qsci absent and PyQt5 unavailable with Python
3.15/Fedora 45/SecureBlue. A mixed RPM install request also included
Debian-only package names and failed; Homebrew did not offer those
formulae. The AI verified Fedora's actual QScintilla Qt6 package
(https://packages.fedoraproject.org/pkgs/qscintilla/python3-qscintilla-qt6/)
and SecureBlue's RPM-layering guidance (https://secureblue.dev/faq).
It added the Fedora/SecureBlue installation commands and a diagnostic
that reports both binding failures. No system installation, reboot,
or modification was performed on the owner's computer; its native
desktop startup remains unverified by the AI.

The AI explored replacing the native modifier accessor with direct
dataclass and standard-library NamedTuple field access. Both trials
produced 33 BasedPyright warnings due to the incomplete Qt5 SIP
modifier wrapper stub, so it restored the original code byte-for-byte.
No new exception or analyzer suppression is introduced for that issue.
The high-level QScintilla bytes method was also investigated but is
not available on the intentionally raw base widget. Instead
Editor.contents accepts an optional half-open byte range and uses the
existing QScintilla native SCI_GETTEXTRANGE overload with an exact
writable buffer and returned byte-count verification. The buffer's
extra terminator is excluded; genuine NUL, CR/LF and UTF-8 bytes
remain intact. The overload's writable bytearray argument was exercised
on both installed native Qt bindings. No higher-level widget or
third-party dependency was added.

Ordinary Copy now reads only the selected spans. Cut still reads the
complete source since a clipboard backend may process events during
write. If the originating tab's text changes, Cut aborts deletion
instead of using stale ranges; the outgoing clipboard write may
already have occurred. The GUI, shortcut behavior, tabs and the
two clipboard swap sequence contracts are otherwise unchanged.
The seven new explained Deal preconditions cover independently
challenged valid-range properties, and the previous five output
checks are adapted to the requested extent. Editor.contents qualifies
at 15 instead of eight; 60 of 64 executable named functions now
qualify (93.75%), with four genuine shortfalls rather than five.
There are 1009 direct production/development attachments plus the ten
unchanged test-only sequence postconditions (1019 source decorators).
No production function or existing direct attachment is removed.
All original 118 negative predicate controls are byte-identical.

New regressions compare every byte span of representative empty,
Unicode and embedded-NUL/CRLF documents, observe unchanged selections
and modification state, challenge seven new preconditions and five
adapted output predicates independently, confirm selected-only native
copy reads, exercise stale same-tab Cut, and simulate both binding
imports failing. Real offscreen Qt5 passed 154 tests in 16.295 seconds;
Qt6 passed 154 tests in 10.622 seconds. Python compilation and
source/runtime contract and comment audits passed. Native Windows and
the actual computer5 Python 3.15/Fedora startup were not tested by
the AI for this revision. The new byte range API retains all old
no-argument contents() calls. It does not add user-visible editing
commands, capture cross-click history, or require new packages on
working Debian or Windows installations. The final five-analyzer
gate exited 0 (raw counts 1/0/0/0/1 in configured order, only the
approved Qt callback naming findings, zero actionable diagnostics).
Pylint raw score: 9.997299486902511/10.

## Cycle 22: startup, paste receipts and enum compatibility (2026-12-29)

Parent: `7e09eaa041618cd015b3b2f4d1d5d28e3b4f4d3807235b8c30275a33a71ee60a`.
Anders Hellström requested further refactoring and contract
coverage. OpenAI ChatGPT (GPT-6.2) authored, tested and documented
this cycle. The AI asked whether to remove the public main()
integer-return API; without an explicit approval it retained the
wrapper and command-line behavior, including the actual native Qt
exit status. The separate start_application function returns the
actual graphical application and visible window before Qt takes
control. Nineteen explained direct contracts cover the fresh process,
GUI thread, consumed arguments, visible native window, initial tab
and document, and native clipboard. The two native objects are
retained together. Isolated subprocess regressions use a synthetic
file and option, challenge every input/output predicate and verify
real nonzero Qt event-loop exits.

The AI replaced the private paste Boolean outcome with a transient
typed receipt or None; public command dispatch still returns a
Boolean. Six direct result contracts independently check the receipt
type, normalized nonempty insertion, original caret, exact
selected-span or caret-only replacement, and actual resulting caret.
The original Boolean predicate is removed (+5 net). The receipt and
reentrancy guard use before/after document bytes and native caret
observations. Changes from clipboard event processing invalidate
stale paste requests. Additional whole-document snapshots add CPU
and memory costs for paste; no persistent clipboard or edit history
is stored. Tests exercise the real native edits, Unicode and embedded
NULs, predicate witnesses, and source/selection/caret invalidation.

The AI used operator.index rather than generic coercion for exact
integer enum conversion and added a native Qt5 flag check and
no-effects policy (+2 contracts). Native enum lookup now checks
Python Enum.__members__ identity for declared members and aliases,
checks legacy integer-derived Qt5 member values, and disallows
unsupported types and dynamically added lookalike attributes (+4).
Independent witnesses and both native bindings exercise these changes.

There are 1039 direct production/development attachments (+30), ten
unchanged test-only sequence postconditions and 1049 source
decorators. 61 of 65 named executable functions meet the 15+ target
(previously 60 of 64); four explicitly identified shortfalls remain.
Their combined deficit from 15 falls from 40 to 34. The AI did not
invent restrictions to reach 15. All 118 original negative controls
and both sequence-witness files remain byte-identical. The AI resolved
intermediate typing and lint findings by refactoring the typed
launch tuple/predicates and test structure, not by adding suppressions.

The final complete serial native offscreen suites passed 162 tests
on Qt5 (17.834 seconds) and Qt6 (14.057 seconds). An earlier concurrent
Qt5 run observed seven arrow-button repeats instead of the test's
upper limit of six; the unchanged assertion passed on the serial
rerun. Startup tests passed again on both bindings after naming and
whitespace corrections. Python compilation and source/runtime
coverage and comment audits passed. The AI did not execute this
revision on native Windows, computer5 or the owner's real Wayland
desktop. The owner-supplied screenshot and software credits remain
unchanged. No external dependency or new analyzer suppression was
added.

The final combined five-analyzer gate exited 0. Raw counts in tool
order: 1/0/0/0/1, with only the two previous mandatory Qt callback
naming diagnostics and zero actionable findings. Pylint raw score:
9.997440491425646/10.

## Cycle 23: library modifier descriptor and Cut/Copy evidence (2026-12-29)

Parent: `9cb6c49812ea4eab2046f6c5dff210450fd404880ec83144d39a34c86976590f`.
Anders Hellström provided computer10's cycle 22 verification transcript:
the pull to 9cb6c49 succeeded, 162 tests passed in 9.053 seconds, the
five analyzers reported raw counts 1/0/0/0/1 and no actionable
findings, and Wayland startup returned to the shell without a reported
error. This is owner-supplied evidence, not a new AI test on that
computer. He then asked for further refactoring and contract coverage.
OpenAI ChatGPT (GPT-6.2) authored, tested and documented this revision.

The AI eliminated the small application-authored KeyEvent.modifier_flags
getter using the actual built-in property and operator.attrgetter. The
instance returns the exact original native modifier and class access
returns a read-only property, as before. A bare descriptor trial had
34 BasedPyright warnings; a type-only generic read-only descriptor
protocol accurately describes its binding behavior and removes these
warnings, without an ignore/suppression or replacement custom
runtime descriptor. Two overloaded __get__ declarations in the stub
have no executable application bodies. The five original getter
decorators and three predicates are removed with the redundant Python
function; the native modifier-domain route contract and original
witnesses remain. This is actual elimination, not an exemption or
contract count via generated functions.

The AI used Python Enum.__members__ directly for declared name/alias
resolution while retaining AttributeError for missing names and
TypeError for existing nonmembers. Two explained Deal reason
contracts constrain those separate exceptions. The integer converter's
postconditions verify underlying integers using the library int.__int__
descriptor rather than relying on overridden coercion or equality.
A third reason contract describes the explicit non-integer payload
TypeError. Independent valid and negative witnesses challenge all
three reason predicates; the actual Qt5/Qt6 modifier conversions and
alias handling remain tested. These adapters now have eight and
eleven direct contracts, respectively. The five-contract main()
integer-return compatibility API is preserved.

The AI changed private _copy_selection to return a transient native
CopyReceipt or None while preserving the Boolean public toolbar and
command outcome. Nine independent receipt checks replace the Boolean
predicate (+8 net). They describe the observed transfer, selected
extent, normalized clipboard data, whether cut evidence is present,
original selected union, remaining document bytes and resulting
caret. Ordinary Copy still reads only the selected spans. Cut now
also checks that the selected union has not changed during a
potentially reentrant clipboard write, in addition to checking the
original page and text. A contradictory verified write is rejected
before deletion, including non-text or wrong-text observations;
the permitted Windows LF/CRLF difference is retained. This changes
behavior only in these failure cases. A write may already have
happened before cancellation; an attempted transaction is not
OS-atomic. The extra full post-cut native snapshot has CPU and
memory costs, and receipts are not retained across commands.
Selected swap's existing tab/document guards are unchanged; its
selection-only reentrancy can be reviewed in a subsequent cycle.

There are 1045 direct production/development attachments (+6 net:
+8 copy/cut, +3 enum reasons, -5 eliminated getter) plus ten
unchanged test-only sequence postconditions (1055 source
decorators). All 61 previously qualifying executable functions
remain at 15+; 61 of 64 now qualify (95.3125%). The three outstanding
shortfalls are explicitly listed; deficit falls from 34 to 21.
The 118 original negative controls and both sequence-witness files
are byte-identical. New tests examine the real library descriptor,
three new exception reasons and nine receipt validators with
independent witnesses, native disconnected Unicode/NUL edits,
bounded Copy, stale Cut selection, contradictory write verification
and simulated Windows CRLF read-back. The AI did not add any
dependency, analyzer suppression, user-facing command or persistent
clipboard history.

The serial complete native offscreen Qt5 and Qt6 suites each passed
170 tests, in 12.313 and 10.234 seconds respectively. The source
comment and source/runtime contract audits passed. Native Windows
and the owner's real desktop have not been tested by the AI in
this revision. No new screenshot or software credit changes were
needed.

Python compilation and the full five-analyzer gate also passed.
The raw counts remained 1/0/0/0/1 with zero actionable findings.
Only the two previously approved Qt callback naming findings remain.
Pylint raw score: 9.997523526498266/10.

## Cycle 24: selected swap scope and shared write verification (2026-12-29)

Parent: `2416175746d8496954559d01706ee2119e9b53c7bcaa408a9bdc435858a5eb79`.
Anders Hellström supplied the computer10 cycle 23 verification
transcript: 170 tests passed in 9.059 seconds and the five
analyzers reported raw counts 1/0/0/0/1, with zero actionable
findings. This is owner-supplied evidence, not an AI test on
computer10. He requested continued refactoring and contract
coverage. OpenAI ChatGPT (GPT-6.2) authored and tested this cycle.

The AI consolidated the existing Cut/Copy clipboard acceptance
logic and the swap write acceptance into a shared pure
verified_text_write policy with 18 individually explained direct
Deal attachments. It accepts coherent exact text, explicit empty
text or formatless empty clipboard and the already permitted
Windows CRLF read-back equivalent. It rejects inconsistent MIME
flags, unverified outcomes, incorrect bytes and non-text data
before changing the document. New independent negative witnesses
exercise all decision postconditions. The existing native clipboard
transfer and transient receipt checks are retained.

The AI added a backward-compatible optional selected flag to the
private swap transaction and records actual selection evidence
in its receipt when invoked by Swap Selected. The previous
four-argument call and four-field receipt construction remain
available; the GUI dispatch still returns Boolean outcomes. The
selected ranges are frozen and the native selected union, current
tab and document are checked at the relevant clipboard boundaries.
A changed selection alone aborts the selected swap, even when the
original selection covered the entire document. Whole-tab swap
still ignores selection changes. Invalid incoming UTF-8 is
rejected before writing; contradictory outgoing write observations
are rejected before editing. Actual final caret and selection
observations are returned as transient evidence. Nine new
contracts bring swap to 36. Tests challenge each new predicate
with positive/negative witnesses, selection movement during both
clipboard phases, whole-tab independence and inconsistent data.
The extra observations do not make clipboard transactions atomic:
a clipboard write may already have happened before cancellation,
and a transient change that is reversed before an observation
cannot be detected by these snapshots.

The AI chose to preserve native_enum_member's existing generic
two-argument interface rather than introduce a batch-lookup API.
An optional expected integer is now used by the existing actual
zero-valued Qt modifier and focus constant lookups. The new
ValueError reason describes a numeric mismatch; the exact
named legacy SIP attribute type and underlying integer are
checked independently, retaining compatibility with distinct
legacy SIP object allocations and declared enum aliases. These
four new contracts bring the function from 11 to 15. No breaking
batch redesign was needed or undertaken. The AI also preserved
main's integer-return API, adding main-thread and argument-vector
preconditions and the C integer return-width postcondition.
This brings main from five to eight direct contracts.

There are 1079 direct production/development attachments (+34:
18 new shared policy, nine swap, four enum lookup, three main),
plus ten unchanged test-only sequence postconditions. All 61
previously qualifying functions still qualify; 63 of 65 now
reach 15 (96.92%). Two documented shortfalls remain (main and
enum_value, eight each). The combined deficit falls from 21
to 14. No artificial contracts were added to hide these
shortfalls. The 118 original negative controls and both sequence
witness files remain byte-identical. No dependency, analyzer
suppression, persistent clipboard history or new GUI command
was added. Additional checks can impose CPU and memory overhead.

Final serial native Linux offscreen Qt5 and Qt6 runs each passed
180 tests, in 12.913 and 14.289 seconds respectively. Source
comment and source/runtime contract audits, Python compilation
and the five-analyzer gate passed. Raw counts remain 1/0/0/0/1,
zero actionable; Pylint raw score 9.997643732327992/10.
These tests use native Qt widgets but do not verify the owner's
physical desktop or native Windows on this revision. Windows
CRLF handling was simulated. The owner-supplied screenshot and
software credits have not changed.

## Cycle 25: per-tab text zoom controls (2026-12-29)

Parent: `5cf7475e33eae7660f594e1e6d7a3f525b92729bc7f0af87ff326c3dcd663cef`.
Anders Hellström requested two new buttons (+ and -) to increase
and decrease text size in the current tab. OpenAI ChatGPT (GPT-6.2)
authored, tested and documented this feature.

The AI chose to place the two compact controls beside the existing
arrow controls on the third toolbar row. They are mouse-only, have
no Qt keyboard accelerators, do not auto-repeat, have descriptive
accessible names and tooltips, and cannot steal editor focus.
No command-key mapping was added; typed plus/minus remain ordinary
text and Ctrl+plus/minus remain blocked in either shortcut mode.
The toolbar now has 22 buttons; the two original arrow and editing
command groups are unchanged. Both new buttons remain available
with shortcuts disabled.

The AI used Scintilla's native SCI_ZOOMIN/SCI_ZOOMOUT and SCI_GETZOOM
instead of implementing a separate font-size system. Each native
page owns its zoom independently. Both tested native libraries
stop at zoom offsets -10 and +20; fresh pages start at zero.
The buttons do not change the base desktop font, and an attempt
at a native limit is a no-op. At very low offsets text can become
small; the other button remains usable to enlarge it again.
The zoom level is memory-only and is discarded with the tab.

scratchpad_zoom.change_zoom has 16 explained direct Deal attachments,
including four input checks and twelve native result checks.
The transient ZoomReceipt records the actual before/after zoom,
document metadata, and directed selection state, with no duplicate
document storage. The output checks require the expected one-step
native movement, actual read-back, stable document identity and
byte length, modification state, code page, editability, undo
policy, all anchors/carets, the main selection, selection mode
and base style size. The editor constructor gains one initial
native zoom check (17 to 18 contracts). Runtime metadata checks
are not proof of exact content preservation; native integration
tests additionally compare full Unicode/NUL text and clipboard
contents. Selection evidence costs work proportional to the number
of selections but does not copy the document itself.

The initial analyzer pass caught four actionable Pylint findings:
two module-length limits and two predicate names. The AI moved the
zoom operation into its own module, consolidated toolbar row layout
and used the existing lowercase naming pattern for standalone predicate
variables. No rule was disabled.

The seven new test methods exercise the actual mouse buttons,
font line height, focus, simultaneous selection preservation,
independent tab sizes, default size, clearing and deleting tabs,
both shortcut modes, saturation, direction validation and
positive/negative witnesses for each new result predicate.
All previously qualifying functions still qualify; 64 of 66 now
reach fifteen. There are 1096 direct production/development
contracts (+17) and ten unchanged test-only swap sequence
postconditions; the same two eight-contract shortfalls remain.
The 118 original negative controls and the two sequence test
files are unchanged. No new dependency or analyzer suppression
was introduced.

The README now uses `assets/scratchpad-zoom.png`, a 1000 by 400
pixel capture of the actual running Qt5 app in offscreen mode.
The sample text is synthetic; it is not an owner's clipboard or
document. The previous owner-supplied image is preserved
byte-for-byte at `assets/scratchpad.png`. The new image is a capture, not a mockup. No third-party native
library source or binary was added.

Both final serial native offscreen Linux test runs passed 187 tests:
Qt5 in 21.998 seconds and Qt6 in 14.869 seconds. The source comment
audit and runtime/source contract audit passed. Native Windows
and a real desktop were not tested for this cycle.

Python compilation and the complete five-analyzer gate passed.
Raw counts 1/0/0/0/1; zero actionable findings. Pylint raw score
9.997734481196193/10. The earlier incorrectly targeted BasedPyright
invocations did not select the project virtual environment; the
correctly configured targeted and final full checks were clean.

## Python 3.14 startup on Ubuntu ARM64 (2026-12-30)

Anders Hellström supplied the failing Ubuntu 26.04 ARM64 traceback.
ChatGPT reproduced the import failure on Linux x86-64 with CPython 3.14.3
and QScintilla 2.14.1 in separate Qt 5 and Qt 6 environments. The AI
moved installation of the native-modifier property to the point after
the slotted dataclass has been created and explicitly initialized the
property name. The getter returns the same native flag object. The
regression test exercises frozen field assignment and the slotted instance
layout alongside the previous alias and routing checks.

The AI also updated the Ubuntu installation instructions and dependency
error, and added a GitHub Actions matrix for Ubuntu 26.04 ARM64. Each job
checks the selected APT binding and Python minor version before running the
offscreen suite. The local verification used real native widgets and Deal
4.24.6. All 187 tests passed with CPython 3.14.3 on PyQt5 5.15.11
(Qt 5.15.18) and on PyQt6 6.12.2 (Qt 6.12.1), and with Debian's Python
3.13.5 and system PyQt5. The tests include startup, the Qt event loop and
the existing contract audit. The AI had no interactive session on computer2.

A separate exploratory run with the PyPI PyQt5 5.15.13 / Qt 5.15.19 wheel
combination reached the startup tests but crashed when reading
`QApplication.arguments()`. The same call failed outside Scratchpad in
that environment. Ubuntu 26.04 packages PyQt5 5.15.11.

## Per-user Linux installation and graphical login (2026-12-30)

Anders Hellström requested installation and automatic launch at graphical
login. ChatGPT implemented a Bash installer using Python's standard zipapp
builder, the pinned Python requirements and the distribution's native
QScintilla binding. The installed archive includes first-party source,
credits and license files. The user's copy is built on their machine.
The installer checks its imports before publishing the executable and the
two XDG desktop entries. Both menu and login launch the same command.

The AI tested both entries through GLib's desktop application launcher
in a temporary user environment with spaces and a dollar sign in its
paths. It also added an ARM64 CI test that installs twice, removes the
build checkout, runs XDG autostart under a virtual X display, identifies
the visible Scratchpad window and its executable, and checks uninstall
and filename collisions. Installation on the owner's physical computer
requires running the published installer in the owner's login account.

## Cycle 26: nine requested analyzers (2027-01-01)

Parent: `39da02d4cef36642a61b9c87b866e259f8d49ade59a6277786051a2b0b0e827e`.

Anders Hellström requested that Ruff, Prospector, Radon, Vulture,
Bandit, Pyflakes, Flake8, Pylint and BasedPyright all be run.
ChatGPT (GPT-6.2) recovered the current GitHub source, verified its
textual Git blob identities, installed the pinned development tools
in an isolated environment, and ran all nine before and after the
changes. The AI also extended the existing developer-only gate to
run all nine in subsequent checks. It chose Radon's grade C-F
boundary as complexity review findings and retained the default
Vulture confidence and Bandit severity settings. These are review
findings rather than independently confirmed defects.

The AI added three individually commented Deal postconditions and
three regression tests to support the new report parsing. Existing
production/development function coverage is unchanged: 64 of 66
functions meet 15+, two documented shortfalls remain, and 1099 direct
contracts apply, plus ten test-only sequence postconditions.
No runtime editor behavior, dependency or screenshot changed.
The AI added credits for the four additional development tools.

The original five tools retain their previous raw counts (1/0/0/0/1
in Pylint, Prospector, BasedPyright, Ruff, Flake8 order) and zero
unapproved findings. Standalone Pyflakes reports zero. Radon now
reports 14 C-grade blocks (parent 13) and none graded D-F. The added
report parsing increases one block's complexity; this is explicitly
recorded rather than hidden. Vulture reports 240 60%-confidence
candidates and Bandit seven low-severity, high-confidence warnings
with zero medium or high severity findings. The strict expanded
gate exits 1 due to these review findings. No new suppressions or
approvals were introduced. The measured results, native exit
statuses and commands are recorded in STATIC_ANALYSIS.md.

This revision was tested locally against system native Qt5 offscreen:
all 190 tests passed (9.593 seconds), and Python compilation passed.
Qt6, Windows and physical desktop sessions were not retested. The unchanged screenshot
blob identities were retained; the two image checksum rows below are
carried forward from the previous disclosure because the binary images
were not materialized in this workspace.

## Cycle 27: measured refactoring and contract coverage (2027-01-01)

Parent: `eadab07dfaccae8fbb6514f147b04499b873519dad277f27f5f721bf71c0276f`.

Anders Hellström supplied a computer10 transcript confirming the
previous nine-analyzer raw counts and requested that work continue.
ChatGPT (GPT-6.2) refactored eleven private numbered predicate
dictionaries in three modules to immutable, fixed-arity typed
tuples, retaining the original individual predicates and all 172
runtime contract attachments in those modules. The AI checked the
resolved decorator ASTs, order and messages against the parent.
This eliminated 138 Vulture declaration false positives, rather
than deleting 138 checks. The AI reused standard structural
matching, pathlib/itertools and shared test helpers to reduce
complexity. Previous witness fixtures and both clipboard sequence
regressions were retained. No runtime editor feature changed.

The AI consolidated the developer and isolated startup-test Python
subprocess launch paths into one standard-library boundary, with
an exact argv/exit/status/text receipt, explicit shell=False and a
fixed module roster. Seventeen individually commented Deal contracts
(12 preconditions, four postconditions and one effect declaration)
cover this new function. Four new tests include a negative witness
for each pre/postcondition. The new inventory is 1116 direct
production/development contracts, 65 of 67 functions at 15+, the
two previous shortfalls and ten separate test-only sequence checks.

The AI ran all nine pinned analyzers without changing settings or
adding exceptions. Radon C-F findings fall from 14 to 7 (50%),
Vulture candidates from 240 to 102 (57.5%) and Bandit warnings from
7 to 3 (57.1%). The latter reduction reflects removing duplicate
process call/import sites, not four established vulnerabilities.
The three remaining Bandit warnings are low severity; the Vulture
candidates still require review. The two preapproved Qt findings
remain visible; other older analyzers retain zero unapproved
findings. The gate still exits 1 due to review findings.
All 194 tests pass locally with native Qt5 offscreen and Python
compilation passes. The AI did not retest Windows, Qt6 or the
owner's live desktop. See STATIC_ANALYSIS.md for exact measured
details and commands. The screenshot blob identities were kept
unchanged; their integrity rows are inherited from the parent.


## Cycle 28: predicate preservation and interpreter isolation (2027-01-01)

Parent: `4a9d4925210c84cdf489dc65f2a92f1d77c3e0cd2479945d4d86e8c035a6bdb2`.

Anders Hellström supplied the independently executed computer10 cycle
27 transcript and instructed that the three remaining Bandit findings
remain unapproved. ChatGPT (GPT-6.2) performed the implementation and
local verification: convert the remaining 33 numbered predicate
dictionaries to immutable, individually typed tuple entries; compare
all 102 original predicate ASTs and 197 original decorator references,
preserving their expressions, attachment order and labels. Share the
identical delete-tab invariant without removing either attachment.

The AI simplified native key routing and report interpretation, added
two 15-contract analyzer-evidence boundaries and separated test
inventory assertions. All 1116 original production/development Deal
attachments remain, with 30 new ones for a total of 1146; 67 of 69
named functions meet the 15-contract target. The two earlier
eight-contract shortfalls are unchanged. The source-comment and
runtime-inventory assertions remain enabled.

The AI hardened the shared process boundary by selecting Python -I
for installed analyzer modules and -E for the local startup fixture.
A genuine isolated Ruff invocation with a deliberately shadowing
module and PYTHONPATH verifies the intended protection. This is
interpreter import-path hardening, not a general process sandbox.
The reproducible noncryptographic random test and all three existing
low-severity Bandit findings remain. No extra approvals or suppressions
were introduced.

All nine pinned analyzers were run with unchanged scope and rules on
49 files. Radon C-F findings declined from seven to three (57.1%) and
Vulture from 102 to zero; Bandit remains at three (0% reduction). All
other analyzers retain zero unapproved findings. The combined gate
continues to exit one. All 197 tests passed under native Qt5 offscreen
and compilation passed. Windows, native Qt6 and a live graphical
desktop were not retested. The two binary screenshot rows below are
inherited unchanged from the parent, not rehashed.

## Cycle 29: shared clipboard evidence and target validation (2027-01-01)

Parent: `feacbba7487a95f77472be5d640c33c8b51d02f5740f341163118851fc627c1b`.

Anders Hellström supplied a computer10 validation transcript confirming
197 passing cycle 28 tests and its six unapproved findings. ChatGPT
(GPT-6.2) implemented the cycle 29 refactor, tests and documentation.
The AI separates acquisition/mutation from observation of one native
clipboard MIME object and shares immutable target validation after
both potentially reentrant clipboard operations. The AI chose to reuse
the canonical interval union and contracted byte extraction for the
outgoing source check; this introduces additional pure validation
work, not extra native edits. The original 1146 Deal decorator ASTs
and order remain unchanged. The new observation boundaries add 21 and
16 direct checks respectively; shared semantics are not claimed to be
independent new properties. There are 1183 production/development
attachments, 69 of 71 named functions at 15+, and two unchanged
eight-contract shortfalls.

All nine pinned analyzers ran on the existing 49-file scope with
unchanged rules, thresholds and approvals. Radon C-F decreases from
three to one (66.7%); Bandit remains at three low-severity high-confidence
unapproved findings (0% reduction); the gate exits one. The other seven
tools have zero unapproved findings. The AI retained rather than hid
the noncryptographic seeded test and shell-free process warnings.
No new security improvement is claimed. All 199 unit tests and Python
compilation passed in native Qt5 offscreen; Windows, native Qt6 and
live desktop behavior were not retested. The binary screenshot rows
below are inherited unchanged from the parent, not rehashed.

## Cycle 30: indexed report errors and frozen interval cases (2027-01-01)

Parent: `74db2a9ad9297f955101988d7081346e49872e689f0e6e20b9059ef3a16b0a1e`.

Anders Hellström provided the computer10 cycle 29 validation archive:
199 tests passed and all nine analyzer results matched. ChatGPT
(GPT-6.2) implemented the cycle 30 parser, data fixture, regressions
and disclosure. A common ordered record validator returns the first
malformed record and, if applicable, the first malformed key's ordinal
without exposing source data. The AI chose to append the coordinates
to the original container-error message prefixes; successful identity,
exception type and accepted input shapes are unchanged. All 1183
existing decorators were compared by AST and preserved. The one new
function has 15 direct contracts; 70 of 72 named functions now reach
the target (1198 direct attachments). The two earlier shortfalls are
unchanged. All new input/output predicates have direct false witnesses.

The AI froze the historical 300 seed-231 interval cases in a JSON data
fixture and checked their exact values and order against the prior
generator. The original 2177 interval pairs and 19 empty cases remain;
all original per-case assertions and operations have identical ASTs.
The AI additionally tests all 1089 ordered single-interval endpoint
pairs on the same 32-byte document. This removes runtime dependence
on a pseudorandom generator for the historical regression, improving
repeatability and systematic coverage, not cryptographic security.

All nine pinned analyzers retain their rules, 49 Python-file scope,
thresholds and prior naming approvals. Radon findings decline from one
to zero (100%); Bandit from three to two (33.3%). The remaining B404
and B603 developer subprocess findings are low severity and high
confidence and remain unapproved. No security vulnerability is claimed
fixed; the gate still exits one. All 202 tests and Python compilation
passed in native Qt5 offscreen; native Qt6, Windows and a live desktop
were not retested. The two binary screenshot rows below are carried
forward unchanged from the parent disclosure.

## Cycle 31: bounded analyzer execution (2027-01-01)

Parent: `347f3ecb8b17588f32578a0079d413e7a086d390806d39fcda921d4bccff790d`.

Anders Hellström supplied computer10's cycle 30 validation archive.
All 202 tests passed and the two unapproved Bandit findings were
independently reproduced. ChatGPT (GPT-6.2) implemented and tested
an unconditional check of the existing trusted developer-module
roster and chose a 600-second timeout for each configured analyzer.
A timeout is logged as failed execution with partial stdout/stderr
evidence retained as reprs, and the gate continues with later tools
without interpreting incomplete reports. This timeout does not provide
a process-tree containment guarantee. The module guard supplements
rather than replaces the existing Deal precondition.

All 1198 original direct decorator ASTs and their ordering remain
identical, as do the 202 existing test-method ASTs. The existing
execution-failure method was moved into a focused test class to keep
the tests organized. Three additional tests exercise the unwrapped
launcher, a real child timeout and failure continuation of the gate.
All 205 tests, 28 focused quality/process tests, and Python compilation
passed. The 70 of 72 target coverage and both eight-contract shortfalls
remain unchanged.

All nine tools run with the same versions, analyzed Python paths,
rule selections and thresholds. Pylint and Flake8 each retain one
owner-approved Qt callback naming finding. Bandit retains B404 and
B603 unapproved, so the combined gate still exits 1. The aggregate
unapproved finding count is unchanged: the requested 50% reduction
was not achieved. The AI did not replace necessary subprocess calls
with a scanner-invisible mechanism, suppress checks or seek a new
approval merely to achieve the numeric target. No security vulnerability
is claimed eliminated. Native Qt6, Windows and live desktop behavior
were not retested; the two binary screenshot rows below are unchanged.

## Cycle 32: zoom reset and always-on-top controls (2027-01-02)

Parent: `d5a871f48b431e29d5897f0acbc40914b4625031e0c23d3c5fe782c8c851083c`.

Anders Hellström requested a 0 button to reset zoom and an always-on-top
toggle, and supplied computer10's cycle 31 validation archive. All
205 tests passed there and the nine analyzer results matched. ChatGPT
(GPT-6.2) implemented mouse-only control buttons for active-tab
Scintilla zoom reset and the whole-window Qt WindowStaysOnTopHint.
The AI chose to start the window unpinned each session; neither the
zoom nor the topmost state is persisted. The existing visible window's
state, geometry and local editor focus are retained or requested on
native flag change; actual stacking and activation depend on the
window manager. Offscreen Qt did not reactivate a recreated platform
window, but the remembered focus remains the active editor. The
visible label and checked state reflect the actual requested Qt flag.

The AI separated the Scratchpad class into scratchpad_window.py to
keep native window, toolbar and dispatch separate from startup and
compatibility exports. The historical scratchpad.__all__ list is
unchanged, including the Scratchpad alias; its defining module and
the contract inventory's qualified names are new. All 1198 prior
direct decorator ASTs and their relative ordering are preserved.
The zoom step predicate is restricted to step mode and an independent
reset postcondition requires zero; 24 direct attachments are added:
20 on the topmost method, two constructor postconditions and two zoom
contracts. 71 of 73 functions meet the target, with 1222 attachments
and two unchanged eight-contract shortfalls.

The AI added eight feature tests and one real Bandit report-equivalence
test; all 214 unit tests and compilation passed on native Qt5 offscreen.
The inventory test now expects 24 buttons and the zoom receipt
regression retains all old witnesses, with a new reset-specific test.
The 51-file analysis scope includes both new Python paths and every
previous path. Bandit's progress bar at more than 50 files was observed
contaminating the JSON stream. Quiet JSON mode disables informational
progress, not checks or JSON result fields, as verified with a real
clean/finding-bearing equivalence test. No rules, thresholds, exclusions
or approvals changed. The same two low-severity/high-confidence
Bandit warnings remain unapproved, so the gate exits 1 and the required
50% reduction was not achieved. Native Qt6, Windows and actual desktop
stacking and activation were not retested. The AI captured a new
920-by-400 Qt5 offscreen screenshot from the actual widget with sample
text; both earlier screenshot assets are retained.

## Cycle 33: exact Bandit report evidence (2027-01-02)

Parent: `08357c0949f9e9b4f474818851a5453bd317cca46c8736bd8050d4c0cf1f3bcb`.

Computer10 independently reproduced the 214 passing cycle 32 tests.
ChatGPT (GPT-6.2) chose to strengthen the developer-only report boundary
rather than work around the remaining generic subprocess findings.
The Bandit report must identify exactly the requested source files,
including after native relative-path normalization, and its actual
severity and confidence observations must agree independently with
each file's metric vector. The file vectors must sum to the aggregate,
errors must be absent, and skipped tests and nosec counts must be zero.
A contradictory report is rejected rather than undercounted. An
absolute interpreter path is required before subprocess creation;
the existing shell-free, isolated invocation and timeout are preserved.

Two new functions contribute 33 direct contracts (17 and 16).
All 1222 parent direct decorator ASTs, their order, and all 214
parent test-method ASTs are retained. There are 1255 direct contracts,
73 of 75 production/development functions meet 15+, and both prior
eight-contract shortfalls remain explicitly recorded. Eight report
regressions include a deliberately substituted filename with the same
total scope count, independent severity and confidence discrepancies,
and direct negative witnesses for the new postconditions. An additional
process regression checks the relative interpreter guard. All 223 tests
passed on Qt5 offscreen in 13.937 seconds and compilation passed.
The cycle's initial analyzer run detected a new dictionary-iteration
style issue in the added test fixture, which was corrected in the
source rather than suppressed. The raw report is retained separately.
No native Qt6, Windows or live desktop testing was performed. No
security vulnerability is claimed eliminated; the generic subprocess
warnings remain unapproved.

## Cycle 34: independent Radon source inventory (2027-01-02)

Parent: `f2f9a21694283e765da0d4294cdb0885a9ed440bbe5b1861bed9687d60e3d19d`.

Computer10 reproduced the prior 223 passing tests and nine analyzer
counts. ChatGPT (GPT-6.2) identified that the legacy Radon count parser
could accept an incomplete report. The AI chose to compare the pinned
Radon CLI's outer function, class and method records against an
independent AST inventory of the actual requested Python files,
requiring exact normalized file identity, declaration category, name,
line and column. All six numerical rank intervals are checked.
The former C-F review threshold and nested-record counting remain
unchanged; the verifier neither recalculates complexities nor proves
analysis of files without outer declaration blocks.

Three new functions add 49 direct contracts (15, 17 and 17). All 1255
parent decorator ASTs and their order, plus all 223 parent test-method
ASTs, remain unchanged. The current 1304 direct attachments cover
78 executable named production/development functions, of which 76
meet 15+. The two previously recorded shortfalls have not been padded.
Nine tests challenge real CLI evidence, omission and substitution,
every exact grade boundary, and selected individual postconditions.
All 232 unit tests passed in the final Qt5 offscreen run in 38.558
seconds; compilation passed. Native Qt6, Windows and actual desktop
behavior were not retested. The two generic unapproved Bandit warnings
remain; no change to analyzer commands, source scope exclusions,
rules, review thresholds or diagnostic approvals was made. The required
50% reduction in findings was not achieved.

## Cycle 35: Pylint and BasedPyright category evidence (2027-01-02)

Parent: `46d71de15c3bd9325f7535094ba3b716c274e108aadb972ca2e39dff6843b7db`.

Computer10 independently reproduced all 232 passing cycle 34 tests
and the nine analyzer counts. ChatGPT (GPT-6.2) identified an
inconsistency accepted by the prior aggregate-only summary check:
the diagnostic array could contain the approved Pylint convention
diagnostic, while the summary instead claimed one error and zero
conventions. With native exit 16, cycle 34 passed that mocked report.
Cycle 35 independently reconciles the entire category vector for
Pylint and BasedPyright, rejecting unknown categories and mismatches
even when the total is unchanged. The original diagnostic order,
individual summary fields, and file/module tally are retained in a
typed receipt. The previous minimum-scope rather than exact-scope
policy is unchanged; the tally does not prove individual file identity.

One new function adds 16 direct contracts. All 1304 parent decorator
ASTs and all 232 parent test-method ASTs remain unchanged. The new
total is 1320 direct attachments, with 77 of 79 functions at 15+.
The same two eight-contract shortfalls are unresolved. Seven new
regression tests check both schemas, mismatched vectors, malformed
categories/counts, preserved scope semantics, the former false-pass
case and false receipt witnesses. The complete Qt5 offscreen test
run passed 239 tests in 39.629 seconds; compilation passed. A separate
negative-control comparison demonstrates that the same mocked raw
report passes the parent and fails this revision. No native Qt6,
Windows or live desktop retest was performed. No analyzer command,
rule, source exclusion or exception approval was changed. The two
generic subprocess warnings remain unapproved and the requested
50% reduction was not achieved.

## Cycle 36: duplicate JSON member rejection (2027-01-02)

Parent: `671f9f1334f2d29b2561291ad7c0058e2c35e1fc7746ed72bddf6cc0523206c5`.

Computer10 independently reproduced cycle 35: all 239 tests passed in
24.171 seconds, with the same analyzer counts and gate exit 1.
ChatGPT (GPT-6.2) identified that Python's default JSON decoder can
erase diagnostics when member names repeat. The same mocked Pylint
report, with an error-containing messages array followed by a repeated
messages key holding the approved Qt diagnostic and native exit 16,
was accepted by the parent and rejected by this cycle. The valid
control passes both versions. The separate archived logs use identical
mocked input. The new object-pairs hook checks member cardinality before
publishing a dictionary result for every nested JSON object, and is
applied to all six structured formats. Decoded names are compared, so
escaped-equivalent names are rejected as duplicates. Source value
identity and insertion order are retained for successful objects.
The explicit body check is independent of enabled Deal contracts;
the change does not establish strict validation of every conceivable
JSON dialect or deeply nested input.

The AI added one 15-contract function and ten regression tests; all
1320 parent decorator ASTs and 239 parent test-method ASTs were
verified unchanged. The total is 1335 direct attachments, with 78
of 80 executable named functions at 15+. Twelve input/output
predicate witnesses and a separate exception-reason witness exercise
the real Deal API. All 249 tests passed in the final Qt5 offscreen run
(45.985 seconds); syntax compilation passed. No native Qt6, Windows
or live desktop retest was performed. The README corrects the older
Windows button-count wording without asserting new native validation.
All nine pinned analyzers completed. The four raw findings and two
unapproved generic subprocess warnings are unchanged; no tool
rule or approval was altered, and the 50% reduction was not achieved.
The two existing eight-contract shortfalls remain unresolved.

## Cycle 37: expanded test contracts and shell lint (2027-01-02)

Parent: `47d08bb2b9ac59b11daab7e9e7c8679b22c3043bd669c0530d6ec545dd3a95d1`.

The owner explicitly expanded the 15-direct-Deal-contract requirement
to every named Python function, including tests and test helpers, and
requested ShellCheck and bash -n for all shell scripts. Computer10
reproduced the previous 249 tests and nine raw counts. ChatGPT (GPT-6.2)
implemented recursive authored-source discovery, a strict source-level
contract inventory, three newly contracted fixture builders and one
15-contract recursive-scope test. The audit rejects exact duplicate
expressions or diagnostic labels and exits 1 for unresolved gaps.
It does not prove semantic independence. The expanded parent baseline
had 392 named functions, 78 qualified and 4684 missing to the minimum.
There are now 395 functions, 83 qualified, 312 unresolved shortfalls,
1424 direct attachments and a gap of 4654. This is incomplete compliance,
not an exemption or a claimed 50% reduction. Runtime Deal introspection
confirmed the five newly qualifying functions. All old production
attachments were retained; one source-scope contract was changed.
The other 1334 decorator ASTs are unchanged. All 249 previous tests
remain, with four test methods changing only the Deal exception import
alias. The final Qt5 offscreen suite passed 251 tests in 56.688
seconds; compilation passed.

The AI extracted the embedded Bash program in the installer test
into an independently lintable helper and added shell and declaration
lint commands. All five shell scripts pass both ShellCheck 0.12.0
and bash -n; the original informational warning is eliminated without
a suppression. The two type-only stubs are now separately checked
with all nine tools, including Vulture in full project context.
Corrected the three Ruff stub findings and one Flake8 finding. Five
Vulture declaration parameter candidates remain visible; Radon
natively omits .pyi files. The 60-file executable Python gate retains
four raw and two unapproved findings and exit 1. No analyzer rule or
approval was altered. The new strict audit and shell checks are also
invoked by the Linux CI workflow; the strict audit is expected to
fail while its backlog remains. Native Qt6, Windows and the live
Linux installer/autostart integration were not rerun in this cycle.

## Cycle 38: native swap context and regression contracts (2027-01-02)

Parent: `b423c28ad489719bbb10b50168336863e015800245df6f5e68f3ef7252315ffd`.

Computer10 independently confirmed 251 passing tests and the expanded
quality, contract, stub and shell gate results including ShellCheck
0.10.0. ChatGPT (GPT-6.2) added observable native context evidence to
each swap sequence, without changing application code. Consolidated
the two test modules' regression methods into tests/test_swap_contracts.py
and moved the actual sequence observers and shared evidence to
tests/swap_context.py, retaining all prior method names and cases.
The ten original outcome postconditions are preserved. The observer
records live tab identity, order, active index, titles, inactive text
and selection intervals, editor zoom, shortcut policy, topmost hint
and undo collection. It checks five native prerequisites and ten
snapshot output conditions. Both existing sequence observers each
add ten independent context preservation contracts. Three real
regression methods each add fifteen explicit validators of completed
witness checks. Fifty new negative controls challenge the new
postconditions; five positive native prerequisite checks run as well.
The native cases exercise a nonempty inactive page, nonzero zooms,
selection and a pinned window in both shortcut modes.

All 1350 existing production decorator ASTs and 74 preexisting test
attachments remain, with 80 new test attachments. Runtime introspection
confirms six newly qualifying functions, each with fifteen contracts.
There are 397 named functions, 89 qualifying, 308 unresolved shortfalls
and 1504 direct attachments, with a remaining gap of 4604. The gap drops
50 (1.07%), not 50%. The strict audit exits 1; no test exemption is created.
All 252 final Qt5 offscreen tests pass in 58.627 seconds, compilation
passes, all nine analyzers run on the complete 60-file Python scope,
and all five shell scripts pass ShellCheck 0.12.0 and bash -n.
The two type-declaration files are checked separately again.
Four raw executable-Python findings, including two unapproved subprocess
warnings, and the five Vulture declaration candidates remain.
The owner-approved Qt naming exceptions are unchanged. The 50% lint
reduction is not achieved. No Qt6, Windows, real compositor or live
installer verification was performed; the tests observe native Qt flags,
not actual cross-window stacking. The AI retained intermediate failures
in the compressed validation evidence and reran the final fixed tree.

## External software and research

The application relies on existing Python, Qt, PyQt, QScintilla, Scintilla,
SIP, and Deal APIs rather than reimplementing the editing engine. The
[credits](CREDITS.md) identify these projects and their licenses. No third-party
library source or binary is included in the commit. Official upstream
documentation and package information were consulted for the credits and
dependency version. No personal scratchpad contents were submitted to a
third-party service as part of this revision.

## Verification performed by the AI

- In the previous keypad revision, ran the full 59-test unittest suite using real QScintilla widgets in Qt's
  offscreen platform, Python 3.13.5, PyQt 5.15.11, Qt 5.15.15, QScintilla
  2.14.1, SIP 6.10.0, and real Deal 4.24.6.
- During that earlier revision, because Deal was not installed, the AI
  fetched the necessary unmodified Python runtime modules from the upstream
  4.24.6 release tree (Git tree
  `751c0a7ebdf8527c8231b15038e4656d2a6a75c6`), independently checked each
  downloaded file against its Git blob SHA, and used a temporary PYTHONPATH
  for testing. This dependency copy is not part of the repository. Users
  install the version pinned in requirements.txt.
- Earlier result: 59 test methods passed, including native extended QKeyEvent
  simulations and keypad routing tests for Num Lock aliases, missing flags,
  repeated events, XKB symbols/scancodes, and normal number-row input.
  Platform identification was simulated in offscreen widget tests; no
  real Wayland keyboard event from computer10 was captured.
- Deal introspection verified 130 actual contracts across eight functions,
  with at least 15 each. The tests challenged every one of 114 precondition
  or postcondition predicates with deliberately invalid inputs/results and
  verified 16 side-effect/exception declarations. The tests also include
  deterministic randomized range checks and exhaustive short normalization
  cases. See [CONTRACTS.md](CONTRACTS.md) for exact scope and exceptions.
- Cycle 2 passed 61 tests and Python compilation; cycle 3 passed 63 tests
  and compilation; cycle 4 passed 66 tests and compilation; the native
  tab feature passed 77 tests and compilation; cycle 5 passed 78 tests
  and compilation; cycle 6 passed 84 tests and compilation; cycle 7
  passed 87 tests and compilation; cycle 8 passed 93 tests and compilation;
  cycle 9 passed 98 tests and compilation; cycle 10 passed 102 tests
  and compilation.
  The current 134 contracts and 118 original
  individual negative controls were retained.
  Python compilation also passed. No formal verification, exhaustive large
  document testing, independent comprehensive security audit,
  independent legal review, or independent human code review was performed.

## Limitations and human responsibilities

The AI tested the GUI offscreen rather than on the user's physical
Wayland desktop; the user supplied successful earlier Wayland launch
logs, including the tab feature. The Windows port now has Linux offscreen Qt6 and native Windows Server
2025 verification, but a physical Windows 11 desktop, other operating
systems, complex input-method composition, real-desktop clipboard
ownership and window-manager behavior still need testing. Deal's contract checks and negative controls provide useful
evidence, not a formal proof of independence, safety or correctness; some
distinct checks can overlap logically. Runtime validation can add CPU and
memory overhead, especially on large inputs. Normal Python execution is
required for default enabled contract checks.

Clipboard exchanges are not OS-atomic, plaintext can be retained by system
clipboard managers or swap, and the program is not secure erasure software.
The existing AGPL-3.0 license remains unchanged. Human maintainers should
review safety, attribution, licensing and correctness before redistribution.
No guarantee is made that all AI-authored code is free of errors or that
copyright or licensing questions are fully resolved by this disclosure.

## File integrity

The following textual-file hashes are computed on the actual files of
this revision before the Git commit, using exact bytes. The unchanged
two prior binary screenshot rows are carried forward from the parent
disclosure; the unchanged controls screenshot is hashed from its actual bytes.
SHA-256 is the primary integrity check;
MD5 is supplied only as an additional legacy file identifier, not for
security. The base commit identifies what was revised. The disclosure cannot
include its own final hash or the enclosing commit SHA without self-reference;
Git records both independently. The existing LICENSE is unchanged and is
included for context.

| Relative path | Bytes | SHA-256 | MD5 |
|---|---:|---|---|
| `.github/workflows/ubuntu-arm64.yml` | 2345 | `197550e74a80873435cb3813859818dae30bde27b7935d1b097590b3082265b7` | `6723f40a0713a16cdaf57c4d9b592bcf` |
| `.github/workflows/windows.yml` | 3046 | `1a4833b7b8cc50a03242c6ea1d384050b409f5798fc65ab009bef43178d07f2f` | `a4954d97f32b45217d180ce827981ab5` |
| `.gitignore` | 193 | `708ba7520b3a32e3bd16196fa543be6bd610a81e7b18a615b19650c04a5f903d` | `5e7656ea36f0710a2dfa6b105beefd7e` |
| `CONTRACTS.md` | 58852 | `2bd2c83529f52cf2c3d3ca0010fe0907bb740c6ff1e70bd5f78b3982ca61fbd3` | `6d6a7a8c5fcf9a068367301afa121a41` |
| `CREDITS.md` | 7044 | `7989f586a62e35478eb06b3bfc2d69f0a047f9f0015523401af55ac702306a0a` | `ea03a6de1f2075f666b1c71a3e56ff1b` |
| `LICENSE` | 34523 | `8486a10c4393cee1c25392769ddd3b2d6c242d6ec7928e1414efff7dfb2f07ef` | `4ae09d45eac4aa08d013b5f2e01c67f6` |
| `NOTES.md` | 66572 | `0b893557b04104b2f7723c82302e2db83d9082e4c5435f440e7441805163307f` | `f66c8dd51ac1b2b2e832bf4e6800e6e7` |
| `README.md` | 44507 | `73b810b60fbe4dc0be925d5b4a10d77920040f63b66f27be8ef072c0b807c869` | `d1f6d10c3ccab085bf3328f1bdfc6d48` |
| `STATIC_ANALYSIS.md` | 132688 | `b65c242a7d4c92edf4c4a75faf4d9c5fa6926635168c6490d754d6c4f92a5d9d` | `f64acf856f8cd4744a234c69f89d0143` |
| `assets/scratchpad-controls.png` | 44373 | `ceb908823cb2d09e59becd2680ac797e70a25f437c47bd431c12b22b71e6fc82` | `5a8c5cad552f12ed837f11bdf63a7861` |
| `assets/scratchpad-zoom.png` | 35724 | `1d5b71965147f0e98c91ada42b766dd83d95b19097984968200f4a4d283573a7` | `9e7cb2145be6fd88406dd4df13b94bc4` |
| `assets/scratchpad.png` | 96113 | `acbcc351849a0adbe834f832be446e1cad24020885645c4688c2f1e8b66ee518` | `72d47f595b3c83f2e7a87183b0b0ad9e` |
| `build-windows.cmd` | 1209 | `087563211cf02c220d261d2fe698e9b644c18a550acf71db3cd11b62b7943a42` | `fd1f413a3714ed8ba07a0128e56f3c0d` |
| `check-python-stubs.sh` | 2076 | `862222a4911f488ab750546bbc7f5a6d24dee45761734b0e8b87b75e89da5a98` | `7e98b456a290d38550b6837d3d663e9b` |
| `check-shell.sh` | 984 | `99c9f98693af731c6ef519b5090339f3a2ce4c51111512b55b1e84e6210ec603` | `c526c6775381bcbd0ceebf00d0a72d55` |
| `install-linux.sh` | 4141 | `9ea3a12247cccbe2f88603522a47475d134c99dc7463982d937dd654fa913d1d` | `49a3a58de1a0e62852f3e350286a80aa` |
| `packaging/linux/io.github.AndersH3.Scratchpad.desktop` | 360 | `fd57ac2b7c86513ea6d50141e33927ca3795f40e3197f82b068eb8fb974a7502` | `44f78db9112a87caa1e206a5e1696dd7` |
| `prospector-all-files.yaml` | 167 | `7e42ccbbf4b2beafbb965e78aabfb9e4af396b1c27d1428f2227da9d8f0bad29` | `8f425a01fb4ffecdb5aeec6de833d646` |
| `prospector-native-qt.yaml` | 447 | `0d5b16cdb55e8c0a0b35b4364ec02cf9b4e14964a4c58e50ef41fc18f7da0eea` | `f4c6e8a8c47a204275bfcd94b2819b5f` |
| `requirements-dev.txt` | 434 | `5064b37e4cd4dfa889293c300ee1bbc1598fa43515ccebd0b8853f8da2c3eb09` | `afe4450615f6181e2101a643a19336ac` |
| `requirements-windows-build.txt` | 326 | `1b9454a85b6f7f19a2f11c968deabb83cf5cf836a3fcc2cfc4c5dcb1442959a6` | `34c896218f5278abb1a66f6467e5a8c7` |
| `requirements-windows.txt` | 169 | `c3c9cfc3a8e9b4fcb657a5d2df1b0435cebb79c2cb85eeec60138e778c899336` | `131f193f5c8ead36f3da4e72efae9be4` |
| `requirements.txt` | 202 | `e80ab581c54b5dc7386afc9ee65beda23b6ef798e65b84d001987fa471bb481c` | `c47e677b9ada20b74f761da59a244a63` |
| `run-windows.cmd` | 497 | `3c44de33ed02a6aacb5400ec91529c97f8c844249c4a05adf57796161fbe9f39` | `c787b3e708e373f67331c46ee50b10f4` |
| `scratchpad.py` | 6225 | `76add6d8b8c0f332f27aecff92c990f3a26d27d7d8d494bb43a243a4d7823028` | `4bc8f05ea66c006b67ba9c3deadba2a8` |
| `scratchpad_bandit.py` | 13431 | `95437d1176761b433da31481a917984504ff276bd0474dd01dca7259f85299b5` | `0ec0db0bd91af2c6ac40be6ffd4439e1` |
| `scratchpad_clipboard.py` | 18568 | `3e140177c4a80b193d4ad6fa03b7b8bb14a9fe0e88558dd24ba00e1af3b5c9ce` | `6037741d8572db670ef3d5a8b80a67dd` |
| `scratchpad_compat.py` | 476 | `8e51b4a0072fce1868bad96cbe55ad7f845806aaf9fcbe8db9b4f6e6321e73b8` | `ba40e570561b8e38bcef39f701bae2a3` |
| `scratchpad_contract_audit.py` | 7608 | `d760b65ac8376677c9f20833ce34e5389e89213b3369576848985c580eb14f71` | `2da6be150ef6d58533128120b502872b` |
| `scratchpad_contracts.py` | 387 | `23eece1839b71a1cbcd79df4bc850c6c2dee681a9c2d980693784d23cb998452` | `2d808f2b3a36f641db896f3201763984` |
| `scratchpad_contracts.pyi` | 763 | `e6628c145ffc99a232d773f1efea547056c8009492c8a25bd14c627c08b37589` | `b0398fb60ea1c6459592fb9bb98a663d` |
| `scratchpad_core.py` | 36368 | `789c81f7fbac69b9c65c0b3eed07c67b440e4ac230410db1fe07c2782e577d88` | `9170ff9c702ecd9772613b852610e10c` |
| `scratchpad_diagnostics.py` | 19346 | `cd79c6d7e841e7618483ead9c8e1dca4adff8b0f5061e22e647b6c431812753d` | `9209343936eb22be078fe1a4232983fc` |
| `scratchpad_editor.py` | 45740 | `d6b0ac3f614da986da68d1c171546605d67522a2985d9c908dbd9cc8921da77a` | `3d154e7b89fb66cfc72f41cdf1b7c347` |
| `scratchpad_editor_contracts.py` | 9036 | `5d02b5f9eb207c3a5b2e2ae9c9975901b961c7d0976157e9db59ec70e74dcfdc` | `e364c7d8d73dccd9e6b89202bc06fc1d` |
| `scratchpad_editor_invariants.py` | 17599 | `cdc2d45bdcd3312e58b7f4bbba9385e2c686620043bdbf36ca22516bf7f240f8` | `6b45930e4a8d60d0679541459146db70` |
| `scratchpad_geometry.py` | 647 | `7807da9b2e427ab5920aaf1c793a426ff7a5b3add977b57d657d1900caec37dc` | `9d5bf625a1130d228ae1d3626015cbd1` |
| `scratchpad_geometry_contracts.py` | 24200 | `80654ca150b62228b635695339d908288ebb31ab2d3cd87e764a7bdae5541cfa` | `8c2980d81194d8ff88812b78513036ed` |
| `scratchpad_json.py` | 4447 | `ced6065f0833d590a72d1c7627ca5cca810ebd6930f6d83645bd3d53acec8cf0` | `b9057f2ff4224e983adce6d80374f018` |
| `scratchpad_key_helpers.py` | 15436 | `7f168509da660069458fb5af01f797b87e2fde56f5af8ce3f3fba2e87e566f6c` | `2e5108c6cd665f2902cc2db7a158633a` |
| `scratchpad_keys.py` | 30908 | `f275d940c6ad4c129594ffe8edf6b7f033a3aec01d877eb571c945447c033d62` | `5d5b581b4d441753358da57d283b19dc` |
| `scratchpad_native_contracts.py` | 10745 | `9284519f21945ccf13b0e46e5f3717004d3c4072bfc75fdf0d2f6fc6512e6667` | `0cb90c54cb94bf4d2caac0c821eeb335` |
| `scratchpad_process.py` | 7131 | `32d0c5b802b75836ab7400ab6df31b5e73f8dc85f02b4efdd6e3f49ae4153a9a` | `6651d9433fe8e6cfbc66bdc88e331d00` |
| `scratchpad_qt.py` | 9826 | `8ec3213ec3daa91ad4b10ea5a3ef8749af3bf624ea32a344bec5cbacff0d6eb7` | `1fa503f12ec857b4f17443c726d8be16` |
| `scratchpad_quality.py` | 20596 | `e03e936282c6a6f71e36adef43db9239cc4154861d4f2c9ad64194a96a4a9d67` | `0f8fefb9b2b4f7698cd005b89355806e` |
| `scratchpad_radon.py` | 18305 | `557fe0b2a487475f927f315980508c91dce8b9cce6758aa03f3ba11b82141ebf` | `b6c4982f2e6fbfe52b76f21bc1f22f9c` |
| `scratchpad_report_values.py` | 12705 | `4ebbe18703db44c13261078a7ec676b5436396818edcf3eb2fb53b835012514e` | `c3f59063180eba61a8cc3204fa8c09d2` |
| `scratchpad_reports.py` | 26187 | `a976cbcb3c71dfeac58d8d86584ac526237e166c9fe31fe5109083f593c3bdcb` | `3af43fcd398beb2731c8f789dca84b95` |
| `scratchpad_route_contracts.py` | 8688 | `608ee6197dee3401dc33b94250ea569c433178802ecadee4bba15d6b5330511f` | `6c625f8e7b9b55c7c6d464b1a501b4c4` |
| `scratchpad_specifications.py` | 22282 | `33df7e4b638f007e93cec20e3d0c4dd05af50ebebceb46f82c60a847b32979ec` | `0813076b924c5d90c1d7fc558d6434e8` |
| `scratchpad_summary.py` | 7828 | `f79521625b73d99dca54e85d87cd47110510d413914a7990f83eaf6a406c05b4` | `2c0e02b3dfd1fdc1a7c2071be897cdaa` |
| `scratchpad_swap_evidence.py` | 10106 | `9ca2a9117953443a1838e4dea50b3e5b1eea5c5b198c2898cef46c4391123f20` | `fd950d5ad4e95921afc28cd961baf228` |
| `scratchpad_transactions.py` | 25711 | `75c95ef3dca587af9f44c61b20320a557a7e79a5c3f8cc49dfcefe16e29f7c69` | `85d0f17abd4dcbda550c5d240b53a9ec` |
| `scratchpad_types.py` | 146 | `ddf6c145d96a48cf1e42f084cec7560d0f394e531785ce6cfaf435b68034c856` | `2df14ce0d2011a8ee6e98635fedca10b` |
| `scratchpad_types.pyi` | 2551 | `6c7f9308eb00f27fdb3011fcf78e0ae407676d09df7edbbe98f724aaae28aa47` | `045bf8b63ef2c604840daf01bdc2d912` |
| `scratchpad_window.py` | 46791 | `98af72c3a12b52cd50a5a2764fea808409fc377a513f0d6819b91dd5af636c28` | `90c2dbbadb51d119e27dffea47a30c66` |
| `scratchpad_window_contracts.py` | 16801 | `4fc69a956ed037fcbfe13ab0076b3e4ef8597895dfbc9543444a0321ced3e080` | `8100476cb6f0c6f1127f4e5d959d0efd` |
| `scratchpad_window_invariants.py` | 14018 | `91c20995362d5deaa3fd40f5b539878c47d8c39a6fad1a86ddb0512723ede8a0` | `1f6fef505bd6b505b9c66d8be66da162` |
| `scratchpad_zoom.py` | 8092 | `a178cde07c71c44c4511750676e9607f2caac9f155a0f1481c0db284dc94e138` | `b2e8c5b45bf19f0596a73a785ea0b84f` |
| `setup-windows.cmd` | 1589 | `492cd6860114069461a2eb44e66b4f6d61d38c7c9c6294b51a0809e702ee37a9` | `d427b0c9b40b6535f8bf7b2a746612e1` |
| `tests/__init__.py` | 132 | `95fda5cafebd56f3ce8dda0093c8039d75408801511202416da1736843d865f9` | `ea079ec7dd835b414bcc1bac3de2e37f` |
| `tests/interval_cases.json` | 18372 | `d15c697cc3990e991fcbefbc6d61bc2f18a84d1446c578c01ac8505ed78a4b14` | `ef62e85d290211e887f60450a8439c91` |
| `tests/check-linux-autostart.sh` | 521 | `57b22c5a2b29e8c1f157f2af9919edbbdb4175aebe2eec7373008b03dd4376b7` | `2b7de8d3c57c73b45f4d78ace2bde0fb` |
| `tests/test-linux-install.sh` | 2152 | `889271a12ee8ad0fb8c53220e8fc3f4df922d9b36fb9359755399ad7dae55bb4` | `24199b7831dc19a529360ef9b1a75094` |
| `tests/test_bandit_scope.py` | 17913 | `d72eca3fbcd9c28b7b1f32f6fd3189480c59378c869151218628215bb68317f1` | `90d0fbf1109d35d0fc55baa98b490d4c` |
| `tests/test_clipboard.py` | 18216 | `386fae3cea552ececaff2aa0aa645bf209b7ae8fbd568af86a6dcfdde7d08249` | `e57a61f7daff05e1df1efa6d93facfcb` |
| `tests/test_contract_scope.py` | 20263 | `5b68ae37d610f41dc18bc7ca78ea08068e708ef95d9eda2111e56b326fd249e4` | `d16df448a89b7cc92cd8b35ef1c242fa` |
| `tests/test_contracts.py` | 34549 | `10c9988a7904bc64cb51dfceb1e9b7766fbfea3ab02b938f93e4d923a2dc6f06` | `fd2bf39321f1581874fe90f9151bf6b5` |
| `tests/test_copy_contracts.py` | 6475 | `6383a0dc89aa52c40c666e874a1d06fd200c3bde7bd56025a577ca8c847218bd` | `7c867159f13de4ed34a29cf8e9fa9605` |
| `tests/test_deletion.py` | 14422 | `176973c3c8db0af08b28c179c6c246dfdd999f45c87f7ded9d9a80fd90b3577f` | `b01aaa6665b1d4b771a5b42a05baa014` |
| `tests/test_editor_input.py` | 10776 | `1d5a194f6a745b7c8e0d87a340f003e19d827bc267b446b2c498249654f8462e` | `1d7300fad99c5466ac2a6a970d492a6f` |
| `tests/test_json_evidence.py` | 9076 | `866564984832e818ffa7a0d9e376dad71cf76554405095038bd516b3b5d71e90` | `7f9f4737aa33f40f9e5eb9ffa4f9cf02` |
| `tests/test_native_reads.py` | 5451 | `651f866f451413d106397d23640db884d8a04cf506b0a641e421be37e36628ea` | `207495beca5a53f9e3c07ec326ebe4c9` |
| `tests/test_new_contracts.py` | 25711 | `d13f150fbdf46aa813e8a9519359948ab8060a5a4edb4e591669e1249d807b50` | `7835f17c764e2e733b616315bb3bf500` |
| `tests/test_paste_contracts.py` | 5232 | `ef18c343c0455a1e30a8abdb24b66101bd06520f1f480681501ef55af250bf51` | `83cec3899e745fcdea6eae40f96dafb0` |
| `tests/test_process.py` | 10135 | `9a9ffbf9fd69783660bbeb5ca98e70cca5982007c416770993d15eceb1810515` | `07b8aa48838161a347f8e4a5bdbe69d7` |
| `tests/test_qt_compat.py` | 12669 | `077538a564f61f3ed9831b280bf67ba907066beef8ceef2a56d69cbfd93e64aa` | `4c44efbf2cf3eb37ef52f957bc6e3a91` |
| `tests/test_quality.py` | 42945 | `6cbeec8bf284c637a3d0e9a41e8aab6b73fb4a195d1a66b1193404f9b8b670db` | `d9669e5611c2ea730b6af314e5ce39da` |
| `tests/test_radon_scope.py` | 11553 | `ef6bbe8622b91b39484807cee58c417d7a63868d3354f3fa6c90e879ef09369e` | `9fc52d6e836a7230f7abdf694366468f` |
| `tests/test_scratchpad.py` | 25241 | `ec6e3e06589cc62eba30156c85ce4b5fd861cb627804f98ab21ad3482654470f` | `0479d3a303b894d3c6a24905ff1e887e` |
| `tests/test_startup.py` | 8805 | `c37cac64275a6dcf0c8fd50fe48e24e9a17bc7e4c4f9b02651e300f28348ea9e` | `59dc036ceb3b9706dfa22148b8da5282` |
| `tests/test_summary_evidence.py` | 9583 | `eeeda2f0fcd3dc6e268942d3835a8f43c76198940d4f9c47fd00f81010daad76` | `4e43451cfcf8bdfd6e41e477aea79195` |
| `tests/swap_context.py` | 21294 | `0dfb5e889352a94df35ab59658da679daba94fdfb033e1eb5055efe0daea8bdf` | `8d4de5660e1c1c0cab7904617757c0a0` |
| `tests/test_swap_contracts.py` | 32478 | `50ed32bae15ee772a2eafcebc9c4732b65181b3988225d8712234d312ad8f5c8` | `cdabec695230985d542ad78514aca99a` |
| `tests/test_swap_scope.py` | 9608 | `f6bb8803a75a749d99d7f755cf26ccea6cd4e38341b901cdf9129c64f90829f8` | `c50e719330366b2a3b8510623bcf8ee6` |
| `tests/test_tabs.py` | 21475 | `cc8b94131022cd130ada2e06f6c013ee64b967079cf26579f5702f6b2c36af5b` | `766d9865e1653a996c939757d0861f60` |
| `tests/test_topmost.py` | 6721 | `d70d2edc1b1e492ee3c440331d90a1fabf9f7fbf3144b39abcd67d140e7e7670` | `8c2263ea17cbc8860501baad1e18eb2a` |
| `tests/test_verified_write.py` | 5434 | `33ab5f1730de4c0e83a3fcf41f7aceb91d7de576a256b5ef71b9c67634252e16` | `e6b39550442b47c6c6271c47cd5a4e17` |
| `tests/test_zoom.py` | 13125 | `2229765da5964ee2c2a90d7008878ed0acea3d4acbfc1f6428a5443e7f444560` | `44788463db2f024616c0d2896e1d923b` |
| `tests/widget_fixture.py` | 7328 | `d5abd0651e9425bc786fbb6ef074c9a65c1fa514f23c093caac285dad5f9f115` | `74cceb4e074a8a8378b9249faaa6da70` |
