<!-- Inventory, purpose and audit scope of the project's Deal contracts. -->

# Design-by-contract inventory

## Current contract policy (cycle 38 expanded project scope, 2027-01-02)

The repository owner now requires **15 or more meaningful, individually
commented, non-duplicate Deal contracts on every executable named
Python function**, including unit tests, test fixtures, nested functions
and development helpers. The previous blanket exclusion of test
functions is superseded. Type-only .pyi signatures and anonymous
predicate expressions are not executable named function definitions;
they are still audited and linted as source. Library-generated methods
are not authored definitions.

The migration is incomplete. The strict project audit
`python scratchpad_contract_audit.py` lists each named declaration by
path and source line, counts distinct direct Deal attachments and fails
if any function lacks fifteen or has duplicate expressions or labels.
The existing production source/runtime audit remains in the behavioral
suite, with its two documented unresolved floors; it is no longer the
complete project compliance check. The audit is syntactic evidence,
not proof that distinct predicates are semantically independent.
No new exception or grandfathered pass is granted to tests.

| Scope | Named functions | 15+ | Shortfalls | Direct contracts | Gap to 15 |
|---|---:|---:|---:|---:|---:|
| Production/development | 81 | 79 | 2 | 1350 | 14 |
| Tests and test helpers | 316 | 10 | 306 | 154 | 4590 |
| **Total** | **397** | **89** | **308** | **1504** | **4604** |

The comparable expanded parent scope had 392 named functions, 78
at 15+, 314 shortfalls, 1345 direct attachments and a gap of 4684.
The new test inventory includes the ten previously declared sequence
postconditions. Cycle 37 adds 79 direct attachments, including
15 on the new audit, 49 on three previously uncontracted fixtures
and 15 on a new recursive-scope test. Two tests are added, so the
net deficit declines by 30 (0.64%), not the requested 50%.
The remaining scopes are not exemptions.

Cycle 38 adds 80 direct attachments: 15 on a native context
observer, ten on each existing swap-sequence observer, and 15 on each
of two existing negative-control tests plus the new context snapshot
test. All 1424 parent direct attachments are retained. Two more named
functions (the observer and the test) both qualify. Six more callables
reach 15+, leaving 308 shortfalls, down from 312, and a gap of 4604,
down from 4654 (1.07%, not 50%). The two original production shortfalls
remain. No test exemptions are introduced.

Current production/development decorator categories:

| Status | Functions | Pre | Ensure | Has | Raises | Reason | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| 15+ target reached | 79 | 400 | 848 | 47 | 33 | 6 | 1334 |
| Unresolved shortfalls | 2 | 6 | 6 | 2 | 1 | 1 | 16 |
| **Total** | 81 | 406 | 854 | 49 | 34 | 7 | 1350 |

Cycle 17 added three owner-requested toolbar controls: Clear
Clipboard, Clear Tab and Rename Tab. Relative to cycle 16 (63 functions,
58 at 15+, 976 direct contracts), one fully contracted rename function
was added and the existing clear paths strengthened. Coverage is
59 of 64 (92.2%) with 996 direct attachments (+20). Every formerly
qualifying function still qualifies and no surviving direct attachment
was deleted. The five prior shortfalls remain; this is a feature cycle,
not a claimed further reduction in the below-target count.
Cycle 18 separates an explicit native clear request from empty text writes;
all 996 direct contract attachments and the five shortfalls are retained.
Cycle 19 strengthens the native swap transaction to 27 direct contracts
(+6 net), bringing the production/development total to 1002. The prior
Boolean swap result contract is replaced by a typed transient receipt
or None; GUI command dispatch still returns Boolean outcomes. The
five remaining shortfalls are unchanged. Five additional, separately
counted Deal postconditions validate two real successive swaps in tests.
Cycle 20 adds five explicit test-only mixed-swap postconditions. The
production inventory and all five remaining shortfalls are unchanged.
Cycle 21 promotes Editor.contents from eight to fifteen direct contracts
by making bounded native byte reads available to ordinary Copy. The
seven new domain checks cover tuple shape, both exact integer endpoints,
nonnegative start, native upper bound and forward/empty orientation.
The existing five output checks now refer to the requested extent.
This reduces shortfalls from five to four (20%) without adding new
production functions. All original 118 negative controls and previous
sequence contracts remain unchanged.
Cycle 22 separates observable native startup from the library-owned
event loop. The new start_application function has 19 direct contracts;
main retains its current five-contract integer-return API pending owner
approval to remove the compatibility wrapper. Paste gains a transient
receipt and six direct outcome checks replacing its Boolean-result
check (+5 net). Exact integer enum conversion gains two contracts and
native enum lookup gains four. Total increases by 30 to 1039 direct
production/development attachments, with 61 of 65 functions qualifying
and four remaining shortfalls. Their aggregate gap falls from 40 to 34
(15%). All previously qualifying functions still meet the target.

Cycle 23 eliminates the five-contract modifier getter by using Python's
built-in property and operator.attrgetter directly. Its public read-only
attribute and native object identity remain intact; the precise descriptor
signature is declared only in the type stub. It is not a newly exempt
application function. The route's existing modifier-domain precondition
and original route witnesses remain. Copy/Cut gains nine direct receipt
postconditions replacing its Boolean check (+8 net); its public command
outcome remains Boolean. Three independent exception-reason contracts
strengthen the two enum adapters. The total is 1045 (+6 net), counting
the five removed getter attachments explicitly. All 61 previously
qualifying functions still qualify. There are 64 executable named
functions, three shortfalls instead of four (25% reduction), and the
aggregate deficit is 21 instead of 34 (38.2% reduction).


Cycle 24 adds a shared verified_text_write policy with 18 direct
contracts and uses it before committing Cut/Copy and both swap scopes.
Swap has an explicit selected-only flag, three new preconditions and
six new receipt postconditions (+9, to 36). Its prior four-argument
form remains usable for whole/explicit ranges. Whole-tab swaps
continue ignoring selections; selected swaps observe the native
selection union before, after reading and after writing. A
changed union aborts the edit, even if the selection originally
covered the whole document. Existing byte and tab guards continue to
apply. The native enum lookup adds four contracts and achieves 15:
a backward-compatible optional expected integer is applied to the
actual zero-valued modifier and no-focus constants. The legacy
SIP member must retain its exact named attribute type, and a
failed numeric invariant has its own ValueError reason. The main
function adds two process preconditions and a native C integer
status check (+3). Its integer-return API remains intact.
There are 1079 direct contracts (+34), 63 of 65 functions meeting
the target, and two remaining shortfalls (33.3% reduction);
the combined deficit declines from 21 to 14 (33.3%).


Cycle 25 adds two mouse-only zoom commands and a single executable
function, scratchpad_zoom.change_zoom, with 16 direct contracts (four
preconditions, twelve postconditions). Editor construction gains
one native initial-offset postcondition. The zoom evidence
checks the actual one-point step or native limit, native document
identity, length, modification status, byte encoding, editability,
undo policy, oriented selections, main selection, selection mode
and unchanged base style size. All 63 previously qualifying
functions still qualify; 64 of 66 now meet the target. There are
1096 direct production/development attachments (+17). The two
remaining shortfalls and combined deficit of 14 are unchanged.

