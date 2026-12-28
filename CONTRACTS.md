<!-- Inventory, purpose and audit scope of the project's Deal contracts. -->

# Design-by-contract inventory

## Current contract policy (cycle 13, 2026-12-28)

The owner requests **15 or more meaningful, non-tautological,
non-duplicate Deal contracts per executable named production and
development function**. In response to a specific question about very
small functions, the owner authorized eliminating redundant helpers
using library code, applying 15+ wherever meaningful, and explicitly
identifying remaining blockers rather than padding counts.

This cycle is a substantial but **incomplete** migration to that target.
Every executable named function remains covered by direct, individually
commented Deal decorators; no function is exempt from all contracts.
The residual shortfalls below are not a permanent five-contract tier.
Tests compare source declarations to runtime Deal introspection and
reject unclassified functions, decreases below recorded floors, exact
duplicate decorator expressions and duplicate diagnostic labels.
Distinct expressions and labels do not prove semantic independence.

| Status | Functions | Pre | Ensure | Has | Raises | Reason | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| 15+ target reached | 42 | 266 | 390 | 19 | 17 | 0 | 692 |
| Unresolved shortfalls | 37 | 85 | 128 | 22 | 17 | 1 | 253 |
| **Total** | 79 | 351 | 518 | 41 | 34 | 1 | 945 |

Relative to cycle 12 (84 functions, 14 at 15+, 685 contracts),
five genuinely redundant executable helpers were eliminated, 28 surviving
functions moved to 15+, and the coverage increased from 16.7% to 53.2%.
The total increased by 260 direct attachments. Native and library
operations are used rather than artificial forwarding functions.

## Fifteen-contract target reached

