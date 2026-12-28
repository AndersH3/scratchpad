<!-- Inventory, purpose and audit scope of the project's Deal contracts. -->

# Design-by-contract inventory

The repository owner requires **at least 15 meaningful Deal contracts per
applicable nontrivial application-policy function and at least five per
concrete application adapter or smaller helper**. Protocol declarations,
contract-only validators, Deal forwarding machinery and verification
tooling retain explicitly named exceptions. The following inventory uses
Deal's actual runtime introspection API, not just source decorator counts.

## Fifteen-contract policy tier (unchanged)

| Module / function | Preconditions | Postconditions (ensure) | Effects | Exceptions | Total |
|---|---:|---:|---:|---:|---:|
| core / `normalize` | 1 | 12 | 1 | 1 | 15 |
| core / `union_ranges` | 5 | 9 | 1 | 1 | 16 |
| core / `complement` | 7 | 6 | 1 | 1 | 15 |
| core / `selection_bytes` | 8 | 5 | 1 | 1 | 15 |
| core / `typing_carets` | 7 | 10 | 1 | 1 | 19 |
| keys / `accepts_text` | 3 | 14 | 1 | 1 | 19 |
| keys / `is_keypad_navigation` | 5 | 8 | 1 | 1 | 15 |
| keys / `route_key` | 7 | 11 | 1 | 1 | 20 |
| **Total** | **43** | **75** | **8** | **8** | **134** |

Effects are empty `deal.has()` declarations (no allowed declared effects);
exceptions are empty `deal.raises()` declarations (no exceptions expected for
valid inputs). Each addresses a different aspect than the input and output
checks. Deal's effect checking has a limited runtime scope; it is not a
proof of the absence of every possible side effect.

## Five-contract adapter/helper tier (cycle 11)

46 concrete functions carry 5–9 contracts each. Cycle 10 originally
attached many through Deal's `chain` API; cycle 11 makes every
individual declaration visible directly above its protected function,
with an adjacent explanatory comment. For example,
`Scratchpad._build_toolbar` has four explicit preconditions and three
explicit postconditions. Predicates remain in typed shared modules;
each decorator creates its own validator instance at definition time.
The bottom-up application order of explicit decorators preserves the
previous chain's execution order. No grouped annotation qualifies for
the source minimum.

| Module / concrete function | Actual contracts |
|---|---:|
| `scratchpad_editor.Clipboard.__init__` | 5 |
| `scratchpad_editor.Clipboard.read` | 5 |
| `scratchpad_editor.Clipboard.write` | 6 |
| `scratchpad_editor.Editor.__init__` | 8 |
| `scratchpad_editor.Editor._route_key_event` | 5 |
| `scratchpad_editor.Editor.apply_palette` | 6 |
| `scratchpad_editor.Editor.contents` | 5 |
| `scratchpad_editor.Editor.delete_character` | 5 |
| `scratchpad_editor.Editor.eventFilter` | 6 |
| `scratchpad_editor.Editor.length` | 5 |
| `scratchpad_editor.Editor.move_cursor` | 5 |
| `scratchpad_editor.Editor.ranges` | 6 |
| `scratchpad_editor.Editor.raw_ranges` | 6 |
| `scratchpad_editor.Editor.replace_ranges` | 8 |
| `scratchpad_editor.Editor.set_ranges` | 7 |
| `scratchpad_editor.Editor.type_text` | 5 |
| `scratchpad.Scratchpad.__init__` | 8 |
| `scratchpad.Scratchpad._activate_tab` | 5 |
| `scratchpad.Scratchpad._build_toolbar` | 7 |
| `scratchpad.Scratchpad._button_action` | 5 |
| `scratchpad.Scratchpad._button_arrow` | 5 |
| `scratchpad.Scratchpad._configure_tabs` | 7 |
| `scratchpad.Scratchpad._copy_selection` | 9 |
| `scratchpad.Scratchpad._create_tab` | 6 |
| `scratchpad.Scratchpad._create_tab.is_active` | 5 |
| `scratchpad.Scratchpad._delete_tab` | 6 |
| `scratchpad.Scratchpad._paste` | 8 |
| `scratchpad.Scratchpad._perform` | 5 |
| `scratchpad.Scratchpad._perform_selection_action` | 7 |
| `scratchpad.Scratchpad._swap` | 9 |
| `scratchpad.Scratchpad.editor` | 5 |
| `scratchpad.Scratchpad.perform` | 5 |
| `scratchpad.Scratchpad.refresh_buttons` | 5 |
| `scratchpad.Scratchpad.set_shortcuts_enabled` | 7 |
| `scratchpad.main` | 5 |
| `scratchpad_editor.palette_color` | 6 |
| `scratchpad_core._active` | 8 |
| `scratchpad_core.merge_ranges` | 7 |
| `scratchpad_key_helpers._native_edit` | 6 |
| `scratchpad_key_helpers._native_navigation` | 7 |
| `scratchpad_key_helpers._ordinary_text` | 6 |
| `scratchpad_key_helpers._same_ascii_letter` | 7 |
| `scratchpad_key_helpers._shortcut` | 6 |
| `scratchpad_key_helpers.enum_value` | 5 |
| `scratchpad_keys.KeyEvent.modifier_flags` | 5 |
| `scratchpad_qt.native_enum_member` | 5 |
| **Five-contract tier total** | **280** |