Cycle 26 extends the developer-only report parser for Bandit and Radon.
Three additional direct postconditions check Bandit's error list and
minimum file metrics count, and independently count Radon's reported
C-F ranks. There are 1099 direct production/development contracts and
64 of 66 functions at 15+. No new functions or shortfalls are added.

Cycle 27 replaces eleven private, numbered predicate dictionaries with
fixed-position typed tuples. All 172 existing direct decorators across
the three affected modules were compared after resolving the original
and new table references: predicate ASTs, order and messages are identical.
The 138 predicate declarations represented actual checks, not dead code.
All twelve input and four output predicates of the shared process runner
are independently challenged in the tests. It also declares its I/O
effects, for 17 direct Deal attachments. Existing functions and contracts
are retained: 65 of 67 functions meet 15+, with 1116 direct contracts and
the same two documented eight-contract shortfalls.


Cycle 28 converts the remaining 33 numbered predicate dictionaries
(102 fields) in native, window and editor contracts into immutable
fixed-arity typed tuples; 197 existing decorator references were
checked against the original predicate ASTs and messages. The shared
delete-tab predicate replaces one duplicate expression without
removing either contract attachment. Two new report-evidence functions
each declare 13 individually explained postconditions, one effects
contract and one exception contract. The source/runtime audit now
covers 69 named functions, 67 at 15+, and 1146 direct contracts; the
same two eight-contract shortfalls remain. Installed analyzer modules
run with Python isolated mode; the local startup test uses -E so that
it can still import the working tree. The existing process receipt
contract verifies the mode and full argv.

Cycle 29 separates native MIME observation from clipboard mutation,
and shares the same immutable source-target verification across the
read and write boundaries of a swap. The MIME observer applies the
same 21 direct contracts as the outer transfer boundary to its own
receipt; the swap target observer has ten preconditions, five
postconditions and one effects declaration. The 37 new attachments
are checks at actual callable boundaries, not 37 newly independent
semantic properties. All 1146 parent decorators retain their exact ASTs
and order. There are now 1183 direct contracts and 69 of 71 functions
meet 15+. Two eight-contract shortfalls remain. New native regression
tests cover empty/missing MIME observations and changed swap targets.

Cycle 30 adds one direct report-schema observation boundary:
first_record_issue identifies the first non-mapping entry or the first
non-textual key within a mapping. Its list-domain precondition, 13
postconditions and effects declaration preserve first-failure ordering
and require actual in-bounds integer coordinates. The original
report_value still validates the supported kinds, exact integer counts,
nonblank configuration, result identity, and error class. All 1183
parent decorator ASTs and their order are unchanged; the 15 new
attachments yield 1198, with 70 of 72 functions meeting 15+. Each new
pre/postcondition has a direct negative witness. The two eight-contract
shortfalls remain. The 300 original seeded interval inputs and their
original per-case assertions are preserved; a new systematic test covers
all 1089 ordered pairs of byte endpoints.

Cycle 31 adds a mandatory runtime check of the trusted module roster
even if Deal's optional runtime checking is disabled, and a 600-second
timeout per analyzer. The independent Deal precondition remains intact.
The three new test methods challenge the unwrapped launcher, actual
child timeout evidence, and gate continuation under injected timeouts.
All 1198 direct attachments and their order remain AST-identical; the
72 executable named production/development functions, 70 qualifying
functions, and two eight-contract shortfalls are unchanged.

Cycle 32 adds the native window topmost toggle with 20 direct contracts,
two constructor invariants for initial topmost state, and two zoom-reset
contracts. The old zoom step predicate now applies to step mode, and the
new reset postcondition requires offset zero. All 1198 existing direct
decorator ASTs and their relative order are unchanged; existing window
methods move to scratchpad_window.py with the public Scratchpad alias
retained in scratchpad.py. The new total is 1222, with 71 of 73 functions
meeting the target and neither existing shortfall padded.

Cycle 33 adds two report-verification functions with 17 and 16 direct
contracts. Their receipts preserve actual per-file metric vectors and
independent classification counts; their checks require exact requested
file identities, reconciled totals, no reported errors and no skipped
or suppressed checks. Every parent decorator and test method is retained.
There are 1255 direct attachments, 73 of 75 functions at 15+, and the
same two eight-contract shortfalls. The new postconditions have individual
negative witnesses.

Cycle 34 derives an independent Python AST inventory of Radon's outer
functions, classes and methods and reconciles it with the raw CLI
record identities. Three new functions contribute 49 direct attachments:
15 for source inventory, 17 for measured records and exact grades, and
17 for complete scope and count evidence. All 1255 parent decorators
and all 223 parent test-method ASTs remain unchanged. With 1304
attachments, 76 of 78 functions meet the target; the two documented
shortfalls remain. Positive live CLI and negative witness tests challenge
the new verification boundary. This is not an independent calculation
of Radon's complexity scores or a mathematical proof of correctness.

Cycle 35 adds 16 direct attachments to a new diagnostic-summary
function. It retains the actual Pylint/BasedPyright diagnostic category
sequence and both independent category-count vectors, rejects unknown
categories and inconsistent individual counts, and preserves the actual
reported file/module tally. A matching aggregate is no longer sufficient.
All 1304 parent decorator ASTs and 232 parent test-method ASTs remain
unchanged. With 1320 direct attachments, 77 of 79 functions meet the
target. The two documented shortfalls remain unresolved.

Cycle 36 adds the unique_json_object decoder hook (15 direct attachments:
five preconditions, seven postconditions, one effects declaration, one
exception declaration and one exception reason). It preserves ordered
decoded names and original member values, and rejects duplicate names
before any dictionary result can be published, including nested objects
and escaped-equivalent names. Twelve new input/output predicate witnesses
and an exception-reason witness challenge the actual Deal boundary; the
explicit check remains active without Deal. All 1320 parent decorator
ASTs and all 239 parent test-method ASTs remain unchanged. With 1335
direct attachments, 78 of 80 functions meet the 15+ target. The same
two eight-contract shortfalls remain; no new exemption is introduced.

Cycle 37 extends the audit to the complete recursive authored Python
scope. The new inventory function has 15 direct contracts. The Pylint/
Prospector multi-tool fixture builder has 18, Bandit fixture builder
has 16, Radon fixture builder has 15, and the recursive source-discovery
regression itself has 15 distinct observed-scope checks. Runtime Deal
introspection confirmed those counts. The source-scope contract now
rejects generated components rather than requiring the former root/
direct-tests-only layout. All other 1334 parent production decorator
ASTs are unchanged. All 249 previous test methods remain; four change
only their Deal exception import alias. The 10 existing test sequence
contracts remain. No test method is automatically exempt.

