<!-- Inventory, purpose and audit scope of the project's Deal contracts. -->

# Design-by-contract inventory

## Current contract policy (cycle 12, 2026-12-28)

The repository owner requires **at least fifteen meaningful Deal contracts
on every nontrivial executable production or development policy, and at
least five on every smaller concrete function or adapter**. There are
**zero executable named-function exemptions**. Neither a private name,
validation role, library-facing role nor development-only role excuses
a concrete function from this requirement.

All contracts appear directly on the protected function as individually
commented Deal decorators. The tests compare each declaration count with
the installed library's actual runtime introspection, including the local
active-page callback on two separate native tabs.

| Tier | Functions | Pre | Ensure | Has | Raises | Reason | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| 15+ nontrivial policies | 14 | 86 | 119 | 14 | 13 | 0 | 232 |
| 5+ smaller helpers and adapters | 70 | 215 | 182 | 32 | 23 | 1 | 453 |
| **Total** | 84 | 301 | 301 | 46 | 36 | 1 | 685 |

## Fifteen-contract tier

The original eight editing and keyboard policies retain all 134 contracts
and their 118 negative-control witnesses. Six newly contracted algorithms
verify interval containment, absence of fabricated union length,
disjointness, native endpoint geometry and analyzer report completeness
and counts. Their checks address independent input assumptions and
observable Boolean or report outcomes, not just the number of decorators.

| Function | Pre | Ensure | Has | Raises | Reason | Total |
|---|---:|---:|---:|---:|---:|---:|
| `scratchpad_core.normalize` | 1 | 12 | 1 | 1 | 0 | 15 |
| `scratchpad_core.union_ranges` | 5 | 9 | 1 | 1 | 0 | 16 |
| `scratchpad_core.complement` | 7 | 6 | 1 | 1 | 0 | 15 |
| `scratchpad_core.selection_bytes` | 8 | 5 | 1 | 1 | 0 | 15 |
| `scratchpad_core.typing_carets` | 7 | 10 | 1 | 1 | 0 | 19 |
| `scratchpad_geometry_contracts.contains_inputs` | 9 | 5 | 1 | 0 | 0 | 15 |
| `scratchpad_geometry_contracts.no_fabricated_coverage` | 9 | 5 | 1 | 1 | 0 | 16 |
| `scratchpad_geometry_contracts.disjoint` | 10 | 5 | 1 | 1 | 0 | 17 |
| `scratchpad_keys.accepts_text` | 3 | 14 | 1 | 1 | 0 | 19 |
| `scratchpad_keys.is_keypad_navigation` | 5 | 8 | 1 | 1 | 0 | 15 |
| `scratchpad_keys.route_key` | 7 | 11 | 1 | 1 | 0 | 20 |
| `scratchpad_native_contracts.within` | 4 | 9 | 1 | 1 | 0 | 15 |
| `scratchpad_reports.validate_summary` | 6 | 9 | 1 | 1 | 0 | 17 |
| `scratchpad_reports.report_counts` | 5 | 11 | 1 | 1 | 0 | 18 |

## Five-contract tier

The remaining 70 functions perform smaller checks, native operations or
I/O orchestration. The table contains every such function; for example
`Scratchpad._build_toolbar` retains seven individually commented contracts.

