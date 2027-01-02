<!-- Static-analysis baselines, refactoring cycles, evidence and reproduction commands. -->

# Static-analysis reductions

## Cycle 1 (historical baseline)

Date: 2026-12-26. Starting revision:
`896d4d59bbe8623afe986f3c9b42b1c2173ec89142afed61a6a408a4cae1bfc5`.

Target: reduce each analyzer's **raw finding count** by at least 50% per
cycle, while preserving behavior and all meaningful Deal contracts. Counts
include production code and tests. No rule suppressions, blanket ignores,
severity downgrades, deleted tests, excluded Python files or disabled
contracts were introduced. Prospector uses the same explicit medium
profile as the baseline, including test warnings and no blending.

| Tool | Baseline | Target maximum | Cycle 1 | Reduction |
|---|---:|---:|---:|---:|
| Pylint | 140 | 70 | 28 | 80.0% |
| Prospector | 30 | 15 | 9 | 70.0% |
| BasedPyright | 2245 | 1122 | 276 | 87.7% |
| Ruff | 19 | 9 | 0 | 100.0% |
| Flake8 | 243 | 121 | 13 | 94.7% |

BasedPyright: 42 errors and 2203 warnings initially; **0 errors and 276
warnings** after the cycle. Pylint score improved from 8.82 to 9.80/10
(0 fatal, 0 error, 1 warning, 12 refactor and 15 convention findings).
All 59 runtime tests passed, including the executable Deal audit
(130 contracts across eight functions, 114 individual predicate negative
controls and 16 effect/exception declarations). The PRE and POST fixture
tables were compared by AST to the starting revision: identical after
removing solely the typing casts from Qt flag expressions.

### Cycle 1 changes and scope

- Typed Qt interfaces, the discriminated keyboard route result, clipboard
  protocol, widget adapters, and test fixtures. Qt5 SIP stubs are the
  explicit static target; runtime binding selection still prefers a
  complete Qt6 installation and falls back to Qt5.
- Added typed predicate records so the original Deal validators have
  contextual parameter types. Kept decorator order, messages, witnesses,
  default keypad argument, and keyword result binding. Consolidated
  exact-integer checks without weakening them to accept bool/subclasses.