Cycle 38 consolidates both kinds of native swap regression in one test
module and both observers in tests/swap_context.py. Preserve the ten
original outcome predicates and collect the live tab identities, active
index, titles, inactive bytes and selection intervals, per-tab zoom,
toolbar shortcut mode, editor shortcut modes, native topmost flag and
undo policy before, between and after actual swaps. The two observers
share the ten additional preservation predicates. A separate snapshot
observer validates its ten output fields and five native preconditions.
The three 15-contract regression methods record actual validator
acceptance/rejection coverage, not asserted success flags. Each new
preservation predicate has independent bad intermediate and bad final
witnesses, the ten snapshot output validators accept real observations
and reject altered ones, and the five snapshot prerequisites are
individually challenged with valid native inputs.

## Fifteen-contract target reached

| Function | Pre | Ensure | Has | Raises | Reason | Total |
|---|---:|---:|---:|---:|---:|---:|
| `scratchpad_window.Scratchpad.__init__` | 3 | 16 | 0 | 0 | 0 | 19 |
| `scratchpad_window.Scratchpad._activate_tab` | 15 | 0 | 0 | 0 | 0 | 15 |
| `scratchpad_window.Scratchpad._build_toolbar` | 4 | 13 | 0 | 0 | 0 | 17 |
| `scratchpad_window.Scratchpad._configure_tabs` | 3 | 12 | 0 | 0 | 0 | 15 |
| `scratchpad_window.Scratchpad._create_tab` | 3 | 12 | 0 | 0 | 0 | 15 |
| `scratchpad_window.Scratchpad._delete_tab` | 3 | 12 | 0 | 0 | 0 | 15 |
| `scratchpad_window.Scratchpad._perform` | 5 | 12 | 0 | 0 | 0 | 17 |
| `scratchpad_window.Scratchpad._rename_tab` | 6 | 11 | 0 | 0 | 0 | 17 |
| `scratchpad_window.Scratchpad.editor` | 6 | 9 | 0 | 0 | 0 | 15 |
| `scratchpad_window.Scratchpad.perform` | 6 | 12 | 0 | 0 | 0 | 18 |
| `scratchpad_window.Scratchpad.refresh_buttons` | 3 | 14 | 0 | 0 | 0 | 17 |
| `scratchpad_window.Scratchpad.set_shortcuts_enabled` | 4 | 12 | 0 | 0 | 0 | 16 |
| `scratchpad_window.Scratchpad._toggle_always_on_top` | 5 | 15 | 0 | 0 | 0 | 20 |
| `scratchpad.start_application` | 5 | 13 | 1 | 0 | 0 | 19 |
| `scratchpad_bandit.bandit_metrics` | 7 | 8 | 1 | 1 | 0 | 17 |
| `scratchpad_bandit.bandit_evidence` | 2 | 12 | 1 | 1 | 0 | 16 |
| `scratchpad_clipboard.clipboard_transfer` | 4 | 16 | 1 | 0 | 0 | 21 |
| `scratchpad_clipboard.observe_clipboard` | 4 | 16 | 1 | 0 | 0 | 21 |
| `scratchpad_clipboard.verified_text_write` | 3 | 13 | 1 | 1 | 0 | 18 |
| `scratchpad_contract_audit.contract_rows` | 1 | 13 | 1 | 0 | 0 | 15 |
| `scratchpad_core.complement` | 7 | 6 | 1 | 1 | 0 | 15 |
| `scratchpad_core.merge_ranges` | 4 | 11 | 0 | 0 | 0 | 15 |
| `scratchpad_core.normalize` | 1 | 12 | 1 | 1 | 0 | 15 |
| `scratchpad_core.selection_bytes` | 8 | 5 | 1 | 1 | 0 | 15 |
| `scratchpad_core.typing_carets` | 7 | 10 | 1 | 1 | 0 | 19 |
| `scratchpad_core.union_ranges` | 5 | 9 | 1 | 1 | 0 | 16 |
| `scratchpad_diagnostics.approved_flake8` | 2 | 12 | 1 | 1 | 0 | 16 |
| `scratchpad_diagnostics.approved_pylint` | 2 | 11 | 1 | 1 | 0 | 15 |
| `scratchpad_diagnostics.callback_line` | 1 | 12 | 1 | 1 | 0 | 15 |
| `scratchpad_editor.Editor.__init__` | 4 | 14 | 0 | 0 | 0 | 18 |
| `scratchpad_editor.Editor._route_key_event` | 4 | 13 | 0 | 0 | 0 | 17 |
| `scratchpad_editor.Editor.apply_palette` | 3 | 12 | 0 | 0 | 0 | 15 |
| `scratchpad_editor.Editor.delete_character` | 4 | 14 | 0 | 0 | 0 | 18 |
| `scratchpad_editor.Editor.contents` | 10 | 5 | 0 | 0 | 0 | 15 |
| `scratchpad_editor.Editor.eventFilter` | 2 | 13 | 0 | 0 | 0 | 15 |
| `scratchpad_editor.Editor.length` | 3 | 12 | 0 | 0 | 0 | 15 |
| `scratchpad_editor.Editor.move_cursor` | 5 | 12 | 0 | 0 | 0 | 17 |
| `scratchpad_editor.Editor.ranges` | 3 | 12 | 0 | 0 | 0 | 15 |
| `scratchpad_editor.Editor.raw_ranges` | 3 | 12 | 0 | 0 | 0 | 15 |
| `scratchpad_editor.Editor.replace_ranges` | 7 | 9 | 0 | 0 | 0 | 16 |
| `scratchpad_editor.Editor.set_ranges` | 5 | 11 | 0 | 0 | 0 | 16 |
| `scratchpad_editor.Editor.type_text` | 5 | 13 | 0 | 0 | 0 | 18 |
| `scratchpad_geometry_contracts.carets_in_document` | 11 | 4 | 1 | 1 | 0 | 17 |
| `scratchpad_geometry_contracts.contains_inputs` | 9 | 5 | 1 | 0 | 0 | 15 |
| `scratchpad_geometry_contracts.disjoint` | 10 | 5 | 1 | 1 | 0 | 17 |
| `scratchpad_geometry_contracts.middle_segments` | 8 | 5 | 1 | 1 | 0 | 15 |
| `scratchpad_geometry_contracts.no_fabricated_coverage` | 9 | 5 | 1 | 1 | 0 | 16 |
| `scratchpad_json.unique_json_object` | 5 | 7 | 1 | 1 | 1 | 15 |
| `scratchpad_key_helpers._shortcut` | 2 | 12 | 1 | 0 | 0 | 15 |
| `scratchpad_keys.accepts_text` | 3 | 14 | 1 | 1 | 0 | 19 |
| `scratchpad_keys.is_keypad_navigation` | 5 | 8 | 1 | 1 | 0 | 15 |
| `scratchpad_keys.route_key` | 7 | 11 | 1 | 1 | 0 | 20 |
| `scratchpad_native_contracts.within` | 4 | 9 | 1 | 1 | 0 | 15 |
| `scratchpad_qt.native_enum_member` | 5 | 5 | 1 | 1 | 3 | 15 |
| `scratchpad_process.run_python_module` | 12 | 4 | 1 | 0 | 0 | 17 |
| `scratchpad_quality.analysis_files` | 0 | 15 | 1 | 0 | 0 | 16 |
| `scratchpad_quality.main` | 3 | 12 | 1 | 0 | 0 | 16 |
| `scratchpad_quality.run_analyzer` | 14 | 1 | 1 | 0 | 0 | 16 |
| `scratchpad_report_values.first_record_issue` | 1 | 13 | 1 | 0 | 0 | 15 |
| `scratchpad_radon.radon_source_blocks` | 1 | 13 | 1 | 0 | 0 | 15 |
| `scratchpad_radon.radon_report_blocks` | 1 | 14 | 1 | 1 | 0 | 17 |
| `scratchpad_radon.radon_evidence` | 4 | 11 | 1 | 1 | 0 | 17 |
| `scratchpad_report_values.report_value` | 1 | 10 | 1 | 1 | 2 | 15 |
| `scratchpad_reports.prospector_evidence` | 0 | 13 | 1 | 1 | 0 | 15 |
| `scratchpad_reports.radon_count` | 0 | 13 | 1 | 1 | 0 | 15 |
| `scratchpad_reports.report_counts` | 5 | 12 | 1 | 1 | 0 | 19 |
| `scratchpad_reports.validate_summary` | 6 | 11 | 1 | 1 | 0 | 19 |
| `scratchpad_route_contracts.validate_route` | 0 | 18 | 1 | 1 | 0 | 20 |
| `scratchpad_specifications.active` | 4 | 9 | 1 | 1 | 0 | 15 |
| `scratchpad_specifications.body_matches` | 3 | 11 | 1 | 1 | 0 | 16 |
| `scratchpad_specifications.content_lines` | 1 | 12 | 1 | 1 | 0 | 15 |
| `scratchpad_specifications.range_check` | 3 | 11 | 1 | 0 | 0 | 15 |
| `scratchpad_transactions._copy_selection` | 15 | 12 | 0 | 0 | 0 | 27 |
| `scratchpad_transactions._paste` | 14 | 11 | 0 | 0 | 0 | 25 |
| `scratchpad_summary.diagnostic_summary` | 2 | 12 | 1 | 1 | 0 | 16 |
| `scratchpad_transactions.perform_selection_action` | 11 | 4 | 0 | 0 | 0 | 15 |
| `scratchpad_transactions.observe_swap_target` | 10 | 5 | 1 | 0 | 0 | 16 |
| `scratchpad_transactions.swap` | 19 | 17 | 0 | 0 | 0 | 36 |
| `scratchpad_zoom.change_zoom` | 5 | 13 | 0 | 0 | 0 | 18 |