| Function | Pre | Ensure | Has | Raises | Reason | Total |
|---|---:|---:|---:|---:|---:|---:|
| `scratchpad.Scratchpad.__init__` | 4 | 4 | 0 | 0 | 0 | 8 |
| `scratchpad.Scratchpad.editor` | 3 | 2 | 0 | 0 | 0 | 5 |
| `scratchpad.Scratchpad._configure_tabs` | 3 | 4 | 0 | 0 | 0 | 7 |
| `scratchpad.Scratchpad._build_toolbar` | 4 | 3 | 0 | 0 | 0 | 7 |
| `scratchpad.Scratchpad._create_tab` | 3 | 3 | 0 | 0 | 0 | 6 |
| `scratchpad.Scratchpad._create_tab.is_active` | 3 | 2 | 0 | 0 | 0 | 5 |
| `scratchpad.Scratchpad._delete_tab` | 3 | 3 | 0 | 0 | 0 | 6 |
| `scratchpad.Scratchpad._activate_tab` | 5 | 0 | 0 | 0 | 0 | 5 |
| `scratchpad.Scratchpad._button_action` | 5 | 0 | 0 | 0 | 0 | 5 |
| `scratchpad.Scratchpad._button_arrow` | 5 | 0 | 0 | 0 | 0 | 5 |
| `scratchpad.Scratchpad.set_shortcuts_enabled` | 4 | 3 | 0 | 0 | 0 | 7 |
| `scratchpad.Scratchpad.refresh_buttons` | 3 | 2 | 0 | 0 | 0 | 5 |
| `scratchpad.Scratchpad.perform` | 4 | 1 | 0 | 0 | 0 | 5 |
| `scratchpad.Scratchpad._perform` | 4 | 1 | 0 | 0 | 0 | 5 |
| `scratchpad.Scratchpad._perform_selection_action` | 6 | 1 | 0 | 0 | 0 | 7 |
| `scratchpad.Scratchpad._copy_selection` | 8 | 1 | 0 | 0 | 0 | 9 |
| `scratchpad.Scratchpad._paste` | 7 | 1 | 0 | 0 | 0 | 8 |
| `scratchpad.Scratchpad._swap` | 8 | 1 | 0 | 0 | 0 | 9 |
| `scratchpad.main` | 3 | 1 | 1 | 0 | 0 | 5 |
| `scratchpad_core.merge_ranges` | 1 | 6 | 0 | 0 | 0 | 7 |
| `scratchpad_editor.palette_color` | 2 | 4 | 0 | 0 | 0 | 6 |
| `scratchpad_editor.Clipboard.__init__` | 2 | 3 | 0 | 0 | 0 | 5 |
| `scratchpad_editor.Clipboard.read` | 3 | 2 | 0 | 0 | 0 | 5 |
| `scratchpad_editor.Clipboard.write` | 5 | 1 | 0 | 0 | 0 | 6 |
| `scratchpad_editor.Editor.__init__` | 4 | 4 | 0 | 0 | 0 | 8 |
| `scratchpad_editor.Editor.apply_palette` | 3 | 3 | 0 | 0 | 0 | 6 |
| `scratchpad_editor.Editor.length` | 3 | 2 | 0 | 0 | 0 | 5 |
| `scratchpad_editor.Editor.contents` | 3 | 2 | 0 | 0 | 0 | 5 |
| `scratchpad_editor.Editor.raw_ranges` | 3 | 3 | 0 | 0 | 0 | 6 |
| `scratchpad_editor.Editor.ranges` | 3 | 3 | 0 | 0 | 0 | 6 |
| `scratchpad_editor.Editor.set_ranges` | 5 | 2 | 0 | 0 | 0 | 7 |
| `scratchpad_editor.Editor.replace_ranges` | 7 | 1 | 0 | 0 | 0 | 8 |
| `scratchpad_editor.Editor.delete_character` | 4 | 1 | 0 | 0 | 0 | 5 |
| `scratchpad_editor.Editor.type_text` | 5 | 0 | 0 | 0 | 0 | 5 |
| `scratchpad_editor.Editor.move_cursor` | 5 | 0 | 0 | 0 | 0 | 5 |
| `scratchpad_editor.Editor.eventFilter` | 2 | 4 | 0 | 0 | 0 | 6 |
| `scratchpad_editor.Editor._route_key_event` | 4 | 1 | 0 | 0 | 0 | 5 |
| `scratchpad_geometry_contracts.carets_in_document` | 8 | 3 | 1 | 1 | 0 | 13 |
| `scratchpad_geometry_contracts.middle_segments` | 6 | 3 | 1 | 1 | 0 | 11 |
| `scratchpad_key_helpers.enum_value` | 1 | 3 | 0 | 1 | 0 | 5 |
| `scratchpad_key_helpers._ordinary_text` | 1 | 3 | 1 | 1 | 0 | 6 |
| `scratchpad_key_helpers._same_ascii_letter` | 2 | 3 | 1 | 1 | 0 | 7 |
| `scratchpad_key_helpers._shortcut` | 2 | 3 | 1 | 0 | 0 | 6 |
| `scratchpad_key_helpers._native_navigation` | 2 | 3 | 1 | 1 | 0 | 7 |
| `scratchpad_key_helpers._native_edit` | 2 | 3 | 1 | 0 | 0 | 6 |
| `scratchpad_keys._valid_route` | 0 | 4 | 1 | 1 | 0 | 6 |
| `scratchpad_keys.KeyEvent.modifier_flags` | 2 | 1 | 1 | 1 | 0 | 5 |
| `scratchpad_native_contracts.application_exists` | 0 | 4 | 1 | 0 | 0 | 5 |
| `scratchpad_native_contracts.application_thread` | 0 | 4 | 1 | 0 | 0 | 5 |
| `scratchpad_native_contracts.utf8` | 1 | 4 | 1 | 1 | 0 | 7 |
| `scratchpad_qt.native_enum_member` | 3 | 1 | 0 | 1 | 0 | 5 |
| `scratchpad_quality.analysis_files` | 0 | 6 | 1 | 0 | 0 | 7 |
| `scratchpad_quality.run_analyzer` | 6 | 1 | 1 | 0 | 0 | 8 |
| `scratchpad_quality.main` | 3 | 2 | 1 | 0 | 0 | 6 |
| `scratchpad_reports.callback_line` | 1 | 6 | 1 | 1 | 0 | 9 |
| `scratchpad_reports.approved_pylint` | 2 | 6 | 1 | 1 | 0 | 10 |
| `scratchpad_reports.approved_flake8` | 2 | 4 | 1 | 1 | 0 | 8 |
| `scratchpad_reports.report_object` | 0 | 2 | 1 | 1 | 1 | 5 |
| `scratchpad_reports.report_count` | 0 | 4 | 1 | 1 | 0 | 6 |
| `scratchpad_specifications.content_lines` | 1 | 7 | 1 | 1 | 0 | 10 |
| `scratchpad_specifications.first_body` | 2 | 2 | 1 | 1 | 0 | 6 |
| `scratchpad_specifications.last_body` | 2 | 2 | 1 | 1 | 0 | 6 |
| `scratchpad_specifications.middle_bodies` | 2 | 2 | 1 | 1 | 0 | 6 |
| `scratchpad_specifications.pairs` | 1 | 3 | 1 | 0 | 0 | 5 |
| `scratchpad_specifications.exact_int` | 0 | 3 | 1 | 1 | 0 | 5 |
| `scratchpad_specifications.integers` | 2 | 3 | 1 | 1 | 0 | 7 |
| `scratchpad_specifications.separate` | 3 | 4 | 1 | 1 | 0 | 9 |
| `scratchpad_specifications.active` | 3 | 3 | 1 | 1 | 0 | 8 |
| `scratchpad_window_contracts._tab_modes` | 3 | 3 | 1 | 0 | 0 | 7 |
| `scratchpad_window_contracts._selection_buttons_match` | 3 | 2 | 1 | 0 | 0 | 6 |