| Contract tier | Functions | Preconditions | Ensures | Effects | Exception declarations | Total |
|---|---:|---:|---:|---:|---:|---:|
| Original policies | 8 | 43 | 75 | 8 | 8 | 134 |
| Smaller helpers / native adapters | 46 | 167 | 98 | 8 | 7 | 280 |
| **All covered functions** | **54** | **210** | **173** | **16** | **15** | **414** |

Native checks address existing QApplication and owner-thread requirements,
SIP object lifetime, valid byte geometry and command domains; actual
results and native tab/selection/control state are checked when safe.
Native GUI and clipboard adapters are not declared pure. In particular,
no validator reads or writes clipboard payloads, dispatches commands,
processes events or calls the protected operation as its own oracle.
Clipboard transaction ordering and cancellation on tab switch remain
covered by integration tests. The event loop explicitly declares I/O and
global state effects. Deal's marker mechanism is limited and does not
prove arbitrary native state is unchanged.

Smaller pure helper checks cover orientation, range geometry and iterable
consumption (without consuming a one-shot source in a validator), native
enum representation, declared shortcut lookup, Unicode typing and flag
accessor identity. The enum adapters retain their expected errors on
unsupported values. Direct malformed inputs may now raise a Deal
precondition error before they reach Qt or a native edit. Valid input
semantics and public import paths are retained. No arbitrary exception
whitelist is attached to clipboard or widget mutation methods.

## Exhaustive applicability audit (cycle 11)

The source inventory classifies every named root-level function, method
and nested function, including the remaining contract machinery.

| Module | Named functions | 15+ | 5+ | Exceptions | Attached contracts |
|---|---:|---:|---:|---:|---:|
| scratchpad | 21 | 0 | 19 | 2 | 119 |
| scratchpad_editor | 17 | 0 | 17 | 0 | 99 |
| scratchpad_contracts | 5 | 0 | 0 | 5 | 0 |
| scratchpad_core | 20 | 5 | 2 | 13 | 95 |
| scratchpad_key_helpers | 6 | 0 | 6 | 0 | 37 |
| scratchpad_keys | 5 | 3 | 1 | 1 | 59 |
| scratchpad_native_contracts | 7 | 0 | 0 | 7 | 0 |
| scratchpad_qt | 1 | 0 | 1 | 0 | 5 |
| scratchpad_quality | 10 | 0 | 0 | 10 | 0 |
| scratchpad_window_contracts | 6 | 0 | 0 | 6 | 0 |
| **Total** | **98** | **8** | **46** | **44** | **414** |

The [scope regression](tests/test_contract_scope.py) requires each source
function to belong to exactly one tier or explicitly named exemption.
It counts only individual `@deal.pre`, `@deal.ensure`, `@deal.has` and
`@deal.raises` annotations directly attached at each function definition.
It compares these counts with actual runtime Deal introspection.
A dedicated negative control rejects grouped/unknown decorators and
counts only direct recognized declarations. The captured active-page
callback is verified on two independently created real Qt tabs.
This audit also preserves the original 118 negative controls, and tests
representative new invalid-input and incorrect-result cases. It is not
a proof of independence of every predicate, or an exhaustive negative
witness for each of the 280 new attachments.

## Source explanation coverage