### Test functions and fixtures currently reaching 15+

| Function | Direct contracts |
|---|---:|
| `tests.test_bandit_scope.sample_report` | 16 |
| `tests.test_quality.radon_fixture` | 15 |
| `tests.test_quality.valid_reports` | 18 |
| `tests.test_quality.QualityTests.test_analysis_files_recursive_scope` | 15 |
| `tests.swap_context.capture_swap_context` | 15 |
| `tests.swap_context.observe_round_trip` | 15 |
| `tests.swap_context.observe_mixed_swap` | 15 |
| `tests.test_swap_contracts.SwapContractTests.test_round_trip_contract_negative_witnesses` | 15 |
| `tests.test_swap_contracts.SwapContractTests.test_context_snapshot_negative_witnesses` | 15 |
| `tests.test_swap_contracts.MixedSwapTests.test_mixed_swap_contract_negative_witnesses` | 15 |


## Remaining shortfalls (15+ target not reached)

Every function below 15 is listed with its current count, remaining
gap and reason. These are unresolved shortfalls, not permanent waivers.
Further meaningful consolidation is preferable to invented restrictions.
The strict project audit lists all 306 unresolved test callables individually;
the table below records the two original production shortfalls.

| Function | Current | Missing to 15 | Limitation |
|---|---:|---:|---:|
| `scratchpad.main` | 8 | 7 | Compatibility entry point verifies process argument shape, main thread and native C-integer status, but arbitrary session state and exit codes cannot be predicted. |
| `scratchpad_key_helpers.enum_value` | 8 | 7 | Exact integer protocol, native flag bits, underlying integer identity and wrong-payload exception reason; padding would obscure the library conversion. |

## Production/development executable inventory

| Module | Named functions | 15+ | Below 15 | Contracts |
|---|---:|---:|---:|---:|
| `scratchpad` | 2 | 1 | 1 | 27 |
| `scratchpad_bandit` | 2 | 2 | 0 | 33 |
| `scratchpad_clipboard` | 3 | 3 | 0 | 60 |
| `scratchpad_contract_audit` | 1 | 1 | 0 | 15 |
| `scratchpad_core` | 6 | 6 | 0 | 95 |
| `scratchpad_diagnostics` | 3 | 3 | 0 | 46 |
| `scratchpad_editor` | 13 | 13 | 0 | 210 |
| `scratchpad_geometry_contracts` | 5 | 5 | 0 | 80 |
| `scratchpad_json` | 1 | 1 | 0 | 15 |
| `scratchpad_key_helpers` | 2 | 1 | 1 | 23 |
| `scratchpad_keys` | 3 | 3 | 0 | 54 |
| `scratchpad_native_contracts` | 1 | 1 | 0 | 15 |
| `scratchpad_process` | 1 | 1 | 0 | 17 |
| `scratchpad_qt` | 1 | 1 | 0 | 15 |
| `scratchpad_quality` | 3 | 3 | 0 | 48 |
| `scratchpad_radon` | 3 | 3 | 0 | 49 |
| `scratchpad_report_values` | 2 | 2 | 0 | 30 |
| `scratchpad_reports` | 4 | 4 | 0 | 68 |
| `scratchpad_route_contracts` | 1 | 1 | 0 | 20 |
| `scratchpad_specifications` | 4 | 4 | 0 | 61 |
| `scratchpad_summary` | 1 | 1 | 0 | 16 |
| `scratchpad_transactions` | 5 | 5 | 0 | 119 |
| `scratchpad_window` | 13 | 13 | 0 | 216 |
| `scratchpad_zoom` | 1 | 1 | 0 | 18 |
| **Total** | 81 | 79 | 2 | 1350 |

The original source/runtime audit covers all root-level production and
development functions. Cycle 37 additionally runs the strict source
audit on all 60 recursively discovered .py files, including tests,
nested functions and future nested directories. Its individual
shortfall log is included in the validation archive. Ten type-only
.pyi signatures (in two .pyi files) are declaration-only, checked for
ellipsis bodies and linted separately. Anonymous predicate expressions
retain source explanations; they are not named definitions.
Library-generated NamedTuple and dataclass methods are not authored.

## Source explanation coverage

All authored Python files, type stubs, documentation and configuration
have a purpose header. Every named function/declaration, anonymous
predicate and individual contract has an adjacent explaining comment.
The automated test checks the locations, not the truth of the English
comments. The unmodified standardized license text and binary screenshot
are not Python/source-comment artifacts.