- Preserved the actual QTest namespace using a narrowly typed interface
  for its six static methods (Qt5's SIP stub declares instance methods);
  test fixtures still use real Qt widgets and a fresh clipboard.
- Documented legacy exported names; used Qt slots with explicit None
  return and functools.partial for button binding. No new runtime
  dependency or new user-visible editing command.
- Added comments, method descriptions, simplified set comprehensions and
  line formatting. Removed the shebang from the non-executable module:
  the documented invocation remains `python scratchpad.py`.

### Cycle 1 remaining findings

No findings are silently discarded. These are explicitly reported:

| Tool / class | Count | Explanation |
|---|---:|---|
| Pylint invalid-name | 13 | 7 Qt event overrides and 6 names matching QTest's native methods; renaming would break the interface. |
| Pylint too-many-arguments / too-many-positional-arguments | 7 | Existing keyboard-route signature, corresponding typed validator protocols, and native event simulation helper. |
| Pylint too-few-public-methods | 2 | The route-validator callable protocols intentionally specify a single operation. |
| Pylint too-many-return-statements | 1 | Central command dispatcher; explicit success/failure paths. |
| Pylint unidiomatic-typecheck | 1 | Exact integer check must reject bool and integer subclasses. |
| Pylint unused-argument | 1 | Document length is used by Deal's typing_carets contracts, not the pure calculation. |
| Pylint too-many-lines / too-many-public-methods / duplicate-code | 3 | Test-suite organization and explicit Qt compatibility exports; possible future refactoring. |
| Prospector | 9 | Seven argument-count findings plus the exact integer and contract-only parameter findings already described. |
| Flake8 N802 | 13 | The same mandatory Qt and QTest method spellings. |
| Ruff | 0 | All checked rules pass. |
| BasedPyright | 276 | 116 unknown-member, 83 unused-result, 26 unnecessary-isinstance, 23 unknown-lambda, 11 implicit-override, and 17 other warnings. Runtime contract type checks are intentional even when annotated input types are narrower. Library-stub limitations, intentionally ignored return values and remaining annotation issues need further review. |

In later cycles, distinguish genuine corrections from library interface
requirements, contract-negative controls and third-party stub limitations.
The 50% goal is an improvement target, not a reason to weaken validation,
misname Qt callbacks or hide remaining findings. Intermediate worktree results are not separate release baselines.

## Cycle 2 (historical)

Date: 2026-12-26. Starting revision:
`686d1b861d5123e4970d0ee310e60b4dfecb48f47d068c51df96d40b9936674d`.

The same 50% raw reduction target was applied independently to each tool.
No analyzer settings, rule suppressions, severity downgrades, excluded
files, or disabled contracts were introduced. The scope expanded from
five to eleven Python files (all four application modules and all seven
test-package files, including shared fixtures and package initialization).

| Tool | Cycle 1 | Target maximum | Cycle 2 | Cycle reduction |
|---|---:|---:|---:|---:|
| Pylint | 28 | 14 | 6 | 78.6% |
| Prospector | 9 | 4 | 4 | 55.6% |
| BasedPyright | 276 | 138 | 17 | 93.8% |
| Ruff | 0 | 0 | 0 | Remains zero |
| Flake8 | 13 | 6 | 1 | 92.3% |

All five targets were met. Compared with the original pre-cycle-1
baseline the reductions are 95.7%, 86.7%, 99.2%, 100%, and 99.6%,
respectively. BasedPyright still reports **zero errors** (17 warnings).
Pylint score increased from 9.80 to 9.96/10 (0 fatal, 0 error, 1 warning,
3 refactor and 2 convention findings).

### Cycle 2 changes and validation

- Install Qt's built-in event filter on the editor and its viewport.
  Consolidate keyboard, middle-mouse, context-menu and drag/drop
  interception in a single native callback. Unrelated events continue
  through Qt; no application-wide interception or new file operations.
  Middle-button double clicks are now explicitly consumed as well.
- Separate independent commands from selection-dependent actions in the
  dispatcher. Whole-document swaps no longer need to calculate a
  selection union before swapping.
- Replace repeated explicit route validator signatures with Deal's
  short-form validator API, using typed argument mappings. Preserve
  route_key's original public signature including keyword names and
  the default keypad flag, all 17 predicates and their messages/order.
- Describe the real Deal boolean-predicate decorator interface once
  in scratchpad_contracts.py. The facade returns the original installed
  Deal decorators and reuses its has/raises markers; no validator engine
  is implemented here. Application decorators retain deal.pre and
  deal.ensure spelling so Deal's Flake8 extractor still recognizes them.
  Shape predicates inspect untrusted values as objects instead of
  pretending their input types are already established.
- QtTest's actual static namespace functions have explicit callable
  bindings. Shared fixtures remove repeated button-hold and key-repeat
  setup. Split the GUI tests into controls, clipboard, deletion, and
  input/isolation test modules; all original test method names remain.
  Deliberately ignored native procedure results are explicit; successful
  clipboard/action operations and repeat-event delivery are asserted.
- All **61 tests passed** on real offscreen QScintilla widgets: 59
  existing tests and two new tests of restricted events at both native
  targets and Deal's named/default argument binding. All 130 runtime
  contracts, 114 predicate negative controls and 16 marker declarations
  remain. The baseline and new sources were also parsed with Deal's
  own static contract extractor: exact inventory, order and messages
  agree across all eight contracted functions. AST comparison confirmed
  equality of all 107 inline predicate expressions (after inverting
  the short-form argument mapping) and exact equality of the PRE and
  POST witness tables. The seven named specification-helper validators
  remain attached, and the runtime audit challenges their witnesses.

### Cycle 2 remaining findings (raw)

| Tool / class | Count | Explanation |
|---|---:|---|
| Pylint invalid-name | 1 | eventFilter is the Qt virtual callback spelling. |
| Pylint unidiomatic-typecheck | 1 | Exact integer validation must reject bool and int subclasses. |
| Pylint unused-argument | 1 | typing_carets length is required by the existing runtime contracts. |
| Pylint too-many-arguments / too-many-positional-arguments | 2 | The six-argument route_key API is retained for backward compatibility and Deal argument binding. |
| Pylint duplicate-code | 1 | Shared legacy Qt re-export names in two explicit module interfaces. |
| Prospector | 4 | The exact type, contract-only parameter and two route signature findings above. |
| Flake8 N802 | 1 | Required Qt eventFilter spelling. |
| Ruff | 0 | All checked rules pass. |
| BasedPyright | 17 | 5 unknown-member, 4 implicit-override, 3 unknown-variable, 2 unknown-argument, 2 unknown-lambda, 1 unused-parameter warning. These include external Qt/Deal stub limitations, runtime validation, and explicit override markers not available in Python 3.10's standard typing module. |

The remaining diagnostics are not all necessarily unfixable. Avoid
sacrificing the existing API, meaningful validation, or Python
compatibility merely to reach an arbitrary zero raw count. A subsequent
cycle should again report raw counts and any unavoidable interface
requirements separately.

## Cycle 3 (historical)

Date: 2026-12-26. Starting revision:
`ea4960f0b3286192d7afe2720a1cb39b20b5d681266466ea57f8038954fd8c32`.

All twelve Python files were analyzed, including the shared Qt binding and
every test module. The exact analyzer versions, settings and raw-count
method were retained. No rules were suppressed, no contracts were disabled,
and no files or tests were excluded.

| Tool | Cycle 2 | Target maximum | Cycle 3 | Reduction | Target |
|---|---:|---:|---:|---:|---|
| Pylint | 6 | 3 | 5 | 16.7% | Not met |
| Prospector | 4 | 2 | 4 | 0% | Not met |
| BasedPyright | 17 | 8 | 7 | 58.8% | Met |
| Ruff | 0 | 0 | 0 | Remains zero | Met |
| Flake8 | 1 | 0 | 1 | 0% | Not met |

Pylint score: 9.9666/10 (zero fatal/error, two convention, one warning,
two refactor findings). BasedPyright reports zero errors. Ruff passes.
The other analyzers retain nonzero exit statuses due to the raw findings.

### Changes and verification

- Share the Qt/QScintilla binding selection and common compatibility
  exports in scratchpad_qt.py; remove duplicate export declarations.
  Both historical modules retain exactly the same export-name sets and
  refer to the same Qt objects. Runtime still prefers complete Qt6.
- Mark real overrides using the standard typing override decorator (the
  typing-extensions backport on Python 3.10/3.11). Keep Qt's callback name.
- Normalize exact modifier comparisons using the existing integer value
  adapter, and make untrusted pair/tag checks explicitly type-safe. A
  malformed, unhashable route tag now fails its Deal postcondition
  instead of raising an unrelated hashing error.
- All 63 tests pass on real Qt5/QScintilla offscreen widgets, including
  two new regression tests for enum payloads and malformed route tags.
  The modifier tests also verify numeric equality against native Qt
  equality over all 32 tested modifier combinations.
- Deal's own static extractor identifies the same 130 contracts across
  eight functions, in the same order and with identical messages.
  AST checks confirm all predicate records unchanged except two
  intentional numeric modifier comparisons in accepts_text. The existing
  PRE and POST witness tables are exactly unchanged. All 114 original
  negative controls and all 16 effect/exception declarations are retained.
  Python compilation passes.

### Remaining raw findings

| Tool / class | Count | Reason |
|---|---:|---|
| Pylint invalid-name / Flake8 N802 | 1 each | Qt requires eventFilter as the virtual callback name. |
| Pylint and Prospector unidiomatic-typecheck | 1 each | Exact integer validation must reject bool and int subclasses. |
| Pylint and Prospector unused-argument | 1 each | The document length participates in typing_carets contracts. |
| Pylint and Prospector argument-count rules | 2 each | The existing six-argument route_key interface, including positional and keyword/default binding, is retained. |
| BasedPyright reportUnreachable | 2 | Pre-3.12 override backports are unreachable on the 3.13 target, but needed on supported older interpreters. |
| BasedPyright reportUnknownMemberType | 3 | Installed Deal decorator and introspection typing boundaries. |
| BasedPyright reportUnknownVariableType | 1 | Installed Deal get_contracts signature. |
| BasedPyright reportUnusedParameter | 1 | Contract-only document length. |

The 50% targets for Pylint, Prospector and Flake8 were not met. Rather
than renaming required callbacks, weakening exact validation, removing
contract information, breaking a public function signature or suppressing
diagnostics to reach a numeric target, this cycle retains and explains
the remaining findings. Future work should distinguish actionable defects
from justified interface/contract findings, while reporting raw counts.

## Cycle 4 (historical)

Date: 2026-12-26. Starting revision:
`45ee60477be475ae7642ab5c13383e88767424d265ee436874eaf3d08e6554b5`.

All thirteen Python files were analyzed with the same rule settings,
tool versions, profile, and raw-count method. No rules were suppressed,
no severity levels changed, no tests or contracts were discarded,
and no source files excluded.

| Tool | Cycle 3 | Target maximum | Cycle 4 | Reduction | Target |
|---|---:|---:|---:|---:|---|
| Pylint | 5 | 2 | 2 | 60.0% | Met |
| Prospector | 4 | 2 | 1 | 75.0% | Met |
| BasedPyright | 7 | 3 | 3 | 57.1% | Met |
| Ruff | 0 | 0 | 0 | Remains zero | Met |
| Flake8 | 1 | 0 | 1 | 0% | Not met |

Pylint score: 9.9872/10 (two convention findings, zero fatal, errors,
warnings or refactor findings); BasedPyright has zero errors. The
Flake8 naming diagnostic is retained because Qt requires that callback
name. Ruff passes. Other tools retain nonzero exit statuses.

### Refactoring and verification

- The repository owner explicitly approved two public Python helper API
  changes. Immutable KeyEvent records replace the former six separate
  route_key arguments, and typing_carets now returns a TypingPlan record
  with both a caret list and predicted final byte length. GUI semantics,
  default keypad behavior, and the existing native bindings are retained.
- The plan predicts the final document length in the same linear pass
  as its caret coordinates. The native editor checks the inserted-byte
  count after each replacement and the actual document length before
  restoring planned carets. Failure stops further planned editing or
  caret restoration and logs counts, not document contents. This is not
  rollback or an atomic transaction.
- A shared, version-guarded override import avoids duplicated compatibility
  code. The installed Deal module is checked for the required predicate
  decorator entry points using a runtime-checkable typed protocol. The
  actual Deal decorators remain in use; the presence check alone does
  not verify third-party signatures. The native flag property narrows
  incomplete Qt5 SIP attribute typing without converting the stored flags.
- All 66 tests pass on real offscreen Qt5/QScintilla widgets (63 existing
  tests, with their API call sites migrated, plus three new tests).
  Python compilation passes. New tests verify empty/boundary typing
  plans, injected native replacement failure and observed-length mismatch.
- Installed Deal's static contract extractor verifies all 130 previous
  decorators in their original relative order and with their original
  messages; four additional meaningful predicates raise the total to 134
  across the same eight functions. The original inline predicate ASTs
  match after reversing just the record-field migration. The 114
  original witness values match after unwrapping the new records and
  filling the previous default keypad flag. All 118 negative witnesses
  now pass, and all 16 original effect/exception declarations remain.
- Differential run with active Deal checks compared both revisions over
  86,016 route inputs: the union of command, arrow, navigation, edit,
  and additional B/0/2/4/6/8 key codes; all 64 combinations of Shift,
  Control, Alt, Meta, GroupSwitch and Keypad modifiers; enabled, repeat,
  and keypad classification booleans; seven payloads (empty, a, @, å,
  emoji, tab and a lone surrogate). The SHA-256 of newline-separated
  JSON route results was identical:
  `b24ead185778e71561fb22ae6e97ff685d1c6a5891a42a46d7a63656899439cb`.
  The 6,000 deterministic randomized caret cases (Random(24001), document
  lengths 0–100, insertion sizes 0–15, 0–19 arbitrary pairs canonicalized
  by union_ranges) produced identical caret-list SHA-256:
  `651a9a731bdc72d892324cf88f59edd537a8166320c33718fe81939cef413d66`.
  The new final lengths also matched independently computed byte counts.

### Remaining raw findings

| Tool / class | Count | Reason |
|---|---:|---|
| Pylint invalid-name / Flake8 N802 | 1 each | Qt requires eventFilter as the virtual callback name. |
| Pylint and Prospector unidiomatic-typecheck | 1 each | Exact integer validation rejects bool and integer subclasses. |
| BasedPyright reportUnreachable | 1 | Official override backport is required only before Python 3.12. |
| BasedPyright reportUnknownMemberType | 1 | Installed Deal introspection validate signature. |
| BasedPyright reportUnknownVariableType | 1 | Installed Deal get_contracts signature. |

All numerical targets except Flake8 were achieved without diagnostic
suppression. The remaining Flake8 finding has a required library name;
removing it by a naming exception would be a rules change rather than a
raw finding reduction.

## Native tab feature (historical)

Date: 2026-12-26. Starting revision:
`a0f707670aaf396c9b314ed8f22834586fe9701fcd8460aa8cc7ff591795fea4`.

The user requested native tab support with Create Tab and Delete Tab
at the beginning of the toolbar. This is a feature revision rather than
a findings-reduction cycle. All fourteen Python files were analyzed,
including the eleven new tab tests, with the same tools, rule settings
and profile.

| Tool | Cycle 4 | Tab feature | Change |
|---|---:|---:|---:|
| Pylint | 2 | 2 | 0 |
| Prospector | 1 | 1 | 0 |
| BasedPyright | 3 | 3 | 0 |
| Ruff | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 0 |

No new findings or analyzer errors were introduced; the two convention
findings, one Prospector finding, three BasedPyright warnings (zero errors)
and required Qt callback naming finding remain as described in cycle 4.
No suppressions or exclusions were introduced.

All 77 tests passed on the offscreen real Qt5/QScintilla binding: the
66 existing tests (the toolbar-count test updated from 15 to 17 buttons)
and eleven tab regressions. Python compilation passed. The new tests
verify focus, text/selection isolation, creation and deletion of tabs,
native widget destruction, last-tab protection, shared clipboard,
window-wide shortcut state, blocked native tab shortcuts, stale events,
fresh-window state and injected tab switches during clipboard calls.
The original 134 contracts and 118 individual negative controls remain
unchanged: scratchpad_core.py, scratchpad_keys.py, scratchpad_contracts.py
and tests/test_contracts.py are byte-identical to cycle 4 (the runtime
audit still passes). No new library dependencies were introduced.
At the time of the feature revision, only offscreen Qt5 was tested.
The user subsequently supplied computer10 output showing all 77 tests
passed in 1.763 seconds and a Wayland launch/exit with Qt mouse-grab
platform warnings. Qt6 and Python 3.10/3.11 remain untested.

## Cycle 5 (historical)

Date: 2026-12-26. Starting revision:
`78ac9e3c756b092f2c22aa904ee67dfad707da6f4bd471266809a844d89cabae`.

The baseline tree was verified against GitHub's blob IDs. The five tools
were rerun both before and after the changes, using the same versions,
fourteen Python files, rules and Prospector profile as the preceding
revision. No files, rules, warnings, contracts or tests were excluded.

| Tool | Baseline | Target maximum | Cycle 5 | Reduction | Target |
|---|---:|---:|---:|---:|---:|
| Pylint | 2 | 1 | 1 | 50.0% | met |
| Prospector | 1 | 0 | 0 | 100.0% | met |
| BasedPyright | 3 | 1 | 1 | 66.7% | met |
| Ruff | 0 | 0 | 0 | already zero | met |
| Flake8 | 1 | 0 | 1 | 0.0% | not met |

Total raw findings (not deduplicated across tools): 7 to 3, a 57.1%
reduction. Pylint score 9.9947/10, one convention finding and no other
categories. BasedPyright: zero errors, one warning. Prospector and Ruff
exit successfully; Pylint exits 16, BasedPyright and Flake8 exit 1.
No configuration changes, diagnostic suppressions or dependency changes.

### Refactoring and verification

- The exact built-in integer predicate now explicitly calls the standard
  library's operator.is_ for type identity, rather than changing the
  domain to isinstance or equality as the original style diagnostic
  suggested. This is an equivalent spelling, not a correction of an
  underlying integer-validation bug. Bulk range validation uses
  itertools.chain.from_iterable and map, retaining short-circuit all().
  Both the Pylint and Prospector type-check diagnostics disappear.
- The test audit uses structural interfaces describing the documented
  public Deal introspection API and native validator wrappers. This
  removes two unknown-type diagnostics without casting away unknown
  members or substituting a mock implementation. The audit additionally
  verifies that Deal unwraps the original callable and that the native
  postcondition wrapper declares Deal's PostContractError.
- All 78 tests passed, including all 77 existing tests and one new
  public-contract regression using an integer subclass, an IntEnum and
  an object spoofing its class through Mock(spec=int). The new test
  verifies that these values pass isinstance yet are rejected by the
  original coordinate, document-length and insertion-size contracts.
  Python compilation also passed.
- All 134 contracts across eight functions remain, including 43
  preconditions, 75 postconditions, eight effect declarations and eight
  exception declarations. Both original PRE and POST witness tables
  are AST-identical; all 118 individual original negative controls
  pass. All contracted function definitions and decorators are
  AST-identical and the only modified core definitions are the two
  shared exact-integer specification helpers.
- Differential testing of the two original/refactored helpers compared
  fourteen values (including bool, an int subclass, IntEnum, a proxy
  advertising int, and a class with overloaded metaclass equality)
  and 38,613 range collections: all 196 ordered one-pair ranges,
  all 38,416 ordered two-pair ranges, and the empty collection. Every
  boolean result agreed. This finite test is not a formal proof.
- The editor, tab/clipboard code, keyboard policy, compatibility module,
  analyzer profile and requirements are byte-identical to the baseline.

### Remaining raw findings

| Tool | Finding | Reason retained |
|---|---|---|
| Pylint | C0103 invalid-name | Qt requires Editor.eventFilter as the virtual callback name. |
| Flake8 | N802 | Same required Qt callback name. |
| BasedPyright | reportUnreachable | Python 3.13 cannot execute the official override fallback for Python 3.10/3.11. |

The Flake8 target is not achieved. Renaming the required callback
would break native event delivery, and alias tricks or exemptions
would not correct its required external API. The remaining BasedPyright
warning is intentional cross-version code; the fallback is retained
rather than imposing a dependency on newer Python. These raw findings
are reported, not suppressed. No live Wayland or Qt6 testing of cycle 5
was performed by the AI.

## Cycle 6 (historical)

Date: 2026-12-26. Starting revision:
`fb73f9ee2025281514535800ab4d70e2e44c747187909412a16cb9bc96b20313`.

The baseline tree was verified against all 25 GitHub blob IDs. The same
five analyzer versions, original rules and explicit Prospector profile
were rerun on the baseline (14 Python files) and the candidate (16,
including the new development gate and its tests). typing-extensions
4.16.0 was installed in both analysis runs; the previous raw counts
reproduced exactly.

The repository owner explicitly authorized only the two required Qt
naming exceptions for the single Editor.eventFilter method, while
requiring that the original raw counts remain visible. No analyzer
configuration, source-level suppression, severity change, or general
naming exemption was added. The development gate classifies the two
permitted diagnostics after collecting the unchanged raw output.

| Tool | Cycle 5 raw | Cycle 6 raw | Approved exceptions | Actionable | Raw reduction |
|---|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 0.0% |
| Prospector | 0 | 0 | 0 | 0 | already zero |
| BasedPyright | 1 | 0 | 0 | 0 | 100.0% |
| Ruff | 0 | 0 | 0 | 0 | already zero |
| Flake8 | 1 | 1 | 1 | 0 | 0.0% |
| **Total** | **3** | **2** | **2** | **0** | **33.3%** |

The 50% raw target is met for BasedPyright, which previously had one
warning; Ruff and Prospector remain clean. Pylint and Flake8 do not meet
the raw numeric target. Applying the approved exception retrospectively
to cycle 5 yields one actionable finding then and zero now. The Pylint
score is 9.9951/10; all fatal, error, warning and refactor counts are zero.
Pylint and Flake8 retain raw exit codes 16 and 1 respectively; the other
three analyzers exit 0. The gate separately reports the actionable result.

### Refactoring and development gate

- Feature detection replaces the numerical Python-version branch in
  scratchpad_compat.py: import the standard override, falling back only
  on ImportError to the official backport. This eliminates the
  version-specific unreachable branch diagnostic without removing old
  interpreter support. For static analysis of both branches, the optional
  development requirements pin typing-extensions 4.16.0 on all supported
  interpreters. Runtime requirements remain byte-identical (the package
  is required only on Python 3.10/3.11). No new runtime package is
  required on normal Python 3.12+ installations.
- The installed, pure-Python typing-extensions 4.16.0 package was copied
  unmodified from the environment's existing installed distribution
  into the local analysis venv after verifying the distribution RECORD
  hashes. No third-party package source is included in this repository.
- Run scratchpad_quality.py using the same environment as the pinned
  tools. It executes all five with the original rule settings, prints
  each complete raw output and exit status, and reports raw, approved
  and actionable counts. For Pylint, the exception requires the exact
  path, C0103 message ID, qualified method name and AST-derived method
  line. For Flake8, the exact path, AST-derived line and N802 callback
  diagnostic text must match. The AST lookup requires class Editor and
  the real @override spelling. At most one matching diagnostic per tool
  can count as approved; other findings and unexpected exit codes fail
  the gate. Malformed reports fail rather than masquerading as clean
  output. No application code imports the gate.
- Six new regression tests challenge the scoped exception, duplicate
  diagnostics, moved methods, malformed reports, extra diagnostics and
  analyzer failures, including execution of subsequent tools during
  simulated failure. All 84 tests pass, and Python compilation passes.
- The standard import was verified in a Python 3.13 subprocess with
  site packages disabled. Separately, removing typing.override in an
  isolated Python 3.13 subprocess allowed the actual installed official
  backport to load and verified preserved callable identity and the
  override marker. This is a simulated missing API, not an execution
  under Python 3.10 or 3.11.
- All original 134 contracts (43 preconditions, 75 postconditions,
  8 effects and 8 exceptions) and 118 original negative controls are
  retained. The production editor, core, keys, Qt binding, contract
  facade, original test modules, and runtime requirements are
  byte-identical to cycle 5. No application behavior was redesigned.

## Cycle 7 (historical): native Qt inference on computer10

Date: 2026-12-26. Starting revision:
`635ab06aa52e0905791861f0a2c2bec8ef960bb2ae2c19f3d9f081318a6964fa`.

The owner supplied computer10 results for cycle 6: all 84 tests passed
(1.784 seconds), but the original Pylint and Prospector runs reported
160 and 156 findings respectively. Most were I1101 native-extension
inference diagnostics. The owner's subsequent diagnostic run with the
explicit Qt extension allow-list reported 42 Pylint findings: 38
E1101 for native enum members and four C0103 naming findings (three
Qt module aliases and the required callback). This differs from the
local single-binding analysis environment. The new commit addresses
those findings, but the post-change results on computer10 are not yet
measured.

### Changes

- Centralize three native enum lookups in the existing Qt compatibility
  module: no modifier, no focus and strong focus. Use standard Python
  attribute lookup and type validation; the returned values are native
  Qt enum members, not substitute integers or invented flags. Missing
  or wrong-type members fail rather than silently defaulting. Use
  these members in the application, keyboard policy and tests.
- Replace redundant module alias assignments with direct imports and
  explicit public export declarations, preserving the existing Qt
  module objects and the legacy public binding names.
- The combined gate now allows Pylint to inspect the 12 named Qt
  extension modules (QtCore, QtGui, QtWidgets, Qsci, sip and QtTest for
  each of PyQt5 and PyQt6). The new Prospector profile inherits the
  original all-files profile and mirrors only that explicit allow-list.
  This permits loading installed native extensions during analysis;
  run it only with trusted dependencies. Neither general unsafe
  extension loading nor a diagnostic suppression is enabled.
- The existing original raw commands and profile remain available.
  The gate still prints unfiltered reports, raw exit codes and counts;
  the previously approved single callback naming finding per applicable
  tool is the only permitted exception.

### Local verification

All 27 starting repository files were checked against their Git blob
IDs. Using the same pinned local Python 3.13.5/PyQt5/Deal environment,
the final analysis covers 17 Python files, including the three new
native enum and re-export regression tests. The complete gate exits 0.

| Tool | Cycle 6 local raw | Cycle 7 original-settings raw | Cycle 7 native-aware raw | Approved | Actionable |
|---|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 1 | 0 |

The raw Pylint finding is C0103 and the raw Flake8 finding is N802,
both at Editor.eventFilter. The five analyzers have no local actionable
findings. There is no further local raw reduction and the 50% raw
target on computer10 cannot yet be evaluated on the new code. All
87 tests pass (6.225 seconds during parallel analysis), and compilation
passes. All eight contracted functions retain their 134 contracts and
118 original individual negative controls. The original member
references and replacement aliases represent the same native values.

An independent temporary negative-control script imported a genuine
QtCore member and queried a deliberately absent QtCore member. With
the original settings both tools reported two extension-inference
findings. With the new native-aware settings both Pylint and
Prospector reported only the absent symbol; the real no-member check
was not disabled. The probe is not part of the repository.

The new regressions verify native values and their types, valid lookup
and rejection of absent or wrong-type attributes, and identity of the
historical public Qt re-exports. Qt6 and the actual dual-binding
computer10 environment were not exercised locally. Confirm the gate
and application on computer10 before claiming the reported findings
have been eliminated there.

### Computer10 follow-up (owner-reported, 2026-12-26)

The owner supplied the terminal transcript showing a successful
fast-forward to `9b7b18075ce14791b5551d06ea390201f03f89f986862296e39d505b49eac7b9` and execution of the
combined native-aware quality gate and the full offscreen test suite.
The AI reviewed the transcript and verified the repository revision.
The transcript (not redistributed here) is 28781 bytes, SHA-256
`cefa2a7438df4fd5020eade10505d5e11f8d63e1c3ed73465f1de5d212c44ee2`, MD5
`fdcbae8a61f184a49f1bce3b8cf6e376`.

| Tool | Cycle 6 earlier raw | Cycle 7 raw | Approved | Actionable | Raw reduction |
|---|---:|---:|---:|---:|---:|
| Pylint | 160 | 1 | 1 | 0 | 99.375% |
| Prospector | 156 | 0 | 0 | 0 | 100.0% |
| BasedPyright | 0 | 0 | 0 | 0 | already zero |
| Ruff | 0 | 0 | 0 | 0 | already zero |
| Flake8 | 1 | 1 | 1 | 0 | 0.0% |
| **Total** | **317** | **2** | **2** | **0** | **99.37%** |

The intermediate Pylint diagnostic run, using the same explicit
extension allow-list as cycle 7, had 42 raw findings; the new count
of one is a 97.62% reduction relative to that intermediate run.
Both raw residual diagnostics refer to the exact approved
Editor.eventFilter override. Pylint reported a score of
9.995136186770427/10, no fatal/error/warning/refactor/info findings,
and raw exit 16. Prospector, BasedPyright and Ruff exited 0;
Flake8 retained raw exit 1. The combined gate exited 0.
All 87 tests passed in 1.779 seconds on computer10, including the
native compatibility regressions and the contract audit.

The earlier raw Pylint/Prospector runs lacked the native inspection
configuration, so their reductions reflect both the refactor and
the explicit allow-list change, not a fixed-configuration code-only
comparison. Flake8 cannot meet the numeric raw target without
eliminating its mandatory Qt API naming finding; no further
exception is introduced. The actionable count is zero for every
tool. The follow-up did not separately test a Qt6-only runtime or
a live Wayland launch, and the transcript does not identify which
binding was selected by the tests. No application code, analyzer
settings, dependency pins or tests are changed in this documentation
follow-up.

## Cycle 8 (historical): quality-gate verification hardening

Date: 2026-12-26. Starting revision:
`c3fea85befe298b4133aafd2dad3778d797bd773931bcabe6e51404f5c22ddeb`.

The repository owner requested continued refactoring targeting 50%
reduction per analyzer. Cycle 7 had already reached zero actionable
findings on both the local Qt5 environment and computer10. Further
raw-count reduction would require changing the mandatory Qt API
callback or hiding its approved diagnostics. Neither is done.

The AI verified all 29 starting repository blobs and inspected the
development gate. The old parser could accept an empty diagnostic
list even when the tool's summary was absent or reported errors;
a subprocess launch or text-decoding exception could skip later
analyzers. Cycle 8 corrects these weaknesses without changing the
analyzer commands, profile, allow-list, dependency versions, or
application code:

- Check Pylint, Prospector and BasedPyright summary counts against
  the raw diagnostic lists. Require nonnegative integer counts.
  Require Pylint's reported module count and BasedPyright's analyzed
  file count to be at least the number of requested files. This is a
  lower-bound sanity check, not proof of complete analysis; the pinned
  Prospector summary has no per-file count.
- Require Prospector's expected enabled tool names and confirm its
  effective native Qt extension allow-list matches Pylint's list.
  This detects a missing tool or profile drift. It does not suppress
  any diagnostics.
- Require JSON diagnostic records to be objects, and match Pylint's
  approved exception by category, symbol and exact diagnostic message
  in addition to the prior path, method, code and line checks.
- Extract the per-tool execution and reporting from the overall gate.
  Execution or decoding failures are reported and fail the gate;
  subsequent analyzers still run. Valid raw outputs and exit statuses
  remain visible. No rule settings are changed.
- Expand the existing gate tests from six to twelve. The six added
  tests exercise absent summaries, inconsistent totals, invalid
  file counts, insufficient analyzed scope, missing Prospector
  tools/profile drift, launch and decoding failures, and malformed
  diagnostic records. The original tests now use representative
  pinned-format report fixtures, including actual summary fields.

| Tool | Cycle 7 local raw | Cycle 8 local raw | Approved | Actionable | Raw reduction |
|---|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 0% |
| Prospector | 0 | 0 | 0 | 0 | already zero |
| BasedPyright | 0 | 0 | 0 | 0 | already zero |
| Ruff | 0 | 0 | 0 | 0 | already zero |
| Flake8 | 1 | 1 | 1 | 0 | 0% |

The 50% raw reduction target cannot be met locally for the two
remaining approved diagnostics without hiding or altering them; there
are no actionable findings left to reduce. The original analyzer
outputs are still reported. The final gate passes in the pinned local
Python 3.13.5/PyQt5 environment and Python compilation passes.
Pylint's score is 9.995335820895523/10. All 93 tests pass in
2.033 seconds during parallel verification; the 134 Deal contracts
and 118 original deliberate
negative controls are preserved. Application code and application test
modules are byte-identical to cycle 7.

The five raw analyzer outputs in the owner's earlier computer10
transcript (cycle 7, identified above) were also replayed through the
new parser with the current source scope; all returned the expected
raw and approved counts. This is a compatibility check of the stored
reports, not a fresh computer10 execution. A temporary control
confirmed the old parser accepted a deliberately inconsistent report
that the new tests reject. Qt6-only and live Wayland remain untested
in this cycle. No new analyzer or runtime dependency is required.

### Computer10 follow-up (owner-reported, 2026-12-26)

The owner supplied a terminal transcript showing a fast-forward to
`d68b43d505adf2b18e2c0cc9e13216f5c21b925806e0fee1007b3a39165b8d15`, execution of the stricter
quality gate, and a complete offscreen unittest run. The AI reviewed
the transcript and verified all 29 repository blobs at the tested
revision. The transcript (not redistributed) is 29390 bytes,
SHA-256 `a87b4eb00f39db8dc913103ebb9ada76eaf4b5ed3875bca4b3ebf36a2ba99e8f`,
MD5 `da9c80f3b3e87e8a38da6f4d36e6bf7d`.

| Tool | Cycle 7 computer10 raw | Cycle 8 computer10 raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

Pylint scored 9.995335820895523/10; the raw Pylint and Flake8
exit codes were 16 and 1 for the previously approved callback
diagnostics. The other three analyzers exited 0. The combined gate
exited 0 and all 93 tests passed in 1.765 seconds, including the
six new gate regressions. These results match the earlier local run.
There is no raw reduction from cycle 7 and all actionable counts
remain zero. The transcript does not show a fresh live Wayland launch
or identify the Qt binding used by the offscreen tests. No code,
tests, analyzer settings or dependencies are changed in this
documentation-only follow-up.

## Source documentation pass (2026-12-26)

Starting revision: `083368354182b8e07155f91b5c3a1efcd176907cd43f5c1dea6901635931d5c5`.
The owner requested explaining comments for every function, every Deal
contract and every file. The 29 starting repository blobs were verified.
The pass added purpose headers to all 28 non-license files, explicit
purpose comments to all 207 named functions, condition explanations to
all 111 predicate lambdas and individual rationales to all 134 Deal
decorators. LICENSE remains the original standard text. See the
per-file audit in CONTRACTS.md.

Comparison of ASTs without source-position attributes and of Python
token streams excluding comments, non-significant newlines and encoding
markers found no differences across all 17 Python files. No existing
docstring, expression, predicate, decorator order, test assertion,
runtime dependency, analyzer rule or profile value was modified.

The complete pinned five-analyzer gate is rerun against the annotated
source; the raw counts remain 1/0/0/0/1 with the two previously approved
Qt naming findings and zero actionable findings. All 93 tests (including
the contract inventory and 118 original individual negative controls)
and Python compilation pass locally (2.112 seconds for the test suite;
Pylint score 9.995335820895523/10; quality gate exit 0).
The comment pass is not an
attempt to lower the raw finding count. This is an offscreen Qt5 test
run, not a new computer10, Qt6-only or live Wayland verification.

### Source documentation computer10 follow-up (owner-reported, 2026-12-26)

The owner supplied a terminal transcript showing a fast-forward to
`401bbcd66cdf079637071a77ea4e87d7f393950881a7158ce723685d5ae526e4`,
the five analyzer reports and the complete offscreen test suite.
The AI reviewed the transcript and checked all 29 repository file
blobs at that revision. The transcript (not redistributed) is
30176 bytes, SHA-256 `420afbaae065b5f0f998727596cac081e7703c8e24a83c18a65b9bcff718df6f`,
MD5 `fb80638d065fda2b9318068a3b5fe7ad`.

| Tool | Raw findings | Approved | Actionable | Raw exit |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 0 | 16 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 0 | 1 |

Pylint scored 9.995335820895523/10. All 93 tests passed in
1.786 seconds on computer10. The recorded findings and individual
exit codes match the previous local results. The transcript does not
explicitly print the combined gate exit code. Replaying all five
reports through the current parser and reconstructing the gate
decision yielded 0, including recognition of the relocated callback
at line 323. This is a reconstruction, not an independent execution
on computer10. The log does not identify the selected Qt binding or
show a live Wayland launch. No code, contract, test, analyzer or
dependency changes are made in this documentation-only follow-up.

## Cycle 9: native byte/iterator refactoring and explicit contract scope (2026-12-26)

Starting revision: `fa910e7a1554862cf4762bd6d7221f4ec46b485a9b77482fa331b568cc419683`.
All 29 baseline repository blobs were verified before editing.

- Normalize byte line endings using native bytes.splitlines, preserving
  the existing per-line and boundary trimming. The independent regex
  contract oracle is retained.
- Use next with forward/reverse enumeration to find the first/last
  nonblank contract-oracle lines without materializing an index list.
- Calculate complement gaps using chain, pairwise and islice; validate
  intermediate selected-byte segments with islice and accumulated
  offsets rather than materialized lists.
- Discover all root-level Python files and all direct tests/*.py instead
  of relying on the scratchpad filename prefix. The explicit function
  inventory test also checks this scope, rejects unclassified or
  duplicate lexical names, and preserves the earlier comment requirements.

No new dependency or application feature was introduced. All 134
decorator expressions, 111 predicate lambdas, and both original negative-witness tables are AST-identical.
The explicit classification covers 85 named production functions:
eight policy functions have 15–20 contracts apiece, and 77 are named
exceptions under the previously approved scope. There are five new
regression tests; see CONTRACTS.md.

The old and new unwrapped normalization implementations agreed for
197,608 byte strings (exhaustive byte pairs in three contexts and 1,000
seeded random cases). Complement and selection extraction agreed with
the independent checks over 4,095 exhaustive selection masks of lengths
0–11. Two additional runtime Deal regressions cover every byte value
in four newline contexts, and tuple/disconnected ranges.

Illustrative local Python tracemalloc measurements on 100,000 lines or
ranges, comparing unwrapped policy bodies (not whole-app memory):

| Operation | Prior peak bytes | New peak bytes | Reduction |
|---|---:|---:|---:|
| Normalize | 19,203,650 | 14,001,250 | 27.1% |
| Complement | 8,004,528 | 6,401,304 | 20.0% |

The single-run elapsed times also decreased (0.304 to 0.232 seconds and
0.147 to 0.100 seconds respectively), but timings under tracemalloc are
not a general speed guarantee. The benchmark excludes runtime Deal
overhead and does not measure native Qt allocations.

| Tool | Raw findings | Approved | Actionable | Raw exit |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 0 | 16 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 0 | 1 |

The five-analyzer gate exited 0; Pylint scored 9.995487364620939/10.
All 98 tests passed in 2.635 seconds and compilation passed. The
18 Python files are included. No new suppression was added. The
two unchanged raw findings are the approved mandatory Qt callback
naming exceptions; actionable findings were already zero, so no
further percentage reduction is available. This was a local offscreen
Qt5 run, not a new computer10, live Wayland or Qt6-only test.
The finite tests and AST comparisons are not formal proofs.

### Cycle 9 computer10 follow-up (owner-reported, 2026-12-26)

The owner supplied a terminal transcript showing fast-forward to
`b37cd6d9`, the same five raw analyzer counts (1/0/0/0/1), zero
actionable findings, 98 tests passing in 1.883 seconds, and a normal
Wayland application launch/exit. The transcript did not explicitly
print the combined gate's exit status or verify every manual interaction.
The owner also reported that computer5 has PyQt6 for Python 3.15 but
initially lacked QScintilla for that binding; installation of the native
Fedora Qt6 binding was recommended. No successful computer5 test run
has yet been reported.

## Cycle 10: five-contract concrete boundary tier (2026-12-27)

Starting revision: `b37cd6d9d5b0faf13010aa4862a1211be370112d577180639d0249692fe370ad`. All 30 starting Git blobs
were verified before editing. The owner explicitly requested five or
more contracts on previously exempt concrete production functions and
confirmed the remaining protocol, validator/Deal machinery and
verification-tool exceptions.

The eight original 15+ policy functions, their 134 contract decorators,
original predicate dictionaries and the two negative-witness tables
were verified AST-identical to the starting revision. The new 46
concrete function boundaries have 5–9 actual attached Deal contracts
each: 280 new attachments, 414 overall. Runtime introspection checks
the callable counts independently of AST declaration counts. All 102
named root-module functions are classified (8/46/48); the comment audit
checks 236 named Python functions, 272 lambdas and 323 individual Deal
declarations across 22 Python files. Reused lifecycle declarations
account for the difference between declarations and attachments.

Uses Deal's existing chain decorator, typed short argument namespaces
and fresh lifecycle wrapper functions. The implementation also separates
keyboard helper/table, native contract, editor contract and window
contract modules, retaining the public import paths. Read-only Qt state
checks are made on live owning-thread widgets where appropriate; no
validator reads or writes clipboard payloads. No analyzer rule or
suppression was added. Input contracts can reject malformed direct calls
earlier; the native editing and keyboard policy remain unchanged for
valid calls in the tested domain.

| Tool | Raw findings | Approved | Actionable | Raw exit |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 0 | 16 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 0 | 1 |

The five-analyzer gate exited 0; Pylint scored 9.996422182468693/10.
BasedPyright analyzed 22 files. All 102 tests passed in 2.983 seconds,
and Python compilation passed. The four new tests check two real
page-local callback contract inventories, invalid native edit/command
inputs, invalid small-helper inputs and an actual native length
postcondition with an incorrect result. Original negative controls
(118 preconditions/postconditions) remain intact. Not every one of the
280 new attachments has a separate deliberately failing witness; this
is a runtime inventory plus representative boundary challenges, not
formal verification. Both remaining raw findings are the same
owner-approved Qt naming exception. Zero actionable findings remain;
no further percentage reduction from zero is possible. The new cycle
was verified locally with offscreen Qt5, not yet on computer5's
Python 3.15/Qt6 or either computer's live Wayland session.

## Reproduction

The baseline and final checks used Python 3.13.5, PyQt5 5.15.11, Qt 5.15.15,
QScintilla 2.14.1 and Deal 4.24.6, with the following tools:
Pylint 4.2.1 (astroid 4.4.2), Prospector 1.21.0, BasedPyright 1.40.3,
Ruff 0.17.8 and Flake8 7.5.0 (Deal 4.24.6, mccabe 0.7.0,
pep8-naming 0.10.0, pycodestyle 2.15.0, pyflakes 4.1.0).

Install the runtime prerequisites as described in README, then install the
optional development tools in the same virtual environment.
The original explicit profile is `prospector-all-files.yaml`. Cycle 6 additionally
pins typing-extensions 4.16.0 in the development environment. Cycle 7
uses the inherited `prospector-native-qt.yaml` in the combined gate.

For the combined quality gate (exits 0 only when all findings are either
absent or the exact approved Qt naming exceptions):

```bash
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scratchpad_quality.py
```

The following independent commands report the original raw findings;
they do not apply the approved exception.

```bash
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
files=(*.py tests/*.py)
pylint --output-format=json2 "${files[@]}"
prospector --profile prospector-all-files.yaml --no-blending --die-on-tool-error --output-format=json --show-profile "${files[@]}"
basedpyright --pythonpath "$(command -v python)" --pythonversion 3.13 --outputjson "${files[@]}"
ruff check --output-format=json "${files[@]}"
flake8 --format='%(path)s:%(row)d:%(col)d: %(code)s %(text)s' "${files[@]}"
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
```

To reproduce the native-aware raw Pylint and Prospector runs independently:

```bash
qt_modules=PyQt5.QtCore,PyQt5.QtGui,PyQt5.QtWidgets,PyQt5.Qsci,PyQt5.sip,PyQt5.QtTest,PyQt6.QtCore,PyQt6.QtGui,PyQt6.QtWidgets,PyQt6.Qsci,PyQt6.sip,PyQt6.QtTest
pylint --extension-pkg-allow-list="$qt_modules" --output-format=json2 "${files[@]}"
prospector --profile prospector-native-qt.yaml --no-blending --die-on-tool-error --output-format=json --show-profile "${files[@]}"
```

Use the same analyzer versions and scope when comparing later results;
include any newly added Python source/test files in the analysis. The
checks were performed in an offscreen Debian-style environment, not on
computer10's live Wayland desktop. The user reported the preceding keypad fix working, and provided a log
showing all 59 cycle-1 tests passed on computer10 and normal Wayland
application launch/exit. The user subsequently reported all 61 cycle-2 tests passing and a clean
Wayland launch/exit on computer10. The user then reported all 63 cycle-3
tests passing in 1.871 seconds and a clean Wayland launch/exit at 45ee6047.
The user then reported all 66 cycle-4 tests passing in 1.652 seconds
on computer10 and a clean Wayland launch/exit at a0f7076. The user then reported all 77 tab-feature tests passing in 1.763 seconds
and Wayland launch/exit on computer10 at 78ac9e3 (Qt mouse-grab warnings).
The user subsequently confirmed all 78 cycle-5 tests passing in 1.759
seconds on computer10 at fb73f9e and a Wayland launch/exit with the Qt
mouse-grab warnings. Cycle 6 was tested offscreen. Qt6 and actual Python
3.10/3.11 interpreters remain untested. The static and runtime checks are
not a formal proof or a security audit.

## Windows port regression (2026-12-27)

Parent revision: `b8eec73dbd8d361813c1eafc1219193e17013e52d4c6819398794e18389186db`.
The Windows revision added two regression test methods and retained every
existing source contract and the five analyzer configurations. In the
existing Linux Python 3.13/PyQt5 analysis environment:

| Analyzer | Parent raw | Windows port raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

The complete gate exited 0. There were 104 passing tests in both the Linux
PyQt5 and pinned PyQt6 environments (4.495 and 4.522 seconds respectively).
The two existing Qt callback naming exceptions remain visible in raw
reports. No additional suppressions were introduced. The Qt6 regression
tests are now verified offscreen on Linux; they do not constitute native
Windows or physical keyboard verification. The Windows workflow is the
separate platform validation step; no Windows result was available when
this entry was authored.

First Windows CI attempt (run 52059689962, job 160969622523) failed
before any Python/application steps: checkout could not resolve the
event commit SHA (Git exit 128). Workflow-only follow-up checks out
the branch ref and prints the actual Git revision, rather than assuming
the event SHA is resolvable. Application verification counts above
are unchanged; native Windows results remain pending.

Second Windows CI attempt (run 52059827931, job 160970081166) also
failed during checkout, now with the explicit diagnostic
`mismatched algorithms: client sha1; server sha256`. The next workflow
revision sets the runner's Git initialization hash algorithm using
the event SHA length, and checks the actual revision equals the
triggering commit before executing tests. No application checks ran
in either failed CI attempt.

Third attempt passed: [Windows verification run 52060019191](https://github.com/AndersH3/scratchpad/actions/runs/52060019191),
job 160970670727, on Windows Server 2025 x64. Checked-out and triggering
revision both equaled `1f093c7f22b3b3010f24e897d14c87328d330fed0d445cfc12985f35a4284810`.
The runtime wheel installation and pip check passed; all 104 offscreen
tests passed in 2.833 seconds and all 15 native Windows clipboard tests
passed in 4.262 seconds. The pinned PyInstaller 6.22.3 build generated
the Windows one-folder executable, and the native process stayed alive
for the ten-second smoke test. All workflow steps succeeded. This is
native runner evidence, not a physical Windows 11 keyboard or
cross-machine portability test. Five-analyzer raw results above are
Linux results; no Windows analyzer execution is claimed.

## Cycle 11: direct contract visibility (2026-12-28)

Parent: `c6102dd618678584cf5de02a69eba5646dd523e93537f77fb42cedbb3b1f05fb`.

The owner identified `Scratchpad._build_toolbar` as appearing to have
fewer than five contracts. Its seven runtime validators were attached
through one grouped Deal decorator. All 35 grouped native attachments
were expanded into individually commented decorators while retaining
the original predicate bodies, messages and evaluation order. The
native editor and clipboard class definitions moved to
`scratchpad_editor.py` and are re-exported from `scratchpad`.
The old four lifecycle decorator factories and unused chain alias were
removed. No application contract was added, removed or weakened.
The source audit now rejects grouped decorators as qualifying for either
minimum; 414 individual declaration sites equal 414 runtime attachments
on 54 covered functions. There are 44 individually named exceptions.
The original 118 negative-witness cases remain byte-identical.

The actual pinned five-analyzer gate was run over all 23 Python files.
The same narrow, owner-approved Qt callback naming exception follows
the relocated `Editor.eventFilter` definition, with its exact
AST-derived line, path, code and message. No diagnostic suppression
or broader exception was introduced.

| Analyzer | Previous raw | Cycle 11 raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

The combined gate exited 0. Compilation succeeded. The Linux offscreen
suites passed 107 tests each under Qt5 and Qt6 (10.181 and 9.923 seconds
respectively, with concurrent execution); the Qt6 entry-point process
remained running through a three-second timeout. Three additional tests
reject non-individual decorators, an incorrect toolbar layout and each
missing toolbar result control. Runtime introspection compared the
ordered contract types, messages and markers of the 53 non-closure
callables against the parent (409 equal attachments); the remaining
five-contract closure was unchanged and tested on two actual tabs.
Every precondition/postcondition message pair is unique within its
non-closure callable. This is not a formal proof of semantic independence.
The native Windows workflow and actual Windows/Wayland desktop
interaction were not rerun during local verification of this revision.

## Cycle 12: zero executable exemptions (2026-12-28)

Starting revision: `b7b81395efc05ac78168b2befe13bcafb10c5e9e9fe4e105897b04211ea3f2b8`.

The owner revoked the 44 named exemptions under the previous policy,
clarifying that test code and anonymous specification predicates are
outside the executable production/development audit. Protocol signatures
are actual type-only declarations. All 84 executable functions now
carry meaningful directly attached contracts: 14 at 15+, 70 at 5+,
685 total (271 added; 414 previous attachments retained). No lint rules
were disabled or new analyzer exceptions introduced.

The initial refactoring introduced naming, line-length and duplicate-code
diagnostics. These were corrected by using direct aliases, extracting
the shared value types and report parser, formatting the declarations
and retaining existing export layout. The final gate checks all root
and tests Python files, with stubs separately checked by Ruff and
Flake8 and consumed by BasedPyright.

| Analyzer | Cycle 11 raw | Cycle 12 raw | Actionable |
|---|---:|---:|---:|
| Pylint | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 0 |

The remaining raw diagnostics are the same approved required Qt
`Editor.eventFilter` naming findings. No reduction from zero actionable
findings is mathematically possible. The full gate exits 0. The 114
tests passed with Qt5/PyQt5 (4.493 s) and Qt6/PyQt6 (3.899 s) on Linux
offscreen using the installed real QScintilla and Deal. Source compilation
and stub-specific Ruff/Flake8 checks also passed (with the same Qt naming
diagnostic when the executable files are included). Native Windows
was not rerun in this environment for cycle 12.

## Cycle 13: fifteen-contract migration (2026-12-28)

Parent: `dadbefdfeee25acdef2c9c70eee07761cffb731b93cb23ce5647d802faa9181b`.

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

### Combined analyzer comparison

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

The approved findings are the one exact required Qt eventFilter method
name in each of Pylint and Flake8. No broad suppression or new
exception. The same pinned tool versions and gate were used. Zero
actionable findings cannot be reduced further. Scope has grown by
three root-level Python files; raw counts remain visible. The final
gate returns zero.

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

## Cycle 18: clipboard swap regression correction (2026-12-29)

Parent: `bb4693675bdee04d30b2acc686768cb5db4c637f15aef870894d87f10f18fcc8`.

Separate explicit native clearing from ordinary empty text writes.
The owner reported the second Swap Clipboard click did not restore
"test". The new tests reproduce the symptom with delayed native clear
and challenge a read-back advertising an empty text MIME format.
Both fail against the previous implementation and pass after the
correction. The complete real native offscreen test suites pass on
Qt5 (142 tests in 11.392 s) and Qt6 (142 tests in 10.431 s), with
compilation and all existing 118 negative policy controls preserved.
The 996 direct Deal attachments and five previously identified contract
shortfalls are unchanged. No new analyzer suppression or dependency
was introduced. The actual desktop compositor and native Windows
clipboard have not been retested.

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

Combined gate exit 0; Pylint raw score 9.997101449275362/10.
The only raw findings are the existing approved Qt callback naming
exceptions. No actionable findings remain.

## Cycle 19: two successive clipboard swap contracts (2026-12-29)

Parent: `f9513af4775f017413f655d00127c429cf7afdea885b1b18644fe7de2307a099`.

The owner requested explicit Deal contracts for two successive clipboard
swaps. Production swaps now return transient native exchange receipts
or None, with exact before/after byte and native write verification.
The typed receipt and independent predicate specifications are factored
into scratchpad_swap_evidence.py; the dispatcher still returns Boolean
outcomes and retains no receipt across user clicks. Five test-only
Deal postconditions observe two real dispatches and verify both
directions of each exchange, including restoration of the original
normalized values. Negative witnesses challenge each new predicate;
the test also deliberately skips the second command while claiming
success and confirms that the two-swap contract rejects it.

The two complete real native offscreen test suites pass: Qt5 146
tests in 9.824 s, Qt6 146 tests in 9.305 s. Python compilation,
runtime/source contract and comment audits passed. All 118 original
negative predicate controls are byte-identical. The new receipt checks
raise the production/development contract count to 1002 (27 on swap);
five separately counted explicit pair contracts make 1007 source
decorators in all. The five contract-count shortfalls are unchanged.
No new dependency or analyzer suppression was introduced; the two
new files are included in the all-source analyzer inventory. Native
Windows and real Wayland clipboard ownership are not verified here.

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

Combined gate exit 0; Pylint raw score 9.997192588433464/10.
Only the previously approved mandatory Qt callback naming findings
remain. No actionable analyzer findings remain.


## Cycle 20: mixed swap sequence contracts (2026-12-29)

Parent: `857742e767ce9641d41adf4bba807eabd5eb5de13026a7654bc57226c15a7487`.

The owner confirmed the selected-then-whole swap worked and requested
explicit Deal coverage. One new test file observes both native toolbar
clicks with five individually challenged postconditions. No production
code, existing contract or negative control changes. The full Qt5 suite
passed 148 tests in 17.278 s and Qt6 passed 148 tests in 18.461 s, both
offscreen on Linux. Python compilation and the production contract audit
passed. The whole-source inventory includes the new file; 1002 direct
production/development contracts and ten test-only sequence contracts
remain distinct (1012 source decorators). Five pre-existing count
shortfalls remain.

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

Combined gate exit 0; Pylint raw score 9.997232216994188/10.
Only the two previously approved mandatory Qt callback naming findings
remain. No new suppression or actionable finding was introduced.


## Cycle 21: bounded native reads and Fedora setup (2026-12-29)

Parent: `f738aa29eaf8f954810bcb6a3e4f98127fadb200f4809a73a30b0c7a4823ee4c`.

Replace whole-document Copy snapshots with bounded native Scintilla
reads, keeping the raw base widget, and guard Cut against reentrant
same-tab changes. Seven meaningful range preconditions promote
Editor.contents from eight to 15 direct Deal attachments; its five
output checks now match the requested extent. Two attempted direct
modifier-field refactors produced 33 BasedPyright warnings apiece
and were discarded without changing the original source. The
remaining four sub-15 functions are documented. Improve missing
QScintilla diagnostics and document Fedora/SecureBlue setup after
the owner reported a failed computer5 import. No dependency or
analyzer suppression is introduced.

Final local native offscreen runs: Qt5 154 tests in 16.295 s, Qt6 154
tests in 10.622 s. Python compilation and source/runtime coverage
checks passed; the 118 original negative controls and both existing
sequence-witness test files are byte-identical. The newly added
native-read regression file is included in the complete analyzer
inventory. Total production/development contract attachments 1009,
with ten separate test-only sequence attachments.

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

Combined gate exit 0; Pylint raw score 9.997299486902511/10.
Only the two previously approved mandatory Qt callback naming
findings remain. No new suppression or actionable finding.


## Cycle 22: startup, paste receipts and enum compatibility (2026-12-29)

Parent: `7e09eaa041618cd015b3b2f4d1d5d28e3b4f4d3807235b8c30275a33a71ee60a`.

Separate native startup from the library-owned event loop; keep the
existing main() integer-return wrapper. A typed native paste receipt
adds observable byte and caret postconditions and guards against a
reentrant clipboard read invalidating the original edit. Strengthen
enum conversion and member lookup using standard-library APIs. The
full inventory includes both new regression modules. There are 1039
direct production/development and ten separate test-only contracts.
No new dependency or analyzer suppression is introduced.

The complete serial Linux offscreen runs passed 162 tests on Qt5
(17.834 s) and 162 on Qt6 (14.057 s). An earlier concurrent run
failed one existing timer-sensitive arrow-repeat assertion on Qt5
(seven repeats observed versus the upper limit of six); the serial
rerun passed without changing the assertion. Startup tests also passed
on both bindings after correcting an analyzer naming diagnostic and
trailing blank lines. Python compilation and the independent source
inventory passed. Native Windows and real-desktop Wayland behavior
were not verified for this revision.

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

Combined gate exit 0; Pylint raw score 9.997440491425646/10.
Only the two previously approved mandatory Qt callback naming
findings remain. No new suppression or actionable finding; a
percentage reduction from a zero actionable baseline is undefined.


## Cycle 23: library descriptor and Cut/Copy evidence (2026-12-29)

Parent: `9cb6c49812ea4eab2046f6c5dff210450fd404880ec83144d39a34c86976590f`.

The owner confirmed cycle 22 on computer10: all 162 tests passed
in 9.053 seconds; raw counts 1/0/0/0/1, zero actionable diagnostics.
The Wayland command returned to the shell without a reported error.

Eliminate the redundant application modifier getter with Python's
built-in property/attrgetter. The untyped descriptor trial gave 34
BasedPyright warnings. The precise class/instance descriptor
declaration lives only in a type stub; it introduces no analyzer
suppression and preserves native modifier identity. Use Enum's
declared table directly and add three actual exception-reason
contracts. Clipboard Cut/Copy now returns transient receipt
evidence internally (+8 net decorators) with exact read-back and
native cut checks. Three genuine shortfalls remain; 61 of 64
functions meet the fifteen-contract target. The entire source
inventory includes the new Cut/Copy regression file. The 1045
direct production/development contracts and ten test-only sequence
attachments are counted separately.

Final serial offscreen Linux runs: Qt5 170 tests in 12.313 seconds,
Qt6 170 tests in 10.234 seconds. Source/runtime contract and
comment audits passed. Prior negative controls and sequence
witness files remain byte-identical. Native Windows and real
desktop Wayland were not tested by the AI for this revision.

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

Combined gate exit 0; Pylint raw score 9.997523526498266/10.
Python compilation also passed. Only the two previously approved
mandatory Qt callback naming findings remain. No new suppression
or actionable finding; a percentage reduction from the zero
actionable baseline is undefined.


## Cycle 24: selected swap scope and shared write verification (2026-12-29)

Parent: `2416175746d8496954559d01706ee2119e9b53c7bcaa408a9bdc435858a5eb79`.

The owner confirmed cycle 23 on computer10: 170 tests passed in
9.059 seconds; raw counts 1/0/0/0/1, zero actionable findings.
This is owner-supplied evidence, distinct from the tests below.

The shared 18-contract text-write decision checks coherent native
clipboard read-back evidence before document mutation. Selected
swap additionally guards the actual selected union across clipboard
read/write boundaries; whole-tab swaps intentionally ignore
selection changes. The optional native enum numeric invariant brings
that adapter to 15 contracts without replacing its callable API.
Startup adds three process/status checks. This cycle has 1079 direct
production/development contracts and ten separate test-only sequence
attachments; 63 of 65 functions reach 15. Both newly added test
modules are included in the full source inventory.

The final serial native Linux offscreen runs passed 180 tests each:
Qt5 in 12.913 seconds and Qt6 in 14.289 seconds. Source comment and
runtime contract audits passed; the original negative controls and
both sequence regression files remain byte-identical. Python
compilation passed. Intermediate analyzer diagnostics in the native
enum type checking, Boolean-expression complexity and test
formatting were corrected without adding suppressions. Native
Windows and the real desktop were not tested for this revision.

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

Combined gate exit 0; Pylint raw score 9.997643732327992/10.
Only the two mandatory Qt callback naming findings, previously
approved by the owner, remain. No dependency or suppression is
added. A percentage reduction from zero actionable diagnostics
is undefined; raw findings are unchanged.


## Cycle 25: native per-tab text zoom (2026-12-29)

Parent: `5cf7475e33eae7660f594e1e6d7a3f525b92729bc7f0af87ff326c3dcd663cef`.

Added the requested plus/minus controls in the navigation row.
The native Scintilla zoom operation is a separate 16-contract
function with transient view/document metadata; editor construction
adds a native zero-offset postcondition. No existing keyboard
shortcut changes. The full analysis inventory includes the new
source module and regression module. Total: 1096 direct
production/development contracts, 64 of 66 functions at 15+,
and ten separate test-only sequence contracts.

The first full analyzer pass identified four actionable Pylint
findings (two module-length limits, two predicate-variable naming
findings). Isolating the zoom operation in its own module,
consolidating the native toolbar layout loop, and using lowercase
predicate names eliminated them without suppression. The other
analyzers remained at their previous baselines in the full gate.

Final serial Linux offscreen runs: Qt5 passed 187 tests in
21.998 seconds; Qt6 passed 187 tests in 14.869 seconds. The source
comment and source/runtime contract audits and Python compilation
passed. The screenshot was captured from the actual updated Qt5
app. Native Windows and real-desktop Wayland were not tested
for this revision.

| Tool | Previous raw | Current raw | Approved | Actionable |
|---|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 |
| Prospector | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 |

Combined gate exit 0; Pylint raw score 9.997734481196193/10.
The only raw findings are the two previously approved mandatory
Qt callback naming findings. No dependency or suppression added;
the zero-actionable baseline is maintained (a percentage reduction
from zero is undefined).

## Cycle 26: all nine requested analyzers (2027-01-01)

Parent: `39da02d4cef36642a61b9c87b866e259f8d49ade59a6277786051a2b0b0e827e`.

All nine tools ran on the same 47 root and test Python source files
before and after the developer-only gate expansion. Versions: Pylint
4.2.1, Prospector 1.21.0, BasedPyright 1.40.3, Ruff 0.17.8,
Flake8 7.5.0, Radon 6.0.1, Vulture 2.17, Bandit 1.9.4 and Pyflakes
4.1.0. Native inspection used Python 3.13.5 and system PyQt5 /
QScintilla 2.14.1, with Deal 4.24.6. No source exclusions, new
suppressions, confidence threshold overrides or disabled contracts
were introduced. The previous Qt exception remains unchanged.

| Tool | Parent raw | Current raw | Approved | Unapproved | Native exit |
|---|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 16 |
| Prospector | 0 | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 | 1 |
| Radon (CC C-F) | 13 | 14 | 0 | 14 | 0 |
| Vulture | 240 | 240 | 0 | 240 | 3 |
| Bandit | 7 | 7 | 0 | 7 | 1 |
| Pyflakes | 0 | 0 | 0 | 0 | 0 |

Pylint raw score is 9.997755834829443/10. The original five tools
retain zero unapproved findings; Pyflakes also reports zero. The
combined nine-tool gate exits 1 because of the three newly included
tools' unapproved review findings, not because a tool failed to run.
The gate uses the native findings exit status for each tool and
continues through all nine. All raw findings remain visible. The
result is a baseline for further review, not a claimed 50% reduction.

- Radon: 455 outer blocks (405 A, 36 B, 14 C, zero D-F).
  Parent: 452 (402 A, 37 B, 13 C). The parser's new format handling
  increases report_counts from complexity 7 to 16; the additional
  C-grade block is a disclosed regression in this metric. The chosen
  review boundary is C-F (complexity greater than 10). Nested method
  copies in JSON class records are not double-counted. The separate
  maintainability index check ranks all 47 files A, both before
  and after the change.
- Vulture: all 240 candidates are reported at 60% confidence.
  Many are TypedDict fields or named Deal specifications; candidates
  require review and are not established dead code. No whitelist
  or confidence filtering added.
- Bandit: seven LOW severity, HIGH confidence warnings: three B404
  (subprocess imports), three B603 (subprocess calls), one B311
  (deterministic test randomness). Zero medium/high severity
  findings and zero reported scan errors. Review the individual
  call sites before deciding whether findings require changes.

Reproduce the combined gate using the commands in the README.
For individual supplemental raw reports using the same pinned
environment and inventory:

```bash
source .venv/bin/activate
files=(*.py tests/*.py)
python -m radon cc -s -j "${files[@]}"
python -m radon mi -j "${files[@]}"
python -m vulture "${files[@]}"
python -m bandit -f json "${files[@]}"
python -m pyflakes "${files[@]}"
```

All 190 tests passed in the final native Qt5 offscreen run (9.593
seconds), including the source comment/runtime contract audits and
three new analyzer-format tests. Python compilation passed. Native
Qt6, Windows and real desktop interaction were not retested in
this cycle.

These tools analyze Python implementation/test files, not shell
scripts or Windows command files. BasedPyright may also resolve
imported stubs. Complexity, heuristics and security warnings are
different measurements, so they are not interchangeable defects
or a formal security audit.

## Cycle 27: reduce remaining review findings (2027-01-01)

Parent: `eadab07dfaccae8fbb6514f147b04499b873519dad277f27f5f721bf71c0276f`.

The owner ran all nine analyzers on computer10 and supplied their
stdout. The raw and approved counts exactly matched the cycle 26
baseline (Pylint raw score 9.997756338344178). The owner then asked
to continue. The same nine pinned versions, default confidence and
severity settings, C-F complexity boundary and Qt naming approvals
are retained. The scope grows from 47 to 49 Python files, because
the shared process implementation and its regression file are added.
No file exclusion, rule suppression or confidence filtering is used.

| Tool | Parent raw | Current raw | Approved | Unapproved | Native exit | Raw reduction |
|---|---:|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 16 | unchanged |
| Prospector | 0 | 0 | 0 | 0 | 0 | zero retained |
| BasedPyright | 0 | 0 | 0 | 0 | 0 | zero retained |
| Ruff | 0 | 0 | 0 | 0 | 0 | zero retained |
| Flake8 | 1 | 1 | 1 | 0 | 1 | unchanged |
| Radon (CC C-F) | 14 | 7 | 0 | 7 | 0 | 50.0% |
| Vulture | 240 | 102 | 0 | 102 | 3 | 57.5% |
| Bandit | 7 | 3 | 0 | 3 | 1 | 57.1% |
| Pyflakes | 0 | 0 | 0 | 0 | 0 | zero retained |

All three nonzero unapproved finding counts meet the 50% target.
The original five analyzers and Pyflakes remain at zero unapproved
findings. Pylint raw score: 9.997726756080928/10. Total unapproved findings decrease from 261 to 112 (57.1%);
these heterogeneous counts are not a single defect measure.
The combined gate still exits 1, because it faithfully reports the
remaining unapproved findings.

- Radon: direct structural AST matching replaces compound callback
  identification and route validation; the source inventory uses
  standard itertools and a single unsafe-name pattern. Shared
  test-only helpers eliminate repeated deletion expectation,
  interval byte coverage and decorator enumeration. The previously
  combined contract metadata and witness test is separated without
  omitting a single original case. Seven C-grade blocks remain:
  clipboard_transfer, route_key, report_value, report_counts,
  validate_summary, swap and ContractTests._assert_inventory;
  no D-F blocks. The complete distribution is 409 A, 42 B and 7 C
  blocks. All 49 files are maintainability grade A.
- Vulture: 138 of the previous 240 findings were the fields in
  eleven private numbered predicate dictionaries. Replacing each
  schema and mutable dictionary with an immutable, fixed-arity and
  per-slot typed tuple removes the redundant name declarations.
  All 172 direct decorators in the three affected modules resolve
  to the exact same predicate ASTs in the same order, with identical
  messages. These were declaration false positives, not unused
  executable predicates. The remaining 102 60%-confidence candidates
  are in the native, editor and window predicate tables. No approval
  or whitelist is added.
- Bandit: share one explicitly shell-free subprocess boundary
  between the analyzer gate and two genuine isolated Qt startup
  tests. The invoked module must be on the fixed roster; arguments,
  working directory, environment and timeout are checked and the
  captured process evidence retains the exact argv and exit status.
  Three low-severity, high-confidence warnings remain: B404 and
  B603 at the single process boundary, and B311 in the seeded
  reproducible interval test. There are zero medium/high findings.
  Consolidating import and call sites is a reduction in duplicate
  warnings, not a claim that four vulnerabilities were eliminated.

Four new tests verify the fixed module roster, preserve punctuation
in the actual argv, check the shell-free launch and challenge every
new precondition and postcondition. All 194 tests pass (9.335 seconds) in the real
system Qt5 offscreen environment, including the previous 118
predicate negative controls, the ten test-only sequence checks and
the complete source/runtime inventory. Python compilation passes.
Native Qt6, Windows and live desktop interactions were not retested.

## Cycle 28: zero Vulture findings, isolated analyzer execution (2027-01-01)

Parent: `4a9d4925210c84cdf489dc65f2a92f1d77c3e0cd2479945d4d86e8c035a6bdb2`.

The owner supplied a computer10 transcript independently confirming the
cycle 27 results (194 passing tests). The owner explicitly directed that
all three remaining Bandit warnings stay unapproved and that security
be improved where justified. No tool profile, selected rule, confidence
or severity threshold, file scope, C-F complexity boundary or approval
was changed. All nine pinned analyzers still run on the same 49 files.

| Tool | Parent raw | Current raw | Approved | Unapproved | Native exit | Raw reduction |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 16 | unchanged |
| Prospector | 0 | 0 | 0 | 0 | 0 | zero retained |
| BasedPyright | 0 | 0 | 0 | 0 | 0 | zero retained |
| Ruff | 0 | 0 | 0 | 0 | 0 | zero retained |
| Flake8 | 1 | 1 | 1 | 0 | 1 | unchanged |
| Radon (CC C-F) | 7 | 3 | 0 | 3 | 0 | 57.1% |
| Vulture | 102 | 0 | 0 | 0 | 0 | 100% |
| Bandit | 3 | 3 | 0 | 3 | 1 | 0% |
| Pyflakes | 0 | 0 | 0 | 0 | 0 | zero retained |

The combined unapproved count falls from 112 to 6 (94.6%); these
heterogeneous measurements are not a single defect measure. Radon and
Vulture exceed the requested 50% reduction and all previously clean
tools stay clean. Bandit does not meet the per-analyzer reduction
target. The combined gate still exits 1, faithfully reporting all six
remaining unapproved findings. Raw Pylint score: 9.997688929974577/10.

- Vulture: all 102 remaining declaration candidates were fields of
  33 numbered predicate dictionaries in editor, native and window
  contracts. Replace them with fixed-arity, per-slot typed immutable
  tuples. Independently compare 102 predicate ASTs and the 197
  original decorator references, preserving order and messages.
  Share the equivalent delete-tab enablement predicate across window
  contract tables with no removed attachment. No whitelist or changed
  confidence threshold is used.
- Radon: use a complete-modifier native key lookup, separate the
  original metadata test assertions into a helper, isolate Prospector
  configuration evidence and the Radon counting policy, and flatten
  Radon records via the standard iterator primitive. The remaining
  C-grade blocks are report_value (17), clipboard_transfer (19) and
  swap (20); no D-F blocks. Current review distribution: 386 A, 45 B,
  three C. The two new production helpers each have 15 direct
  contracts; all previous direct contracts remain attached.
- Bandit: retain B404 and B603 at the single shell-free process
  boundary, and B311 at the deliberately seeded interval regression.
  All remain low severity and high confidence, with no medium or high
  findings. Installed analyzer modules now launch under Python -I,
  preventing accidental or adversarial import shadowing through the
  current directory or PYTHONPATH. The local startup fixture uses -E
  to ignore PYTHON* environment settings without hiding its own source.
  The fixed roster, shell=False and actual argv receipt remain intact.
  This hardening is not a sandbox or a guarantee of safe analysis of
  hostile projects. No rule is suppressed; the noncryptographic
  deterministic test is retained.

All 197 unit tests pass (12.415 seconds), including real Qt5 offscreen
startup, the full source/runtime contract audit, the existing negative
witnesses, and three new regressions covering analyzer module shadowing
and direct analyzer-evidence checks. Python compilation passes.
Native Qt6, Windows and live desktop behavior were not retested.

## Cycle 29: shared clipboard observation and swap targets (2027-01-01)

Parent: `feacbba7487a95f77472be5d640c33c8b51d02f5740f341163118851fc627c1b`.

The owner supplied the computer10 cycle 28 transcript: 197 tests passed
in 10.290 seconds; the same six unapproved findings and gate status 1
were independently reproduced. The cycle 29 implementation does not
change any analyzer invocation, rule, scope, exclusion, review threshold
or existing approval.

| Tool | Parent raw | Current raw | Approved | Unapproved | Native exit | Raw reduction |
|---|---:|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 16 | unchanged |
| Prospector | 0 | 0 | 0 | 0 | 0 | zero retained |
| BasedPyright | 0 | 0 | 0 | 0 | 0 | zero retained |
| Ruff | 0 | 0 | 0 | 0 | 0 | zero retained |
| Flake8 | 1 | 1 | 1 | 0 | 1 | unchanged |
| Radon (CC C-F) | 3 | 1 | 0 | 1 | 0 | 66.7% |
| Vulture | 0 | 0 | 0 | 0 | 0 | zero retained |
| Bandit | 3 | 3 | 0 | 3 | 1 | 0% |
| Pyflakes | 0 | 0 | 0 | 0 | 0 | zero retained |

The combined unapproved count falls from six to four (33.3%); these
heterogeneous metrics are not a defect count. Radon meets the requested
50% reduction. Bandit does not. The gate continues to exit 1. The raw
Pylint score is 9.99771793701506/10.

- Radon: separate the native mutation and one-MIME-observation stages
  (clipboard_transfer 19 to 6; observe_clipboard 9). Share fresh
  native target validation around each reentrant transfer (swap 20
  to 10; observe_swap_target 6). The shared target uses original
  document bytes, immutable target intervals and optionally the
  selected union; a moved active tab, changed document, mutated
  caller interval sequence or moved selected union rejects the swap.
  Reuse the contracted byte extraction policy over the canonicalized
  interval union. This adds pure contract checks, not native edit
  steps. The solitary remaining C-grade block is report_value (17).
  Distribution: 390 A, 49 B, one C, no D-F.
- Bandit: B404 and B603 remain at the existing shell-free and
  isolated-interpreter developer subprocess boundary, and B311 at
  the reproducibly seeded, noncryptographic interval regression.
  All three remain low severity, high confidence and unapproved;
  zero medium/high results. No security fix is claimed this cycle.
  Replacing these operations merely to avoid diagnostics would not
  demonstrate an improvement in security.

The 21-contract MIME observer and 16-contract swap observation helper
retain direct checks at their actual invocation boundaries. All 1146
previous decorator ASTs and order were independently compared unchanged;
the current inventory is 1183. All 199 tests pass (10.645 seconds) under
real Qt5 offscreen, including the complete runtime/source contract audit,
all original negative witnesses and two new targeted regressions.
Python compilation passes. Native Qt6, Windows and live desktop
integration were not retested.

## Cycle 30: indexed report errors and frozen interval cases (2027-01-01)

Parent: `74db2a9ad9297f955101988d7081346e49872e689f0e6e20b9059ef3a16b0a1e`.

The owner supplied computer10's cycle 29 archive: 199 tests passed in
10.342 seconds and the four unapproved analyzer findings matched the
local validation. Cycle 30 preserves the nine pinned analyzer
invocations, 49 analyzed Python paths, rule selections, thresholds
and existing exact Qt naming approvals.

| Tool | Parent raw | Current raw | Approved | Unapproved | Native exit | Raw reduction |
|---|---:|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 16 | unchanged |
| Prospector | 0 | 0 | 0 | 0 | 0 | zero retained |
| BasedPyright | 0 | 0 | 0 | 0 | 0 | zero retained |
| Ruff | 0 | 0 | 0 | 0 | 0 | zero retained |
| Flake8 | 1 | 1 | 1 | 0 | 1 | unchanged |
| Radon (CC C-F) | 1 | 0 | 0 | 0 | 0 | 100% |
| Vulture | 0 | 0 | 0 | 0 | 0 | zero retained |
| Bandit | 3 | 2 | 0 | 2 | 1 | 33.3% |
| Pyflakes | 0 | 0 | 0 | 0 | 0 | zero retained |

The aggregate unapproved count falls from four to two (50%).
Radon reaches zero C-F findings, Bandit does not meet the requested
50% per-analyzer reduction. The combined gate continues to exit 1.
These heterogeneous metrics are not counts of independent defects.
Pylint score: 9.997743173098623/10.

- Radon: replace the duplicate record/key validators with a shared
  ordered first-failure observation boundary. Complexity of report_value
  drops from 17 (C) to 10 (B); first_record_issue has complexity 5 (A).
  Preserve all successful return identities, supported shapes, exact
  integer and nonblank text policies, and exception types. The two
  container-related TypeError messages now append zero-based record
  and key coordinates without exposing input values. Distribution:
  397 A, 50 B, no C-F.
- Bandit: retain B404 and B603 at the trusted shell-free, isolated
  interpreter subprocess boundary, both low severity/high confidence
  and unapproved. B311 disappears because the previously seeded test
  now replays an exact frozen data corpus and separately covers all
  1089 ordered single-interval endpoint pairs in the 32-byte input.
  The 300 original cases, including 2177 intervals and 19 empty cases,
  were compared to the original Random(231) generator. Every original
  per-case operation and assertion was compared by AST and preserved.
  Corpus SHA-256:
  `d15c697cc3990e991fcbefbc6d61bc2f18a84d1446c578c01ac8505ed78a4b14`.
  This change improves reproducibility and coverage, not security;
  no security vulnerability is claimed fixed. No Bandit rules are
  excluded, suppressed or approved.

All 1183 original direct decorators remain AST-identical and in their
original order; the new first_record_issue function has 15 direct
contracts, including one precondition, 13 postconditions and an
effects declaration. The new tests independently challenge every
pre/postcondition with false input or evidence. The new inventory is
1198 direct attachments, 70 of 72 functions at 15+, with two recorded
eight-contract shortfalls unchanged.

All 202 unit tests passed (10.610 seconds) under real Qt5 offscreen.
Compilation passed. Native Qt6, Windows and live desktop behavior
were not retested. The Python source scope is unchanged; the new JSON
file is inert test data, not an excluded Python source file.


## Cycle 31: bounded analyzer execution (2027-01-01)

Parent: `347f3ecb8b17588f32578a0079d413e7a086d390806d39fcda921d4bccff790d`.

Computer10 independently reproduced cycle 30: all 202 tests passed
in 10.435 seconds and all nine analyzer counts matched. Cycle 31
retains the same analyzer versions, nine invocations, 49 Python paths,
rule choices, Radon threshold and two exact Qt naming approvals.

| Tool | Parent raw | Current raw | Approved | Unapproved | Native exit | Raw reduction |
|---|---:|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 16 | unchanged |
| Prospector | 0 | 0 | 0 | 0 | 0 | zero retained |
| BasedPyright | 0 | 0 | 0 | 0 | 0 | zero retained |
| Ruff | 0 | 0 | 0 | 0 | 0 | zero retained |
| Flake8 | 1 | 1 | 1 | 0 | 1 | unchanged |
| Radon (CC C-F) | 0 | 0 | 0 | 0 | 0 | zero retained |
| Vulture | 0 | 0 | 0 | 0 | 0 | zero retained |
| Bandit | 2 | 2 | 0 | 2 | 1 | 0% |
| Pyflakes | 0 | 0 | 0 | 0 | 0 | zero retained |

The combined gate exits 1. The aggregate unapproved count remains
two: the 50% reduction target is not met. Pylint score:
9.997764863656682/10. Radon top-level report distribution: 401 A,
50 B, no C-F. B404 (subprocess import, line 4) and B603 (shell-free
subprocess.run, line 149) remain low-severity, high-confidence
security-review findings at scratchpad_process.py. No exceptions,
rule suppressions or exclusions were added.

The launcher now checks the existing module roster unconditionally,
including when Deal runtime checking is unavailable. Each analyzer
has a 600-second execution timeout; an expired direct child is an
execution failure, not a complete report. Partial output is logged
as reprs preserving bytes and subsequent analyzers still run.
The deadline is an AI-selected operational default, not a process-tree
containment guarantee. The substantive changes improve robustness
but cannot honestly remove either generic subprocess finding. No
security vulnerability is claimed eliminated.

All 1198 existing direct contract decorator ASTs and their order
are preserved. All 202 existing test-method ASTs also match the
parent, including the execution-failure test moved into a separate
execution-focused class. The two eight-contract shortfalls remain
unchanged. Three additional regression methods bring the total to
205 passing tests (12.619 seconds, Qt5 offscreen). All 28 targeted
quality/process tests passed and compilation passed. Native Qt6,
Windows and live desktop behavior were not retested.


## Cycle 32: zoom reset and always-on-top controls (2027-01-02)

Parent: `d5a871f48b431e29d5897f0acbc40914b4625031e0c23d3c5fe782c8c851083c`.

Computer10 independently verified all 205 cycle 31 tests in 13.675
seconds and reproduced the complete nine-analyzer counts. The owner
requested two controls, so cycle 32 adds a native zero-offset reset
and a checkable window stacking hint. The native window is separated
from the compatibility entry point, and a new topmost test module brings
the analysis scope from 49 to 51 Python paths. No old files were
excluded; the original window methods remain in the analyzed scope.

| Tool | Parent raw | Current raw | Approved | Unapproved | Native exit | Raw reduction |
|---|---:|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 16 | unchanged |
| Prospector | 0 | 0 | 0 | 0 | 0 | zero retained |
| BasedPyright | 0 | 0 | 0 | 0 | 0 | zero retained |
| Ruff | 0 | 0 | 0 | 0 | 0 | zero retained |
| Flake8 | 1 | 1 | 1 | 0 | 1 | unchanged |
| Radon (CC C-F) | 0 | 0 | 0 | 0 | 0 | zero retained |
| Vulture | 0 | 0 | 0 | 0 | 0 | zero retained |
| Bandit | 2 | 2 | 0 | 2 | 1 | 0% |
| Pyflakes | 0 | 0 | 0 | 0 | 0 | zero retained |

No new analyzer findings survive. The aggregate unapproved count is
unchanged, so the requested 50% reduction was not met. The combined
gate exits 1. Pylint score: 9.997865983781477/10. Radon top-level
distribution: 412 A, 51 B, no C-F. Bandit retains B404 (subprocess
import at line 4) and B603 (shell-free subprocess.run at line 149),
both low severity/high confidence and unapproved.

The Bandit output-only invocation change is from -f json to -q -f json.
The pinned tool's progress bar begins above 50 paths and was observed
contaminating its JSON report. Quiet mode disables informational
progress output but not the security rules or JSON results. A live
regression compares regular and quiet JSON on both a clean file and
one containing a known finding, retaining complete metrics, findings,
errors and exit statuses. Apart from generated timestamps the results
match. The final 51-file report retains both existing findings.
No thresholds, rule selections, source exclusions or approvals changed.

All 1198 parent direct decorator ASTs retain their order, including
those on methods moved into the new window module. The existing step
postcondition now applies to step mode; reset has its own postcondition.
There are 24 additional direct attachments (1222 total, 71 of 73
functions qualifying). The two eight-contract shortfalls are unchanged.
The exact button-inventory regression was updated from 22 to 24
controls, and the zoom negative-witness test continues to challenge all
12 old postconditions alongside the new reset-specific witness.

All 214 unit tests passed in 13.404 seconds under real Qt5 offscreen
(nine additional tests: eight feature regressions and a live Bandit
output-equivalence test). Compilation passed. The topmost tests verify
the native flag in both widget and window handles, button state,
document preservation, local focus, visibility and maximized state;
actual compositor policy and reactivation, native Qt6 and Windows
were not tested. Screenshot: assets/scratchpad-controls.png.

## Cycle 33: exact Bandit evidence and executable identity (2027-01-02)

Parent: `08357c0949f9e9b4f474818851a5453bd317cca46c8736bd8050d4c0cf1f3bcb`.

Computer10 reproduced the nine cycle 32 counts and all 214 unit
tests passed in 14.958 seconds. The final cycle 33 analysis includes
53 Python source paths, including the two new files, with unchanged
tool invocations, rules, thresholds, and exception approvals.

| Tool | Parent raw | Current raw | Approved | Unapproved | Native exit | Raw reduction |
|---|---:|---:|---:|---:|---:|---:|---|
| Pylint | 1 | 1 | 1 | 0 | 16 | unchanged |
| Prospector | 0 | 0 | 0 | 0 | 0 | zero retained |
| BasedPyright | 0 | 0 | 0 | 0 | 0 | zero retained |
| Ruff | 0 | 0 | 0 | 0 | 0 | zero retained |
| Flake8 | 1 | 1 | 1 | 0 | 1 | unchanged |
| Radon (CC C-F) | 0 | 0 | 0 | 0 | 0 | zero retained |
| Vulture | 0 | 0 | 0 | 0 | 0 | zero retained |
| Bandit | 2 | 2 | 0 | 2 | 1 | 0% |
| Pyflakes | 0 | 0 | 0 | 0 | 0 | zero retained |

The combined gate exits 1. Both raw and unapproved counts are
unchanged (4 and 2 respectively); **the requested 50% reduction was
not achieved**. Pylint score: 9.99795207864018/10. Radon top-level
distribution: 426 A, 54 B, no C-F. Bandit retains B404 (subprocess
import at line 4) and B603 (shell-free subprocess.run at line 153),
both low severity/high confidence and unapproved. The initial run's
additional C0206 in the new test fixture was reported by Pylint and
Prospector and corrected using dict.items; the first raw log is
retained separately. No suppression or new exemption was introduced.

Bandit now verifies exact requested path identity and unique scope,
all required nonnegative integer metrics, the consistency of file
and aggregate metric vectors, absence of errors and a zero count of
skipped/suppressed checks. The per-file severity and confidence
metrics are reconciled independently with actual result records.
An absolute interpreter path is required before subprocess creation,
avoiding a search for a relative or empty sys.executable. This is a
defense-in-depth change, not a claim to eliminate a security
vulnerability or remove either generic Bandit finding.

All 1222 prior direct Deal decorator ASTs and their ordering match
the parent, and all 214 previous test-method ASTs are unchanged.
The two added functions contribute 33 direct attachments, bringing
the total to 1255 with 73 of 75 functions at 15+. The two prior
eight-contract shortfalls remain. All 223 unit tests passed in
13.937 seconds, including eight new Bandit-scope regression methods
and a subprocess-path regression. Compilation passed. Native Qt6,
Windows and actual desktop behavior were not retested.

## Cycle 34: independently verified Radon coverage (2027-01-02)

Parent: `f2f9a21694283e765da0d4294cdb0885a9ed440bbe5b1861bed9687d60e3d19d`.

Computer10 reproduced the preceding nine analyzer counts and passed
all 223 cycle 33 tests in 15.702 seconds. Cycle 34 includes all 53
prior paths plus two new Python files (55 requested files in total).
All analyzer commands, checks, exclusions, thresholds and existing
owner-approved diagnostic exceptions remain unchanged.

| Tool | Parent raw | Current raw | Approved | Unapproved | Native exit | Raw reduction |
|---|---:|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 16 | unchanged |
| Prospector | 0 | 0 | 0 | 0 | 0 | zero retained |
| BasedPyright | 0 | 0 | 0 | 0 | 0 | zero retained |
| Ruff | 0 | 0 | 0 | 0 | 0 | zero retained |
| Flake8 | 1 | 1 | 1 | 0 | 1 | unchanged |
| Radon (CC C-F) | 0 | 0 | 0 | 0 | 0 | zero retained |
| Vulture | 0 | 0 | 0 | 0 | 0 | zero retained |
| Bandit | 2 | 2 | 0 | 2 | 1 | 0% |
| Pyflakes | 0 | 0 | 0 | 0 | 0 | zero retained |

The gate exits 1. Both raw and unapproved counts remain unchanged
(4 and 2 respectively); the 50% reduction target was not achieved.
Pylint score: 9.998024496246543/10. Bandit retains B404 at line 4 and
B603 at line 153 of scratchpad_process.py (low severity, high confidence).
Radon outer block distribution: 442 A, 59 B and zero C-F.

The enhanced gate builds an independent inventory of outer named
functions, classes and methods from the actual source AST, including
conditional declarations. Reconcile the exact multiset of identities
(file, category, name, source line and source column), and the expected
51 paths with declarations. Pinned Radon omits the four files with no
outer blocks; their absence is legitimate, not a source exclusion.
Verify all six letter-grade intervals against the observed numerical
complexities. Nested copies of methods and function-local declarations
are not counted as new outer blocks, preserving the existing policy.
This verifies scope and internal consistency, not the correctness of
the underlying complexity calculation or coverage of files with no
outer blocks beyond invocation. The historical report_counts API remains
available to direct callers; the live gate performs the stronger check.
No rules were suppressed to obtain a lower finding count.

All 1255 old direct Deal decorators and all 223 old test-method ASTs
are preserved. The 49 additional direct attachments bring the total
to 1304; 76 of 78 functions meet 15+. Nine new regression tests include
a real Radon CLI invocation, contradictory raw reports, exact interval
boundaries and direct source/record/evidence predicate challenges.
All 232 tests passed in the final Qt5 offscreen run (38.558 seconds);
compilation passed. Native Qt6, Windows and live desktop behavior were
not retested. The two eight-contract shortfalls remain unresolved.

## Cycle 35: diagnostic category reconciliation (2027-01-02)

Parent: `46d71de15c3bd9325f7535094ba3b716c274e108aadb972ca2e39dff6843b7db`.

Computer10 reproduced the nine cycle 34 analyzer counts and all
232 tests in 24.342 seconds. This cycle adds two Python paths, bringing
the total to 57. All tool commands, source scope policies, rule
selections, complexity thresholds and exception approvals are unchanged.

| Tool | Parent raw | Current raw | Approved | Unapproved | Native exit | Raw reduction |
|---|---:|---:|---:|---:|---:|---|
| Pylint | 1 | 1 | 1 | 0 | 16 | unchanged |
| Prospector | 0 | 0 | 0 | 0 | 0 | zero retained |
| BasedPyright | 0 | 0 | 0 | 0 | 0 | zero retained |
| Ruff | 0 | 0 | 0 | 0 | 0 | zero retained |
| Flake8 | 1 | 1 | 1 | 0 | 1 | unchanged |
| Radon (CC C-F) | 0 | 0 | 0 | 0 | 0 | zero retained |
| Vulture | 0 | 0 | 0 | 0 | 0 | zero retained |
| Bandit | 2 | 2 | 0 | 2 | 1 | 0% |
| Pyflakes | 0 | 0 | 0 | 0 | 0 | zero retained |

The combined gate exits 1. The four raw and two unapproved findings
are unchanged, so the 50% reduction target was not achieved.
Pylint score: 9.998069870681336/10. Both Bandit generic subprocess
warnings remain: B404 line 4 and B603 line 153 of scratchpad_process.py,
both low severity/high confidence. Radon outer block distribution:
454 A, 60 B and zero C-F, across 53 paths with outer declarations.

The previous summary validator compared the aggregate number of
diagnostics with the aggregate summary count. For the same raw
one-convention Pylint diagnostic (the approved Qt callback naming
exception) and native exit 16, a summary claiming one error and zero
conventions passed cycle 34. The identical mocked report fails
cycle 35, as demonstrated by the separate negative-control log.
The diagnostic summary verifier independently counts each supported
Pylint type and BasedPyright severity, checks exact vectors and
preserves the actual sequence and scope tally. Unknown or missing
categories and invalid counts fail closed. The existing lower bound
on reported modules/files is retained; category consistency does not
prove complete per-file coverage or analyzer correctness.

All 1304 previous direct decorator ASTs and 232 test-method ASTs
are unchanged. One new function adds 16 direct attachments (1320
total). Of 79 named production/development functions, 77 meet 15+;
both eight-contract shortfalls remain unresolved. Seven new
regression tests cover both formats and the former false-pass case.
All 239 unit tests passed in 39.629 seconds using Qt5 offscreen;
compilation passed. Native Qt6, Windows and actual desktop behavior
were not retested.

## Cycle 36: duplicate JSON member rejection (2027-01-02)

Parent: `671f9f1334f2d29b2561291ad7c0058e2c35e1fc7746ed72bddf6cc0523206c5`.

Computer10 reproduced all nine cycle 35 raw counts, the gate exit
status and all 239 unit tests in 24.171 seconds. Two Python files
were added, bringing the analysis inventory to 59 paths. The pinned
tool commands, source scope policy, rules, review thresholds and
diagnostic approvals are unchanged.

| Tool | Parent raw | Current raw | Approved | Unapproved | Native exit | Raw reduction |
|---|---:|---:|---:|---:|---:|---|
| Pylint | 1 | 1 | 1 | 0 | 16 | unchanged |
| Prospector | 0 | 0 | 0 | 0 | 0 | zero retained |
| BasedPyright | 0 | 0 | 0 | 0 | 0 | zero retained |
| Ruff | 0 | 0 | 0 | 0 | 0 | zero retained |
| Flake8 | 1 | 1 | 1 | 0 | 1 | unchanged |
| Radon (CC C-F) | 0 | 0 | 0 | 0 | 0 | zero retained |
| Vulture | 0 | 0 | 0 | 0 | 0 | zero retained |
| Bandit | 2 | 2 | 0 | 2 | 1 | 0% |
| Pyflakes | 0 | 0 | 0 | 0 | 0 | zero retained |

The combined gate exits 1. Four raw and two unapproved findings
remain; the 50% requested reduction was not achieved. Pylint score:
9.998107494322483/10. The two low-severity/high-confidence Bandit
warnings are B404 (line 4) and B603 (line 153) in scratchpad_process.py.
Radon reports 527 outer blocks across 55 paths with declarations:
467 A, 60 B and zero C-F. Four files contain no such blocks.

The previous JSON decoder silently discarded earlier member values
when an object repeated a key. The exact same mocked Pylint output
with native exit 16 passed cycle 35 after an unapproved error array
was overwritten by the approved Qt naming array. Cycle 36 rejects
that report and accepts the unchanged valid control. The shared
object-pairs hook operates on every object in all six structured
formats, including objects nested in arrays and names made equivalent
by JSON escape decoding. Repeated names in different objects remain
valid. Valid result dictionaries keep source order and original
decoded member values. No raw output is discarded from the logs.
This addresses duplicate keys, not independent correctness of tool
output or all possible JSON dialect/resource-limit concerns.

The 1320 parent direct decorator ASTs and 239 parent test-method ASTs
are unchanged. The new boundary has 15 direct attachments, adding
to 1335 across 80 functions, 78 of which meet 15+. Ten new unit
tests include precondition, postcondition and exception-reason witnesses,
the explicit non-Deal rejection path, all six structured formats, and
continuation after a malformed report. The final Qt5 offscreen run
passed all 249 tests in 45.985 seconds; compilation passed. Native
Qt6, Windows and live desktop behavior were not retested.

## Cycle 37: expanded source, test contracts and shell checks (2027-01-02)

Parent: `47d08bb2b9ac59b11daab7e9e7c8679b22c3043bd669c0530d6ec545dd3a95d1`.

Computer10 reproduced the parent: 249 tests passed in 27.009 seconds,
the same nine counts and combined exit 1. Cycle 37 analyzes 60 recursively
discovered project-authored .py files (one more than the parent);
the complete file roster matched the checked-out Git index.

| Tool | Parent raw (.py) | Current raw (.py) | Approved | Unapproved | Native exit |
|---|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 16 |
| Prospector | 0 | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 | 1 |
| Radon (CC C-F) | 0 | 0 | 0 | 0 | 0 |
| Vulture | 0 | 0 | 0 | 0 | 0 |
| Bandit | 2 | 2 | 0 | 2 | 1 |
| Pyflakes | 0 | 0 | 0 | 0 | 0 |

The executable Python gate remains at exit 1. Four raw and two
unapproved findings are unchanged; the requested 50% reduction was
not achieved for this scope. Pylint score 9.998139188686267/10.
The two generic subprocess warnings B404 and B603 remain unapproved.
Radon reports 536 outer blocks across 56 paths: 475 A, 61 B, zero C-F.

The owner expanded lint checks to all Python files. The two declaration
stubs are passed to all nine analyzers in check-python-stubs.sh; Vulture
receives all 62 Python/stub paths to avoid treating imported declarations
as unused solely because their consumers are missing. Radon natively
returns an empty object for .pyi input, so its exit 0 does not establish
stub complexity coverage. Counts below are a same-scope baseline,
not compared to the old executable-only gate:

| Stub check | Parent raw | Current raw | Native exit |
|---|---:|---:|---:|
| Pylint | 0 | 0 | 0 |
| Prospector | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 |
| Ruff | 3 | 0 | 0 |
| Flake8 | 1 | 0 | 0 |
| Radon | 0 | 0 | 0 |
| Vulture (full project context) | 5 | 5 | 3 |
| Bandit | 0 | 0 | 0 |
| Pyflakes | 0 | 0 | 0 |

The stub gate exits 1. Ruff and Flake8 findings fall to zero through
type alias annotation, variance naming and line wrapping. Vulture
still lists five unused declaration parameters (three predicate
parameters and two property descriptor owner parameters), which
are necessary signatures, not executable function bodies. No
suppression or artificial use is introduced. The two .pyi files
contain ten declaration-only signatures. The existing runtime
source audit ensures their bodies remain ellipses.

ShellCheck 0.12.0 found one SC2016 informational finding in the two
parent shell files. Extract the deliberately separately expanded
Bash program from the installation test so its contents are directly
analyzed. All five current .sh paths pass ShellCheck and bash -n,
100% reduction from one to zero ShellCheck findings. The checked
scripts include both new development check scripts and the extracted
autostart test helper.

The strict all-function Deal gate exits 1: 395 named functions,
83 at 15+, 312 shortfalls, 1424 direct attachments, and 4654 missing
to the minimum. The comparable parent gap was 4684, so reduction
is 0.64%, not 50%. Four test callables now qualify, including one
actual test method; the new audit function also qualifies. All 249
parent tests and 1335 parent production attachments remain (one
scope predicate updated; 1334 decorator ASTs identical). Four old
test methods change only the Deal exception import alias. All 251
unit tests passed in 56.688 seconds, Qt5 offscreen. Compilation
passed. The final stub verification was repeated after stub-only
formatting edits; all .py files in the final behavioral and nine-tool
run are unchanged. Combined BasedPyright over all 62 paths also passes
with zero errors, warnings or notes. The native Qt6, Windows and full actual Linux
installer/autostart integration were not rerun here. The Ubuntu CI
has a new shell check step and a strict project contract check.

## Cycle 38: native swap context and contracted regression evidence (2027-01-02)

Parent: `b423c28ad489719bbb10b50168336863e015800245df6f5e68f3ef7252315ffd`.

Computer10 exactly reproduced cycle 37: 251 tests in 28.196 seconds,
four raw Python findings, contract audit exit 1, stub gate exit 1,
and all five scripts passed the shell gate using ShellCheck 0.10.0.
Cycle 38 merges the two swap regression modules' test methods and
consolidates their native observers in tests/swap_context.py. The new
source replaces the merged mixed-swap module in the 60-file Python
inventory; all 251 prior test methods remain and one new test is added.

| Tool | Parent raw (.py) | Current raw (.py) | Approved | Unapproved | Native exit |
|---|---:|---:|---:|---:|---:|
| Pylint | 1 | 1 | 1 | 0 | 16 |
| Prospector | 0 | 0 | 0 | 0 | 0 |
| BasedPyright | 0 | 0 | 0 | 0 | 0 |
| Ruff | 0 | 0 | 0 | 0 | 0 |
| Flake8 | 1 | 1 | 1 | 0 | 1 |
| Radon (CC C-F) | 0 | 0 | 0 | 0 | 0 |
| Vulture | 0 | 0 | 0 | 0 | 0 |
| Bandit | 2 | 2 | 0 | 2 | 1 |
| Pyflakes | 0 | 0 | 0 | 0 | 0 |

Pylint score 9.998169838945827. Radon reports 546 outer blocks across
56 paths: 480 A, 66 B, zero C-F. The Python quality gate still exits 1
with four raw and two actionable findings; zero reduction from the
parent, not 50%. The two unapproved low severity subprocess findings
remain visible. The unchanged stubs are checked by all nine analyzers,
including Vulture in full project context (five declaration-only
candidates, exit 3; all others exit 0; stub gate exit 1).
All five unchanged tracked shell scripts pass both ShellCheck 0.12.0
and bash -n. No rule, threshold, scope exemption or approval is changed.

Runtime Deal introspection confirms six newly qualifying functions
with fifteen direct contracts each; 80 direct attachments are added,
including five native snapshot preconditions and 75 postconditions.
The six callables include three actual regression methods. All 1350
parent production decorator ASTs are identical, and all 74 old test
attachments are retained. The strict audit reports 397 named functions,
89 at 15+, 308 shortfalls, 1504 direct attachments, 4604 missing, and
zero repeated declarations or labels. The gap falls by 50 (1.07%),
not 50%; the project-wide contract gate still exits 1.
The final Qt5 offscreen suite passed 252 tests in 58.627 seconds.
Compilation passed. An intermediate validation run overlapped edits
and failed the dynamic Radon report fixture; it is not final evidence.
The later fixed-tree run passed the entire suite after consolidating
duplicated code; final source revalidation also passes. Native Qt6,
Windows, a real compositor and the live Linux installer were not retested.