Every project-written named Python function and lambda has an adjacent
purpose comment, and each individual Deal declaration has an adjacent
explanation, directly above the function or its individual decorator.

| Python file | Named functions commented | Lambdas commented | Individual Deal declarations commented |
|---|---:|---:|---:|
| `scratchpad.py` | 21 | 2 | 119 |
| `scratchpad_compat.py` | 0 | 0 | 0 |
| `scratchpad_contracts.py` | 5 | 0 | 0 |
| `scratchpad_core.py` | 20 | 76 | 95 |
| `scratchpad_editor.py` | 17 | 0 | 99 |
| `scratchpad_editor_contracts.py` | 0 | 32 | 0 |
| `scratchpad_key_helpers.py` | 6 | 28 | 37 |
| `scratchpad_keys.py` | 5 | 51 | 59 |
| `scratchpad_native_contracts.py` | 7 | 35 | 0 |
| `scratchpad_qt.py` | 1 | 4 | 5 |
| `scratchpad_quality.py` | 10 | 0 | 0 |
| `scratchpad_window_contracts.py` | 6 | 44 | 0 |
| `tests/__init__.py` | 0 | 0 | 0 |
| `tests/test_clipboard.py` | 15 | 0 | 0 |
| `tests/test_contract_scope.py` | 12 | 0 | 0 |
| `tests/test_contracts.py` | 18 | 0 | 0 |
| `tests/test_deletion.py` | 17 | 0 | 0 |
| `tests/test_editor_input.py` | 12 | 0 | 0 |
| `tests/test_qt_compat.py` | 3 | 0 | 0 |
| `tests/test_quality.py` | 14 | 0 | 0 |
| `tests/test_scratchpad.py` | 17 | 0 | 0 |
| `tests/test_tabs.py` | 16 | 0 | 0 |
| `tests/widget_fixture.py` | 14 | 0 | 0 |
| **Total** | **236** | **272** | **414** |

There are now 414 directly attached individual source declarations,
matching the 414 runtime contracts. No contract is counted twice on
the same callable. The 23 Python files and existing project-authored non-Python formats are
checked automatically, including the three Windows batch files and nested
Windows CI workflow. All 40 project-authored non-license text files begin
with a purpose comment. The standard AGPL-3.0 LICENSE is unchanged, not
annotated. The user-provided PNG screenshot is a binary documentation asset
and is outside the text-header audit.
The check verifies comment locations, not the accuracy of every English
explanation. Test and predicate declarations remain documented even
where independently applying Deal would be inappropriate.

The Windows port extends two already-contracted Qt adapters without adding
named production functions: `Clipboard.write` accepts only CRLF/LF equivalence
on the Windows backend; `Editor._route_key_event` recognizes Win32 keypad
arrow-position virtual-key values exclusively on that backend. Regression
tests exercise the changed behavior and reject incorrect clipboard reads
and false positives on other platforms. The existing 414-contract inventory
and 15/5 per-function scope remain in force.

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

## Documented exceptions (cycle 11)

Only the owner-confirmed special categories remain. See the explicit
`EXEMPTIONS` names in the scope test for the machine-enforced inventory.

| Module | Named exceptions | Justification |
|---|---:|---|
| scratchpad | 2 | Local validators for the page callback result, not independently executed policy. |
| scratchpad_contracts | 5 | Protocol declarations and thin checked/typed forwarding of Deal's own API. |
| scratchpad_core | 13 | Contract-only predicates: line-envelope/body, interval shape, exact integer/coverage/disjointness and segment/caret checks. They run while Deal suspends nested validation. |
| scratchpad_keys | 1 | Contract-only route shape predicate. |
| scratchpad_native_contracts | 7 | Clipboard and native-handle protocol methods and four read-only validator utilities; the four previously exempt lifecycle factories were removed. |
| scratchpad_window_contracts | 6 | Read-only window-state validators and native interface protocol methods/properties. |
| scratchpad_quality | 10 | Development-only analyzer orchestration and report validation; not app code. Covered by separate unit tests. |
| **Total** | **44** | All individually named and audited. |

The 138 named test/fixture functions and anonymous predicate lambdas
also fall outside the concrete production tiers; they remain subject
to source-comment coverage. No concrete native clipboard, editor,
tab-management or keyboard helper is still exempt as a mere wrapper.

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
