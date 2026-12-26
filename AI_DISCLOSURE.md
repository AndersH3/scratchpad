<!-- AI-assisted project provenance, verification history and file-integrity records. -->

# AI disclosure — Scratchpad

- Project: [AndersH3/scratchpad](https://github.com/AndersH3/scratchpad)
- Date of this revision: 2026-12-26 (UTC)
- AI system: OpenAI ChatGPT (GPT-6.2), with a Python shell, GitHub
  connector and web research tools.
- Requested and directed by: Anders Hellström (repository owner).
- Starting Git revision:
  `401bbcd66cdf079637071a77ea4e87d7f393950881a7158ce723685d5ae526e4`

## Scope and provenance

The repository began with a user-provided scratchpad ZIP. The provenance
and authorship of every line of that original material have not been
independently established. The previous standalone Python/QScintilla
implementation and subsequent toolbar/shortcut changes were developed with
AI assistance during this conversation. Earlier commits and the original
material remain in the Git history. No claim is made that the original ZIP
or all historic library code was written by AI.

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
  passed 87 tests and compilation; cycle 8 passed 93 tests and compilation.
  The current 134 contracts and 118 original
  individual negative controls were retained.
  Python compilation also passed. No formal verification, exhaustive large
  document testing, independent comprehensive security audit,
  independent legal review, or independent human code review was performed.

## Limitations and human responsibilities

The AI tested the GUI offscreen rather than on the user's physical
Wayland desktop; the user supplied successful earlier Wayland launch
logs, including the tab feature. Qt6, other operating systems, complex input-method composition,
real-desktop clipboard ownership and window-manager behavior still need
testing. Deal's contract checks and negative controls provide useful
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

The following hashes are computed on the actual files of this revision before
the Git commit, using exact bytes. SHA-256 is the primary integrity check;
MD5 is supplied only as an additional legacy file identifier, not for
security. The base commit identifies what was revised. The disclosure cannot
include its own final hash or the enclosing commit SHA without self-reference;
Git records both independently. The existing LICENSE is unchanged and is
included for context.

| Relative path | Bytes | SHA-256 | MD5 |
|---|---:|---|---|
| `.gitignore` | 149 | `e0871d6596f6759b5d8f588738abdee58ecf75fbc7191d32c71a8975074dc32f` | `c4fcf977cef1d70a55a1f945fc29a93f` |
| `CONTRACTS.md` | 13745 | `af4e20d82047f9556696ecd67c74f5e946c58eb681358db622a024976061062e` | `599363d472bd7fb12bc51a01a62bd378` |
| `CREDITS.md` | 5190 | `ee16af8bb59aa77cd6ccba0749fb273582ec9658df0770b942376e0a7d76934b` | `63c3dc27069c50a1ab49eb4688c0ba69` |
| `LICENSE` | 34523 | `8486a10c4393cee1c25392769ddd3b2d6c242d6ec7928e1414efff7dfb2f07ef` | `4ae09d45eac4aa08d013b5f2e01c67f6` |
| `NOTES.md` | 13200 | `cb8af198ad43d354fccc19d7c1e606ba9885a8ad5bd18c3c4025a5eb22941dec` | `8443225e7119791ece6c9ab3cea8f665` |
| `README.md` | 18480 | `99c99cd9e6add8d1863f80d56e84b2511b980c2bfc8f73eaf97566a10993513b` | `564358337ab92582913415bc718b25d7` |
| `STATIC_ANALYSIS.md` | 46470 | `04c5643d2a9d0a755ee5bea73fde23b01ef4d1ddc8a27b668d98114676502c1c` | `5d039e57bc72fbf483aa2c8a71af4195` |
| `prospector-all-files.yaml` | 167 | `7e42ccbbf4b2beafbb965e78aabfb9e4af396b1c27d1428f2227da9d8f0bad29` | `8f425a01fb4ffecdb5aeec6de833d646` |
| `prospector-native-qt.yaml` | 447 | `0d5b16cdb55e8c0a0b35b4364ec02cf9b4e14964a4c58e50ef41fc18f7da0eea` | `f4c6e8a8c47a204275bfcd94b2819b5f` |
| `requirements-dev.txt` | 377 | `016b216229f1e7f273e34c26f24e9063453afd1c8a6f9f3b1bf5bfcf6ea5bf72` | `c168fabb66547f4628ca58593ed47d8f` |
| `requirements.txt` | 202 | `e80ab581c54b5dc7386afc9ee65beda23b6ef798e65b84d001987fa471bb481c` | `c47e677b9ada20b74f761da59a244a63` |
| `scratchpad.py` | 28985 | `5641b10ebf20899c41e24ec9afbaf93ef9b1dc187c17f00fe6bbf2c3f33cd057` | `ea0f233a2d977539a4bad3ee17434e03` |
| `scratchpad_compat.py` | 476 | `8e51b4a0072fce1868bad96cbe55ad7f845806aaf9fcbe8db9b4f6e6321e73b8` | `ba40e570561b8e38bcef39f701bae2a3` |
| `scratchpad_contracts.py` | 2733 | `800446dd47d17e313d9d452986ad7cf1d80952a28389cbf7ef72f269207606eb` | `1589b60f9efd937bc1e1e597ce80bd4a` |
| `scratchpad_core.py` | 36724 | `9230c1ff0f7a70373473fbe794d6ab38c2653344ecb85ec5a56357be27a3a31d` | `21f5390d38b59612bd9449356087d704` |
| `scratchpad_keys.py` | 36213 | `1d6367144cdbba63b5028f311820aa0938a84d7789c626a7963e96203ca2a193` | `d76d6911d4592c3c1c6ff1b712a4b999` |
| `scratchpad_qt.py` | 2191 | `c333e870a16a466854bd185d1782c7b90b887da7d73e717d4510484bb1b480e3` | `082f996bea5101c33f0919cfe8932d12` |
| `scratchpad_quality.py` | 10870 | `4c15f2b8f5192a29797e88a93ea83ce60e3ca955ad50deed7e438ff1d7222d96` | `7e5e75936f59740de3c0a6e343c98df0` |
| `tests/__init__.py` | 132 | `95fda5cafebd56f3ce8dda0093c8039d75408801511202416da1736843d865f9` | `ea079ec7dd835b414bcc1bac3de2e37f` |
| `tests/test_clipboard.py` | 9563 | `9f6877471dbe0a93518a02f0d228cd2241dee1a266b814b4af2302b53b95aff3` | `5825d1fe1bd359925a5ed2daef45d0ec` |
| `tests/test_contracts.py` | 30730 | `c271a76411249980f010f25362a507fed633bb503c8b7704a0e46a60339ff1fc` | `e735c7ddde93e3b6cee40a3551429b86` |
| `tests/test_deletion.py` | 14493 | `5ce4204323c70ac2a9c91ad847b23e543f740848742ea46df946526a262a7de8` | `081befaa3d0ecd0205602e9c09bac010` |
| `tests/test_editor_input.py` | 10767 | `78d04aefe31541544061087c47b8171afd92649f2e5b4ec60e8a193e93bfb52f` | `b1be764441010ac1e51f4c1dc204fc07` |
| `tests/test_qt_compat.py` | 2356 | `cf723b22f8a41b84cf0b0727c1b05c0cc37fb7d8079cd2347902714504aad145` | `26a600f04656f33669b9216bad01804c` |
| `tests/test_quality.py` | 13426 | `d01a84438889bf92870d360e54c788636eb896f13f44a16cdcd93ed746d9c509` | `a3d386cb1412b41cb6ee298b98cc1026` |
| `tests/test_scratchpad.py` | 22150 | `a78c1b014886228fdcc7013cf1613b9f8490262e348e8f6eddee8863a2c82ed9` | `98d5e1cd51354277a18d4a313c800a4a` |
| `tests/test_tabs.py` | 15153 | `54889ac821e8514802f497be03ff10c9985dbb2d2bf997bad79536f53792d65c` | `0c0594633f2b899d9cdc8f0f74355e58` |
| `tests/widget_fixture.py` | 6714 | `5a1c30def81a96f036566b8e39a0fb166c8acf0c6a0533f67d1d71ffd84781e4` | `25e29a992361f7d665c15500b5e8e6d2` |