## Complete executable inventory

| Module | Executable named functions | 15+ | 5+ | Contracts |
|---|---:|---:|---:|---:|
| `scratchpad` | 19 | 0 | 19 | 119 |
| `scratchpad_core` | 6 | 5 | 1 | 87 |
| `scratchpad_editor` | 17 | 0 | 17 | 99 |
| `scratchpad_geometry_contracts` | 5 | 3 | 2 | 72 |
| `scratchpad_key_helpers` | 6 | 0 | 6 | 37 |
| `scratchpad_keys` | 5 | 3 | 2 | 65 |
| `scratchpad_native_contracts` | 4 | 1 | 3 | 32 |
| `scratchpad_qt` | 1 | 0 | 1 | 5 |
| `scratchpad_quality` | 3 | 0 | 3 | 21 |
| `scratchpad_reports` | 7 | 2 | 5 | 73 |
| `scratchpad_specifications` | 9 | 0 | 9 | 62 |
| `scratchpad_window_contracts` | 2 | 0 | 2 | 13 |
| **Total** | **84** | **14** | **70** | **685** |

The machine-enforced `FIFTEEN` and `FIVE` classifications in
[tests/test_contract_scope.py](tests/test_contract_scope.py) cover every
named executable function (including nested functions) in the root-level
production and development modules. A missing function, an unclassified
function, a duplicate lexical name, a grouped decorator in place of
direct contracts, or a mismatch with runtime introspection fails the
test. The exemption register has been deleted.

