# Design-by-contract inventory

The project requires **at least 15 meaningful Deal contracts per applicable
nontrivial policy function**. This is not a requirement to pad GUI callbacks,
simple wrappers, or validators with invented checks. The following inventory
is enforced by the tests using the actual Deal introspection API.

| Module / function | Preconditions | Postconditions (ensure) | Effects | Exceptions | Total |
|---|---:|---:|---:|---:|---:|
| core / `normalize` | 1 | 12 | 1 | 1 | 15 |
| core / `union_ranges` | 5 | 9 | 1 | 1 | 16 |
| core / `complement` | 7 | 6 | 1 | 1 | 15 |
| core / `selection_bytes` | 8 | 5 | 1 | 1 | 15 |
| core / `typing_carets` | 7 | 7 | 1 | 1 | 16 |
| keys / `accepts_text` | 3 | 14 | 1 | 1 | 19 |
| keys / `is_keypad_navigation` | 5 | 8 | 1 | 1 | 15 |
| keys / `route_key` | 6 | 11 | 1 | 1 | 19 |
| **Total** | **42** | **72** | **8** | **8** | **130** |

Effects are empty `deal.has()` declarations (no allowed declared effects);
exceptions are empty `deal.raises()` declarations (no exceptions expected for
valid inputs). Each addresses a different aspect than the input and output
checks. Deal's effect checking has a limited runtime scope; it is not a
proof of the absence of every possible side effect.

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
  first caret placement and relative positions of later carets after edits.
- Keyboard input: Unicode controls and surrogate code points, modifier
  representation, ordinary/shifted typing, native and emulated AltGr,
  blocked letter combinations, and excluded modifiers.
- Keypad identification: portable Qt keypad flags, XKB platform and native
  input domains, Num Lock aliases, keypad navigation symbols, compatible
  physical scan-code fallbacks, and rejection of unrelated native codes.
- Routing: event domain; explicit single decision; separate disabled,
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

## Documented exceptions

| Functions or methods | Reason for exception |
|---|---|
| `merge_ranges` | One-shot iterable snapshot adapter to the contracted union. |
| `enum_value` | Single Qt5/Qt6 representation adapter. |
| `_ordinary_text`, `_same_ascii_letter`, `_shortcut`, `_native_navigation`, `_native_edit`, `_valid_route` | Small library/predicate helpers used in the contracted input and routing policies. |
| `_exact_int`, `_content_lines`, `_first_body`, `_last_body`, `_middle_bodies`, `_pairs`, `_integers`, `_separate`, `_active`, `_contains_inputs`, `_no_fabricated_coverage`, `_disjoint`, `_carets_in_document`, `_middle_segments` | Internal contract specification helpers/shared predicates. Some perform nontrivial verification but are not separate public policy functions. Adding runtime contracts recursively to validators is not useful: Deal suspends nested checks while validating. Their outputs are exercised by the deliberate negative controls and property tests. |
| `Clipboard.__init__`, `read`, `write` | Native Qt clipboard adapter. The read/write ordering and failure cases are separately integration-tested. |
| `Editor.__init__`, `apply_palette` (including local `color`) | Declarative widget configuration and palette mapping. |
| `Editor.length`, `contents`, `raw_ranges`, `ranges`, `set_ranges` | Native Scintilla document and selection adapters. No independent selection algorithm here. |
| `Editor.replace_ranges`, `delete_character`, `type_text`, `move_cursor` | Native byte-range editing and navigation adapters. Multi-caret planning and union are contracted; native mutation/position/selection semantics are checked on actual Scintilla widgets. |
| `Editor.eventFilter`, `_route_key_event` | Qt event delivery, dispatch or suppression wrappers; key policy is contracted separately. |
| `Scratchpad.__init__`, `_button_action`, `_button_arrow`, `set_shortcuts_enabled`, `refresh_buttons`, `perform`, `_perform`, `_perform_selection_action` | Widget construction, signal connections, button state and command dispatch. |
| `Scratchpad._copy_selection`, `_paste`, `_swap` | Thin I/O orchestration of contracted text operations, verified by real/fake clipboard tests; must not be declared pure. |
| `main` | Qt event-loop bootstrap, not a pure transformation. |
| `ClipboardAccess` protocol, `_UncheckedRouteArguments`, `_RouteOutcome`, `_RoutePre`, `_RoutePost` mapping/callable declarations and typed predicate records | Static interface/specification declarations with no additional application policy. |
| `scratchpad_contracts.pre`, `ensure` | Thin typed delegates that return Deal’s original decorators; no application policy or replacement validation engine. |
| Test methods and fixtures | Verification code, not application policy functions. |

The Qt methods are not claimed to have 15 Deal contracts each. They are
library adapters and I/O orchestration, with the corresponding state changes
verified by integration tests rather than by duplicating Qt/Scintilla internals
or introducing meaningless contracts. This scope can be tightened if new
substantive application logic is added.

## Verification

The static-analysis refactor assigns predicates to typed records with their
original messages and order. Cycle 2 uses Deal’s short-form argument
mapping for the route predicates, with no change in predicate expressions.
The typed facade returns the installed Deal decorators; both the static
extractor and the runtime introspection audit still identify all 130
contracts. Cycle 3 retains all counts, order and messages. Two modifier predicates use
numeric Qt flag equality; the route-shape helper rejects malformed tags
without hashing them. Two additional regression tests exercise these
representation boundaries. The original negative-control tables are
unchanged. See [STATIC_ANALYSIS.md](STATIC_ANALYSIS.md).

Run the test suite with a normal Python interpreter and installed Deal.
The audit checks the contract inventory and names, verifies every one of
the 42 preconditions rejects a deliberately invalid argument set, and
challenges each of the 72 postconditions with a deliberately incorrect
result via Deal's public introspection API. It also verifies the eight
effect and eight exception declarations. Valid cases are exercised by
deterministic randomized interval tests, exhaustive short byte-string
normalization, modifier combinations, and real widget regressions.
A finite test suite is not a mathematical proof of correctness.