| File | Named functions or declarations | Predicate lambdas | Individual Deal decorators |
|---|---:|---:|---:|
| `scratchpad.py` | 2 | 1 | 27 |
| `scratchpad_bandit.py` | 2 | 29 | 33 |
| `scratchpad_clipboard.py` | 3 | 34 | 60 |
| `scratchpad_compat.py` | 0 | 0 | 0 |
| `scratchpad_contracts.py` | 0 | 0 | 0 |
| `scratchpad_contracts.pyi` | 3 | 0 | 0 |
| `scratchpad_contract_audit.py` | 1 | 14 | 15 |
| `scratchpad_core.py` | 6 | 85 | 95 |
| `scratchpad_diagnostics.py` | 3 | 40 | 46 |
| `scratchpad_editor.py` | 13 | 0 | 210 |
| `scratchpad_editor_contracts.py` | 0 | 39 | 0 |
| `scratchpad_editor_invariants.py` | 0 | 73 | 0 |
| `scratchpad_geometry.py` | 0 | 0 | 0 |
| `scratchpad_geometry_contracts.py` | 5 | 71 | 80 |
| `scratchpad_json.py` | 1 | 13 | 15 |
| `scratchpad_key_helpers.py` | 2 | 20 | 23 |
| `scratchpad_keys.py` | 3 | 48 | 54 |
| `scratchpad_native_contracts.py` | 1 | 36 | 15 |
| `scratchpad_process.py` | 1 | 16 | 17 |
| `scratchpad_qt.py` | 1 | 13 | 15 |
| `scratchpad_quality.py` | 3 | 45 | 48 |
| `scratchpad_radon.py` | 3 | 44 | 49 |
| `scratchpad_report_values.py` | 2 | 27 | 30 |
| `scratchpad_reports.py` | 4 | 60 | 68 |
| `scratchpad_route_contracts.py` | 1 | 18 | 20 |
| `scratchpad_specifications.py` | 4 | 54 | 61 |
| `scratchpad_summary.py` | 1 | 14 | 16 |
| `scratchpad_swap_evidence.py` | 0 | 28 | 0 |
| `scratchpad_transactions.py` | 5 | 13 | 119 |
| `scratchpad_types.py` | 0 | 0 | 0 |
| `scratchpad_types.pyi` | 7 | 0 | 0 |
| `scratchpad_window.py` | 13 | 0 | 216 |
| `scratchpad_window_contracts.py` | 0 | 71 | 0 |
| `scratchpad_window_invariants.py` | 0 | 76 | 0 |
| `scratchpad_zoom.py` | 1 | 16 | 18 |
| `tests/__init__.py` | 0 | 0 | 0 |
| `tests/test_bandit_scope.py` | 9 | 15 | 16 |
| `tests/test_clipboard.py` | 22 | 0 | 0 |
| `tests/test_contract_scope.py` | 18 | 0 | 0 |
| `tests/test_contracts.py` | 24 | 0 | 0 |
| `tests/test_copy_contracts.py` | 6 | 0 | 0 |
| `tests/test_deletion.py` | 18 | 0 | 0 |
| `tests/test_editor_input.py` | 12 | 0 | 0 |
| `tests/test_json_evidence.py` | 10 | 0 | 0 |
| `tests/test_native_reads.py` | 6 | 0 | 0 |
| `tests/test_new_contracts.py` | 19 | 0 | 0 |
| `tests/test_paste_contracts.py` | 6 | 0 | 0 |
| `tests/test_process.py` | 9 | 0 | 0 |
| `tests/test_qt_compat.py` | 13 | 0 | 0 |
| `tests/test_quality.py` | 25 | 46 | 48 |
| `tests/test_radon_scope.py` | 10 | 0 | 0 |
| `tests/test_scratchpad.py` | 17 | 0 | 0 |
| `tests/test_startup.py` | 6 | 0 | 0 |
| `tests/test_summary_evidence.py` | 8 | 0 | 0 |
| `tests/swap_context.py` | 3 | 40 | 45 |
| `tests/test_swap_contracts.py` | 10 | 35 | 45 |
| `tests/test_swap_scope.py` | 8 | 0 | 0 |
| `tests/test_tabs.py` | 24 | 0 | 0 |
| `tests/test_topmost.py` | 5 | 0 | 0 |
| `tests/test_verified_write.py` | 3 | 0 | 0 |
| `tests/test_zoom.py` | 10 | 0 | 0 |
| `tests/widget_fixture.py` | 15 | 0 | 0 |
| **Total** | 407 | 1134 | 1504 |

The source-comment inventory includes 154 direct test-side Deal decorators;
1350 direct contracts apply to production/development functions.

## Why the predicates matter

- Normalization: byte representation, LF-only output, distinct leading
  and trailing boundaries, horizontal trimming per line, blank/nonblank
  behavior, interior line count, and preservation of first, intermediate
  and final line bodies/indentation.
- Union: explicit empty-caret policy, input coordinate domain, valid output
  shape and orientation, canonical ordering, input coverage, no invented
  covered bytes, and endpoint provenance. The coverage check uses an
  independent event sweep, not a second call to the merger.
- Complement: canonical valid domain, legal output intervals, sorted
  separation, disjointness, and partition of the exact document length.
- Extraction: input geometry, bytes, total length/no inserted separator,
  and separately checking first, last and intermediate segments.
- Typing: canonical edit locations and sizes; extent, count, collapse,
  first caret placement and relative positions of later carets after edits;
  the typed plan record, exact integer final length, and independent
  accounting for retained source bytes and inserted bytes.
- Keyboard input: Unicode controls and surrogate code points, modifier
  representation, ordinary/shifted typing, native and emulated AltGr,
  blocked letter combinations, and excluded modifiers.
- Keypad identification: portable Qt keypad flags, XKB platform and native
  input domains, Num Lock aliases, keypad navigation symbols, compatible
  physical scan-code fallbacks, and rejection of unrelated native codes.
- Routing: the keyboard event record and its field domains; explicit
  single decision; separate disabled,
  enabled, repeat, native-navigation, native-edit, permitted-text and
  blocked-event cases. A separate arrow contract consumes disabled physical
  arrow events regardless of modifiers, payload or repeat. Another
  consumes classified keypad navigation aliases before text fallback.
  Route payload validity now distinguishes allowed commands, exact native
  message identifiers, insertable text and the payload-free ignore sentinel.
- Native boundaries: separately verify cut, copy, delete and swap enablement
  against active ranges, native EOF/last-line geometry, merged endpoint
  provenance and the actual style-zero font, size and colors.
- Interval specification: distinct shape, exact-integer and separation
  modes; empty/singleton cases and malformed ranges are handled explicitly.
- Shortcut lookup: each of the nine declared native command bindings has
  an exact key/modifier/result condition and an independent negative witness.
- Analyzer report values: exact built-in nonnegative counts, nonblank text,
  JSON object string keys, diagnostic-list element shape, identity and
  specific invalid-value exceptions. The source inventory rejects path
  aliases, external resolved paths and ambiguous command/diagnostic names.