### What changed relative to the previous 44 exemptions

- The 30 remaining previously exempt executable validators and developer
  functions now have direct, individually commented contracts.
- Three Deal API forwarding functions are removed; the compatibility
  module now exposes the actual installed decorators directly. Its
  adjacent `.pyi` describes their typed interface.
- Two local Boolean predicate helpers are removed: one uses an existing
  shared Boolean predicate and the other is a single anonymous
  page-identity specification. The executable page-local callback
  itself retains five attached contracts.
- Nine previous protocol signatures are moved into actual type-only stub
  declarations: seven structural Qt declarations in `scratchpad_types.pyi`
  and two Deal API declarations in `scratchpad_contracts.pyi`.
  A new type-only declaration describes Deal's exception-reason decorator.
  Stub bodies are ellipses, not executable methods raising
  `NotImplementedError`. A test rejects executable stub function bodies.

The owner explicitly defined the executable audit to exclude test/fixture
functions, which themselves exercise the contracts, and anonymous
predicate specifications, which are the expressions being checked. These
are not exempt concrete application/development functions. They continue
to require explanatory comments. No runtime protocol methods or Deal
forwarding functions are hidden behind an exemption.

## Source explanation coverage

All authored Python files and type stubs have a file purpose header.
Each named function or declaration, lambda specification, and individual
Deal contract has an adjacent explanatory comment. The automated test
checks locations, not the truth of every English comment.

| File | Named functions or declarations | Predicate lambdas | Individual Deal decorators |
|---|---:|---:|---:|
| `scratchpad.py` | 19 | 3 | 119 |
| `scratchpad_compat.py` | 0 | 0 | 0 |
| `scratchpad_contracts.py` | 0 | 0 | 0 |
| `scratchpad_core.py` | 6 | 77 | 87 |
| `scratchpad_editor.py` | 17 | 0 | 99 |
| `scratchpad_editor_contracts.py` | 0 | 32 | 0 |
| `scratchpad_geometry.py` | 0 | 0 | 0 |
| `scratchpad_geometry_contracts.py` | 5 | 63 | 72 |
| `scratchpad_key_helpers.py` | 6 | 28 | 37 |
| `scratchpad_keys.py` | 5 | 55 | 65 |
| `scratchpad_native_contracts.py` | 4 | 61 | 32 |
| `scratchpad_qt.py` | 1 | 4 | 5 |
| `scratchpad_quality.py` | 3 | 18 | 21 |
| `scratchpad_reports.py` | 7 | 59 | 73 |
| `scratchpad_specifications.py` | 9 | 45 | 62 |
| `scratchpad_types.py` | 0 | 0 | 0 |
| `scratchpad_window_contracts.py` | 2 | 55 | 13 |
| `scratchpad_contracts.pyi` | 3 | 0 | 0 |
| `scratchpad_types.pyi` | 7 | 0 | 0 |
| `tests/__init__.py` | 0 | 0 | 0 |
| `tests/test_clipboard.py` | 15 | 0 | 0 |
| `tests/test_contract_scope.py` | 13 | 0 | 0 |
| `tests/test_contracts.py` | 18 | 0 | 0 |
| `tests/test_deletion.py` | 17 | 0 | 0 |
| `tests/test_editor_input.py` | 12 | 0 | 0 |
| `tests/test_new_contracts.py` | 6 | 0 | 0 |
| `tests/test_qt_compat.py` | 3 | 0 | 0 |
| `tests/test_quality.py` | 14 | 0 | 0 |
| `tests/test_scratchpad.py` | 17 | 0 | 0 |
| `tests/test_tabs.py` | 16 | 0 | 0 |
| `tests/widget_fixture.py` | 14 | 0 | 0 |
| **Total** | **239** | **500** | **685** |

The standard license text is not modified, and the PNG is a binary
documentation asset. Configuration, documentation and Windows batch
and workflow files retain their initial purpose comments.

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
are retained unchanged; the 271 added contracts are **not** all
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
application's editing behavior and existing public editor imports are
unchanged; these are source-level maintenance changes.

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