| Function | Pre | Ensure | Has | Raises | Reason | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| `scratchpad.Scratchpad.__init__` | 4 | 13 | 0 | 0 | 0 | 17 |
| `scratchpad.Scratchpad._activate_tab` | 15 | 0 | 0 | 0 | 0 | 15 |
| `scratchpad.Scratchpad._build_toolbar` | 4 | 13 | 0 | 0 | 0 | 17 |
| `scratchpad.Scratchpad._configure_tabs` | 3 | 12 | 0 | 0 | 0 | 15 |
| `scratchpad.Scratchpad._create_tab` | 3 | 12 | 0 | 0 | 0 | 15 |
| `scratchpad.Scratchpad._delete_tab` | 3 | 12 | 0 | 0 | 0 | 15 |
| `scratchpad.Scratchpad._perform` | 4 | 11 | 0 | 0 | 0 | 15 |
| `scratchpad.Scratchpad.perform` | 4 | 12 | 0 | 0 | 0 | 16 |
| `scratchpad.Scratchpad.set_shortcuts_enabled` | 4 | 12 | 0 | 0 | 0 | 16 |
| `scratchpad_core.complement` | 7 | 6 | 1 | 1 | 0 | 15 |
| `scratchpad_core.merge_ranges` | 4 | 11 | 0 | 0 | 0 | 15 |
| `scratchpad_core.normalize` | 1 | 12 | 1 | 1 | 0 | 15 |
| `scratchpad_core.selection_bytes` | 8 | 5 | 1 | 1 | 0 | 15 |
| `scratchpad_core.typing_carets` | 7 | 10 | 1 | 1 | 0 | 19 |
| `scratchpad_core.union_ranges` | 5 | 9 | 1 | 1 | 0 | 16 |
| `scratchpad_editor.Editor.__init__` | 4 | 13 | 0 | 0 | 0 | 17 |
| `scratchpad_editor.Editor._route_key_event` | 4 | 13 | 0 | 0 | 0 | 17 |
| `scratchpad_editor.Editor.delete_character` | 4 | 14 | 0 | 0 | 0 | 18 |
| `scratchpad_editor.Editor.eventFilter` | 2 | 13 | 0 | 0 | 0 | 15 |
| `scratchpad_editor.Editor.move_cursor` | 5 | 12 | 0 | 0 | 0 | 17 |
| `scratchpad_editor.Editor.raw_ranges` | 3 | 12 | 0 | 0 | 0 | 15 |
| `scratchpad_editor.Editor.replace_ranges` | 7 | 9 | 0 | 0 | 0 | 16 |
| `scratchpad_editor.Editor.set_ranges` | 5 | 11 | 0 | 0 | 0 | 16 |
| `scratchpad_editor.Editor.type_text` | 5 | 13 | 0 | 0 | 0 | 18 |
| `scratchpad_geometry_contracts.carets_in_document` | 11 | 4 | 1 | 1 | 0 | 17 |
| `scratchpad_geometry_contracts.contains_inputs` | 9 | 5 | 1 | 0 | 0 | 15 |
| `scratchpad_geometry_contracts.disjoint` | 10 | 5 | 1 | 1 | 0 | 17 |
| `scratchpad_geometry_contracts.middle_segments` | 8 | 5 | 1 | 1 | 0 | 15 |
| `scratchpad_geometry_contracts.no_fabricated_coverage` | 9 | 5 | 1 | 1 | 0 | 16 |
| `scratchpad_keys.accepts_text` | 3 | 14 | 1 | 1 | 0 | 19 |
| `scratchpad_keys.is_keypad_navigation` | 5 | 8 | 1 | 1 | 0 | 15 |
| `scratchpad_keys.route_key` | 7 | 11 | 1 | 1 | 0 | 20 |
| `scratchpad_native_contracts.within` | 4 | 9 | 1 | 1 | 0 | 15 |
| `scratchpad_quality.run_analyzer` | 14 | 1 | 1 | 0 | 0 | 16 |
| `scratchpad_reports.approved_pylint` | 2 | 11 | 1 | 1 | 0 | 15 |
| `scratchpad_reports.report_counts` | 5 | 11 | 1 | 1 | 0 | 18 |
| `scratchpad_reports.validate_summary` | 6 | 9 | 1 | 1 | 0 | 17 |
| `scratchpad_specifications.content_lines` | 1 | 12 | 1 | 1 | 0 | 15 |
| `scratchpad_transactions._copy_selection` | 15 | 4 | 0 | 0 | 0 | 19 |
| `scratchpad_transactions._paste` | 14 | 6 | 0 | 0 | 0 | 20 |
| `scratchpad_transactions.perform_selection_action` | 12 | 4 | 0 | 0 | 0 | 16 |
| `scratchpad_transactions.swap` | 16 | 6 | 0 | 0 | 0 | 22 |

## Remaining shortfalls (15+ target not reached)

The following table records **every** function still below 15, its exact
current count, missing count, and the reason further independent contracts
were not introduced in this cycle. These are not waivers of all contracts.
Some may be resolved through future refactoring or better domain models.