- Clipboard observations: distinguish no MIME formats, nontext-only and
  text, preserve valid UTF-8, and retain observed bytes and write verification
  in one immutable result without a second clipboard read. A failed write
  or differing non-Windows bytes cannot be reported as successful; Windows
  may accept only CRLF/LF transport equivalence.
- Active native page: verify tab ownership and thread affinity, native
  index consistency, widget subtree, UTF-8 coordinates, writability, disabled
  undo and drop rejection. A direct inner dispatcher call rejects unknown
  command names rather than relying only on the toolbar's validation.
- Aggregate analyzer gate: retain source paths, the callback location,
  ordered per-tool Boolean outcomes and the process status. Validate that
  no failed or missing tool can yield a successful declared result.
- Clear clipboard: native QClipboard.clear removes every advertised
  MIME format; an empty string with remaining formats does not establish
  successful clearing. Empty outgoing text uses setText instead; exact
  empty text read-back verifies the write without requiring absent MIME
  formats. The distinct clear request still verifies absence of formats.
- Clear tab: a successful command leaves an empty native document and
  a single collapsed caret at zero. It reuses the contracted replacement
  routine and does not close the tab or write to the clipboard.
- Rename tab: preserve the active-page identity across the native modal
  dialog, require a nonblank unique title, trim surrounding whitespace
  and escape literal ampersands to prevent Qt tab mnemonics. Native
  membership, thread, liveness, shortcut mode and accepted title state
  are checked at the concrete boundary. Invalid/cancelled names do not
  change the tab; tests also cover a reentrant active-page switch.
- Analyzer exceptions: reject ambiguous AST callback locations and require
  canonical positive Flake8 line/column numbers and exact diagnostic text.

Checks deliberately distinguish different failure modes. They are not a
claim of formal logical independence: some constraints may imply others
in combination (and overlapping protection is sometimes useful). No
contract simply calls the function under contract as its own oracle or
asserts a constant true condition. Case-specific implications are checked
with violating cases belonging to their relevant domain.

## Contract limitations

Deal's runtime validator machinery suspends nested validation. New direct
contracts on predicate helpers therefore protect independent calls to
those helpers, but do not recursively execute while an outer Deal
contract is running. The new direct-call tests and selected false-result
witnesses address this limitation. The original 118 predicate witnesses
are retained; the contracts added in later cycles are **not** all
individually challenged by unique negative witnesses. Neither the
inventory nor those tests establish formal correctness or mathematical
independence of every predicate.

Effect and exception declarations complement the preconditions and
postconditions. Native GUI state is not claimed pure: the new native
state checks declare global state access. The development tool declares
filesystem reads and subprocess/report I/O where relevant. No predicate
reads or writes clipboard contents or performs an editor command. Pure
geometry specifications may perform extra work in direct checks, and
contract enforcement can add runtime overhead.

For native adapters, malformed direct calls may be rejected by Deal
before reaching Qt. Previously public type-only protocol classes are now
static declarations, not importable runtime protocol objects. The
application's GUI is retained. Cycle 15 retires the historical
palette_color import in favor of QScintilla's native QColor overload;
the other documented editor imports are retained. The three interval
specifications use range_check with an explicit mode, the developer
report-value helpers use report_value with a type selector, and redundant
private helpers were removed. Cycle 16 replaces the native Clipboard
constructor/read/write wrappers with one stateless clipboard_transfer
callable returning ClipboardResult, and the development gate main returns
GateResult with an exit_code field. Cycle 18 extends ClipboardRequest to
include the literal "clear"; bytes retain plain-text write semantics,
including empty bytes. The CLI exit status is unchanged.
These are intentional Python API changes; see README.md for migration.

## Two successive whole-tab swaps

Let D and C be the original tab and clipboard bytes and N the existing
normalization. For two successful Swap Clipboard commands on the same
unchanged tab, with no other clipboard change between them:

| State | Tab | Clipboard (normalized transport) |
|---|---|---|
| Before | D | C |
| First | N(C) | N(D) |
| Second | N(D) | N(C) |

The six success-receipt postconditions in `scratchpad_transactions.swap`
check an explicit outcome, verified textual write evidence, original
selected bytes, the exact outgoing normalized clipboard value (allowing
only Windows LF/CRLF transport equivalence), and the exact resulting
document including all unselected bytes. An additional precondition
requires a replacement range; even the empty whole tab uses (0, 0).
The old Boolean result contract is replaced with the receipt type
contract, so the net increase is six production contracts.

In `tests/test_swap_contracts.py`, `observe_round_trip` executes the
actual GUI dispatcher twice with no intervening mutation and records
the three observed native states. Its five Deal postconditions require
both commands to succeed, verify the two directions of the first
exchange, and verify restoration of both original normalized values
on the second exchange. All five are challenged independently through
Deal's real introspection interface, including a claimed successful
second exchange with a missing original document or clipboard.
A deliberately faulty dispatcher also reports success without executing
the second swap; the decorated pair observer rejects it at runtime. Each
new production predicate has a corresponding negative witness. Tests
cover both empty states, ASCII, Unicode, NUL, normalization and both
shortcut modes. Same-tab reentrant edits cause the original replacement
to abort; the outgoing clipboard write may already have occurred.

The runtime receipt only lives for one command and is not retained by
the window. Production contracts therefore verify each real exchange
locally; the explicit two-command contracts run in the regression suite,
not as an automatic second click or retained cross-click text history.
The property is conditional on successful exchanges, no intervening
change and the documented normalization; it is not a guarantee of OS
clipboard atomicity or exact recovery of trimmed whitespace.

## Swap Selected followed by Swap Clipboard

This mixed operation is not a two-whole-swap involution. With tab
`testtset`, final `tset` selected and an empty clipboard, the first
operation leaves `test` in the tab and `tset` in the clipboard;
the second leaves `tset` in the tab and `test` in the clipboard.

The test-only `observe_mixed_swap` callable clicks the two real toolbar
buttons and processes pending GUI events before recording the actual
document and clipboard after each. Five Deal postconditions require an
initial selection and text, exact selected replacement preserving
unselected bytes, first clipboard contents matching the original
selected union, second document matching that normalized union, and
second clipboard matching the normalized intermediate tab. Each
predicate has its own negative witness. The case where the tab remains
`test` after the second button is explicitly rejected.

Offscreen testing of this exact sequence on the original cycle-19 code
passed for both bindings. The owner subsequently confirmed that the
real-desktop sequence worked and requested the explicit Deal contracts
regardless. No production exchange behavior or runtime contract count
was changed. The two-command postconditions run in the regression
suite; the application verifies each individual exchange instead of
retaining a previous-command text snapshot.

## Bounded native byte reads (cycle 21)

`Editor.contents()` retains its entire-document semantics; a supplied
`(start, end)` tuple reads the half-open native byte span. The range
operates on bytes, not Unicode character indices, so even a split UTF-8
sequence is returned exactly rather than decoded or normalized. Seven
additional, individually challenged preconditions protect the native
read domain. The extent-specific output predicates check immutable
bytes, exact length, first/last bytes and intersected line endings.
These are not an exhaustive per-byte proof; the integration regression
compares every possible span of representative NUL, CRLF, Unicode and
empty documents with Python slicing and checks unchanged selection
and modification state.