| Function | Current | Missing to 15 | Limitation |
|---|---:|---:|---|
| `scratchpad.Scratchpad._button_action` | 5 | 10 | Qt clicked(bool) adapter; direct partial passes an extra argument. |
| `scratchpad.Scratchpad._button_arrow` | 5 | 10 | Qt clicked(bool) adapter; the native editor owns movement semantics. |
| `scratchpad.Scratchpad._create_tab.is_active` | 5 | 10 | One page identity comparison; no independent data or state transition. |
| `scratchpad.Scratchpad.editor` | 5 | 10 | One native current-widget lookup; only identity, liveness and thread checks. |
| `scratchpad.Scratchpad.refresh_buttons` | 14 | 1 | Only selection and tab-deletion enablement are changed; further checks would constrain unrelated state. |
| `scratchpad.main` | 5 | 10 | External Qt event loop; arbitrary session state and return codes cannot be predicted. |
| `scratchpad_editor.Clipboard.__init__` | 5 | 10 | One native clipboard acquisition; no clipboard payload is read. |
| `scratchpad_editor.Clipboard.read` | 5 | 10 | External clipboard may change; rereading it would create a race. |
| `scratchpad_editor.Clipboard.write` | 6 | 9 | External clipboard write and verification; subsequent reads may race with owners. |
| `scratchpad_editor.Editor.apply_palette` | 11 | 4 | Native foreground/background settings; unrelated editor state is not color semantics. |
| `scratchpad_editor.Editor.contents` | 8 | 7 | Native byte snapshot; arbitrary valid bytes cannot be restricted further. |
| `scratchpad_editor.Editor.length` | 12 | 3 | One byte-count getter; no independent mutation or prestate. |
| `scratchpad_editor.Editor.ranges` | 9 | 6 | Canonical range snapshot; remaining checks would repeat coverage and geometry. |
| `scratchpad_editor.palette_color` | 6 | 9 | Native palette getter with exact RGB result; no additional independent color policy. |
| `scratchpad_key_helpers._ordinary_text` | 6 | 9 | One text-membership decision, including control-character cases. |
| `scratchpad_key_helpers._same_ascii_letter` | 7 | 8 | Two input characters and one case-insensitive ASCII comparison. |
| `scratchpad_key_helpers._shortcut` | 6 | 9 | One lookup of a declared keyboard binding; no separate output fields. |
| `scratchpad_key_helpers.enum_value` | 5 | 10 | Exact native enum conversion; no independent application policy. |
| `scratchpad_keys.KeyEvent.modifier_flags` | 5 | 10 | One bitmask extraction; constraining unknown future bits is unsafe. |
| `scratchpad_keys._valid_route` | 6 | 9 | Small tagged-result shape predicate; extra checks would repeat tag and payload tests. |
| `scratchpad_native_contracts.utf8` | 7 | 8 | One native decoding validity decision; no restrictions on valid Unicode beyond actual encoding. |
| `scratchpad_qt.native_enum_member` | 5 | 10 | Qt5/Qt6 compatibility lookup; arbitrary extra enum constraints are unjustified. |
| `scratchpad_quality.analysis_files` | 11 | 4 | File inventory has ordering, extension and scope checks; additional filters risk omitting files. |
| `scratchpad_quality.main` | 6 | 9 | External analyzer orchestration and reporting; subprocess outcomes are not predictable. |
| `scratchpad_reports.approved_flake8` | 8 | 7 | Exact diagnostic text and location; no second independent result. |
| `scratchpad_reports.callback_line` | 9 | 6 | One AST lookup of the mandatory callback; no independent results beyond location. |
| `scratchpad_reports.report_count` | 6 | 9 | Counts cannot admit fabricated diagnostic data; only report shape and count are observable. |
| `scratchpad_reports.report_object` | 5 | 10 | Runtime narrowing of an arbitrary report to an object; no domain fields guaranteed. |
| `scratchpad_specifications.active` | 8 | 7 | Filter nonempty intervals only; no sorting or normalization requirement. |
| `scratchpad_specifications.first_body` | 6 | 9 | First line body transformation; no independent data outside the line. |
| `scratchpad_specifications.integers` | 7 | 8 | One exact-type predicate on endpoints; no numeric bounds implied. |
| `scratchpad_specifications.last_body` | 6 | 9 | Last line body transformation; no independent data outside the line. |
| `scratchpad_specifications.middle_bodies` | 6 | 9 | Interior line transformation; preserves line ordering without extra policy. |
| `scratchpad_specifications.pairs` | 5 | 10 | One structural predicate for endpoint pairs; no semantics for unrelated objects. |
| `scratchpad_specifications.separate` | 9 | 6 | Ordered interval-separation predicate; no independent extra data. |
| `scratchpad_window_contracts._selection_buttons_match` | 6 | 9 | One enablement agreement predicate; other toolbar state is separate. |
| `scratchpad_window_contracts._tab_modes` | 7 | 8 | Window mode agreement predicate across native tabs; no extra mutation. |

## Complete executable inventory

| Module | Named functions | 15+ | Below 15 | Contracts |
|---|---:|---:|---:|---:|
| `scratchpad` | 15 | 9 | 6 | 180 |
| `scratchpad_core` | 6 | 6 | 0 | 95 |
| `scratchpad_editor` | 17 | 9 | 8 | 211 |
| `scratchpad_geometry_contracts` | 5 | 5 | 0 | 80 |
| `scratchpad_key_helpers` | 4 | 0 | 4 | 24 |
| `scratchpad_keys` | 5 | 3 | 2 | 65 |
| `scratchpad_native_contracts` | 2 | 1 | 1 | 22 |
| `scratchpad_qt` | 1 | 0 | 1 | 5 |
| `scratchpad_quality` | 3 | 1 | 2 | 33 |
| `scratchpad_reports` | 7 | 3 | 4 | 78 |
| `scratchpad_specifications` | 8 | 1 | 7 | 62 |
| `scratchpad_transactions` | 4 | 4 | 0 | 77 |
| `scratchpad_window_contracts` | 2 | 0 | 2 | 13 |
| **Total** | 79 | 42 | 37 | 945 |

The audit covers every named executable function in the root-level
production/development Python modules. The type-only declarations are
in .pyi stubs. Tests and anonymous predicate specifications remain
outside the executable function count as previously specified by the
owner, but retain source explanations. The local active-tab callback is
introspected using two actual native pages rather than a source-only count.

## Source explanation coverage

All authored Python files, type stubs, documentation and configuration
have a purpose header. Every named function/declaration, anonymous
predicate and individual contract has an adjacent explaining comment.
The automated test checks the locations, not the truth of the English
comments. The unmodified standardized license text and binary screenshot
are not Python/source-comment artifacts.

| File | Named functions or declarations | Predicate lambdas | Individual Deal decorators |
|---|---:|---:|---:|
| `scratchpad.py` | 15 | 3 | 180 |
| `scratchpad_compat.py` | 0 | 0 | 0 |
| `scratchpad_contracts.py` | 0 | 0 | 0 |
| `scratchpad_contracts.pyi` | 3 | 0 | 0 |
| `scratchpad_core.py` | 6 | 85 | 95 |
| `scratchpad_editor.py` | 17 | 0 | 211 |
| `scratchpad_editor_contracts.py` | 0 | 32 | 0 |
| `scratchpad_editor_invariants.py` | 0 | 60 | 0 |
| `scratchpad_geometry.py` | 0 | 0 | 0 |
| `scratchpad_geometry_contracts.py` | 5 | 71 | 80 |
| `scratchpad_key_helpers.py` | 4 | 18 | 24 |
| `scratchpad_keys.py` | 5 | 55 | 65 |
| `scratchpad_native_contracts.py` | 2 | 53 | 22 |
| `scratchpad_qt.py` | 1 | 4 | 5 |
| `scratchpad_quality.py` | 3 | 30 | 33 |
| `scratchpad_reports.py` | 7 | 64 | 78 |
| `scratchpad_specifications.py` | 8 | 47 | 62 |
| `scratchpad_transactions.py` | 4 | 0 | 77 |
| `scratchpad_types.py` | 0 | 0 | 0 |
| `scratchpad_types.pyi` | 8 | 0 | 0 |
| `scratchpad_window_contracts.py` | 2 | 55 | 13 |
| `scratchpad_window_invariants.py` | 0 | 61 | 0 |
| `tests/__init__.py` | 0 | 0 | 0 |
| `tests/test_clipboard.py` | 15 | 0 | 0 |
| `tests/test_contract_scope.py` | 15 | 0 | 0 |
| `tests/test_contracts.py` | 18 | 0 | 0 |
| `tests/test_deletion.py` | 17 | 0 | 0 |
| `tests/test_editor_input.py` | 12 | 0 | 0 |
| `tests/test_new_contracts.py` | 6 | 0 | 0 |
| `tests/test_qt_compat.py` | 3 | 0 | 0 |
| `tests/test_quality.py` | 15 | 0 | 0 |
| `tests/test_scratchpad.py` | 17 | 0 | 0 |
| `tests/test_tabs.py` | 16 | 0 | 0 |
| `tests/widget_fixture.py` | 14 | 0 | 0 |
| **Total** | 238 | 638 | 945 |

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
application's GUI and existing documented public editor imports are
retained. Internal transaction functions now live in scratchpad_transactions;
redundant private helpers were removed.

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