The raw base widget invokes Scintilla's SCI_GETTEXTRANGE via the
QScintilla overload with a writable bytearray. The bound callback
annotation describes the verified native argument type, not a type
checker suppression. A buffer includes one extra synthetic terminator,
which is excluded without stripping document NUL bytes. The native
returned byte count is checked; bounds are also enforced in the body
when Deal is disabled. Ordinary Copy reads only selected spans. Cut
and swap still need full-document snapshots for stale-offset
protection; a same-tab edit during a Cut clipboard write now aborts
the deletion, though the clipboard may already have been written.

## Native startup, paste and enum contracts (cycle 22)

`start_application(arguments)` initializes and shows a fresh window and
returns a tuple of the actual QApplication and Scratchpad. Keep both
objects alive while calling the native event loop. Five preconditions
require a single process application, main thread, reusable argument
sequence, nonempty arguments and a textual executable. Thirteen
postconditions inspect actual startup state, including the Qt singleton,
top-level visibility, thread, argument filtering, one empty tab, default
title and shortcut mode, and native clipboard backend. The direct
effects declaration completes the 19-contract boundary. Tests in fresh
subprocesses challenge each predicate and exercise the real Qt loop.
The original `main()` continues to return Qt's integer status; it
delegates to startup without counting the callee's contracts as direct
attachments. No filename, command option or external content is loaded.

Paste now reads the original source document and caret before calling
the potentially reentrant clipboard backend. It aborts when the source
tab, selected union, caret or text changes. If successful, its private
return is a transient PasteReceipt, with public button/dispatch behavior
still Boolean. Six direct checks require the correct receipt type,
nonempty normalized text, a valid original caret, exact selected or
caret-only byte reconstruction, and the actual final caret following
insertion. Both mutually exclusive byte cases have negative witnesses.
The extra full-document snapshots are a correctness/overhead tradeoff;
no clipboard or document history is retained after dispatch.

`enum_value` uses Python's operator.index for native and integer payloads
and produces an exact built-in int, including Boolean-valued integer
enums. It independently checks Qt5 combined flag bit patterns.
`native_enum_member` accepts Python Enum or integer-derived native types
and checks actual named members; a Python enum's declared aliases may
resolve to the same member, but a post-definition nonmember attribute
may not impersonate a member. Both helpers declare no external effects.
These direct checks increase their coverage to seven and nine,
respectively. The typed modifier accessor and event-loop wrapper remain
below the target, with no manufactured constraints or exemptions.

### Cycle 23: library modifier descriptor, enum errors and cut evidence

The prior modifier property contained only a cast and returned the
stored native object. The library's property(attrgetter("modifiers"))
now implements that immutable attribute with no application getter.
A type-only generic descriptor protocol expresses class/instance access
without an untyped or ignored result. The contract-scope audit removes
the deleted getter, not a still-executable definition. Tests challenge
the real binding, property identity/read-only behavior and routing.

Native enum lookup now reads Python's declared __members__ table
directly, preserving aliases and the existing errors for missing or
non-member names. Two Deal reason validators independently classify
AttributeError and TypeError. The integer conversion verifies the
underlying integer via int.__int__ instead of relying on a possibly
overridden equality or coercion method, and specifies the explicit
non-integer-payload TypeError. All three new reason predicates have
valid and invalid witnesses; the earlier seven/nine direct contracts
are retained or refined rather than duplicated.

Copy and Cut return a transient CopyReceipt internally. The nine
postconditions separately check the type, verified textual read-back,
exact selected extent, normalization (including Windows CRLF),
whether cut evidence is present, its original selected bytes and
exact remaining native document, and the final caret. The prior
Boolean predicate is replaced, leaving 27 direct contracts. Copy uses
only bounded reads and carries no complete document snapshot. Cut
aborts if the tab, document or selected union changes during clipboard
write or if the write observation cannot verify the exact normalized
selected text. A clipboard write may already have occurred before
the cut is rejected. Cut adds a full post-edit byte snapshot for
the receipt; nothing is retained across commands. New negative
witnesses challenge each predicate, and native integration tests
verify disconnected Unicode/NUL edits, moved selection, contradictory
write evidence and Windows newline equivalence. No new command,
external dependency or analyzer exception is introduced.


### Cycle 24: scoped native swaps and shared write acceptance

The clipboard's verified flag is not by itself sufficient to
authorize mutation when using an injected or stale backend. The new
verified_text_write(expected, observation) policy is a read-only
decision over one actual transfer record. Three domain checks cover
the expected bytes, UTF-8 validity and record type; thirteen outcome
predicates distinguish Boolean results, explicit write verification,
byte read-back, each MIME/newline flag, contradictory empty and
binary-only observations, exact matches, ordinary mismatches, and
Windows newline-only representation differences. Pure effects and
no exceptions complete the 18 contracts. Each of the thirteen
outcome checks has an independent negative witness; the three
preconditions also have separate witnesses. Cut/Copy and Swap now
reuse this actual decision rather than duplicating read-back logic.
The previous native transfer and receipt contracts remain independent
checks rather than delegating their verification to the new policy.

The new selected flag distinguishes selected-only and whole/explicit
range exchange; it defaults to False so prior four-argument calls
still work. The selected-only target must be the live nonempty
selected union, even if that union covers the whole tab. A tuple
captures replacement offsets, and the original ranges, current page
and bytes are rechecked after both transfers. The selected path
also observes the native union at entry, after read and after write;
the whole path does not read selection state. Selected swaps abort
on observed reentrant changes, with no document replacement; a
clipboard write may already have occurred. The additional six
receipt checks tie selection evidence to the requested scope and
original target, compare both observed unions, require valid UTF-8
clipboard input, and verify the native final caret. These checks
do not establish OS-atomicity or detect a transient change that is
reversed entirely between observations. The old two-click and
mixed-swap witnesses are unmodified. Contradictory observed writes
and invalid incoming UTF-8 now fail before mutating the document.

The enum adapter retains its single-member API and supports an
optional exact integer invariant. Startup uses this for NoModifier
and NoFocus, which must be zero; other named members remain
generic. The four new checks cover the optional parameter, actual
legacy named attribute type, underlying numeric value and correct
ValueError classification. The older legacy numeric result check
uses int.__int__ rather than possibly overloaded equality. The
implementation uses the standard Enum membership table and
operator.index, preserves aliases and never substitutes a made-up
member. The actual native adapter reaches 15 meaningful direct
contracts, while a separate batch-lookup redesign was not needed.

The compatibility main() function adds the direct main-thread and
argument-sequence preconditions that protect native application
construction, as well as a result check using ctypes.c_int to
require representability at the actual native integer width. The
library owns the arbitrary event-loop state and status. All three
new contracts have separate witnesses within a fresh native
subprocess; the API and native exit behavior are unchanged.


## Verification

The static-analysis refactors retain the original predicate messages and
relative order. In cycle 4 the repository owner approved two changes to
the Python helper interfaces: routing consumes a KeyEvent record, and
typing_carets returns a TypingPlan. Each original route witness now wraps
the exact event values in a record; each original typing postcondition
witness wraps its original caret result in a plan. Deal's static
extractor and the runtime audit identify all 134 contracts. AST
comparison after reversing just the record-field migration confirmed
the original inline predicates are unchanged; the named caret-bound
predicate still computes the expected document extent independently.
All 114 original witnesses were compared by value and are preserved.
Four new independently challenged predicates check the event/plan shape,
exact integer final length and final-length accounting. See
[STATIC_ANALYSIS.md](STATIC_ANALYSIS.md). The tab feature leaves all eight
contracted functions, predicate definitions and all 118 negative controls
byte-identical to cycle 4. No new independent pure policy function was
introduced; the tab work is native widget and I/O orchestration.

Cycle 5 retains all 134 contracts, original predicate messages and
relative order, and all 118 original negative controls (both witness
tables are AST-identical). Only the private exact-type and bulk integer
helpers changed, using standard-library identity and iteration utilities.
A new public-contract regression rejects integer subclasses, enums and
class-spoofing proxies. The typed audit interfaces describe Deal
introspection and native validators, not additional application policy
functions; they fall under the documented test-code exception.

Cycle 6 leaves all eight contracted functions, predicate helpers,
contract-audit tests and the 118 original negative controls byte-identical
to cycle 5. The compatibility import and developer-only quality gate
introduce no new substantive scratchpad application policy.

Cycle 7 centralizes three Qt enum lookups in a trivial library adapter
(native_enum_member). It uses getattr and isinstance and rejects
missing or wrong-type members; a separate 15-contract specification of
the library operation would duplicate Python and Qt behavior. This is
within the documented trivial-wrapper exception. The new integration
regressions verify native values/types, lookup failures and identity of
all historical Qt binding re-exports. No new independent pure editor
policy is introduced. All 134 contracts and 118 original negative
controls are retained; the only substitutions in policy and witness
references are aliases for the corresponding native enum values.

Cycle 8 changes only developer analysis execution and analysis-report
verification, within the documented verification-tool exception.
The eight contracted application functions, 134 contracts, application
tests and 118 original individual negative controls are byte-identical
to cycle 7. The six new gate regressions test actual report validation
and failure handling rather than adding artificial Deal contracts to
the development wrapper.

Cycle 9 replaces byte newline handling and some intermediate selection
lists with standard-library byte operations and itertools. All 134
decorators, 111 predicate lambdas and 118 original negative controls
retain identical syntax trees; no contract is added, removed or weakened.
Two extra property regressions and three source-scope/comment regressions
join the existing tests. See [STATIC_ANALYSIS.md](STATIC_ANALYSIS.md)
for measured results and limitations.

Cycle 10 adds 280 real contracts to 46 native adapters and shared helpers
without changing any of the eight original policy function ASTs, original
predicate dictionaries or the two original negative-witness tables.
Four additional tests audit page-local closures, reject invalid native
edit/command inputs, reject invalid helper inputs, and directly challenge
a native result contract. Original tests are retained.

Cycle 11 replaces all 35 native chain decorators with individual
annotations, and removes four unused lifecycle factories. The existing
53 non-closure functions' ordered runtime contract types, messages,
effect markers and exception declarations (409 attachments) match
the parent revision; the five-contract page closure remains unchanged
and is audited on real tabs. All eight original policy function files
and the 118 original negative witnesses remain byte-identical. The
typed native predicate table values and protected application bodies
remain AST-equivalent except for the explicit stable logging namespace
after moving the native editor to `scratchpad_editor.py`. The historical
`scratchpad.Editor`, `scratchpad.Clipboard` and `scratchpad.palette_color`
imports remain available. Three additional regressions reject grouped
decorators, a wrong toolbar layout and each missing toolbar control.

Run the test suite with a normal Python interpreter and installed Deal.
The audit checks the contract inventory and names, verifies every one of
the 43 preconditions rejects a deliberately invalid argument set, and
challenges each of the 75 postconditions with a deliberately incorrect
result via Deal's public introspection API. It also verifies the eight
effect and eight exception declarations. Valid cases are exercised by
deterministic randomized interval tests, exhaustive short byte-string
normalization, modifier combinations, and real widget regressions.
A finite test suite is not a mathematical proof of correctness.

Cycle 14 removes seven net named adapters/specifications; all remaining
named functions now resolve directly through the runtime audit. The
route payload boundary, native selection-button behavior, EOF and
displayed font/color state are exercised by the expanded 120-test suite.
This cycle adds independently checked lower/upper endpoints of the
oriented interval sequence. Existing 118 original witnesses remain;
additional false-result tests challenge selected new predicates.

Cycle 15 preserves the original 118 witnesses byte-for-byte, and all
surviving function contract-count floors and diagnostic labels. The
126-test suite passes on both Qt bindings. It exhaustively compares
the compiled insertable-text character policy with Python Unicode
categories at every code point, tests every shortcut and native color
conversion, and adds direct range, report-value, source-path and
clipboard validation witnesses. These checks do not prove that every
contract is logically independent or individually falsified in tests.

Cycle 16 retains the 118 original pure-policy witness cases byte-for-byte.
The updated 130-test suite challenges inconsistent clipboard observations,
foreign current pages, read-only native pages, missing analyzer outcomes
and incorrect aggregate exit statuses. Integration tests check one MIME
observation per transfer and protect edits from tab switches during
transfers. All 55 previously qualifying functions remain above the floor;
duplicate capability predicates are consolidated rather than counted twice.
The tests do not establish mathematical independence or formal correctness.

Cycle 17 adds the contracted rename boundary and three new direct
postconditions on existing command/clipboard paths. New tests exercise
real dialog acceptance, rejected/cancelled titles, reentrant page
changes, collision-free default names, literal ampersands, native
clipboard clear verification and isolated clear-tab behavior. Direct
negative witnesses challenge accepted title and clear-verification
postconditions. These finite exercises do not establish logical
independence or correctness of every predicate.


### Cycle 25: per-tab zoom evidence

The native editor owns its display offset. The shared toolbar dispatches
exactly one SCI_ZOOMIN or SCI_ZOOMOUT to the active editor; the native
messages stop at offsets -10 and +20. The transient receipt is checked
against the actual widget and carries document/selection metadata, not a
copy of the document. This avoids a document-length-proportional read for
a view change; capturing and checking selections costs work proportional
to their count. Byte-length, document identity and modification checks
alone do not prove byte-for-byte equality, so native integration tests
also compare complete Unicode/NUL contents, oriented selections, clipboard
state, actual displayed line height, independent tab offsets and new-tab
defaults. The tests challenge every new result predicate individually
with invalid evidence, the Boolean direction precondition and the
constructor initial-offset predicate. Keyboard punctuation and the
shortcut toggle are tested in both modes. Existing native widget
lifetime/thread/application preconditions are reused, not newly invented.
