<!-- Inventory, purpose and audit scope of the project's Deal contracts. -->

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

## Exhaustive applicability audit (cycle 9)

All 85 named root-level Python functions, methods and nested functions
have been inspected and classified, rather than counting only already
decorated functions. The owner explicitly reconfirmed the original
policy scope and requested an audit of every exemption in cycle 9.

| Module | Named functions | Required (15+) | Explicit exceptions |
|---|---:|---:|---:|
| scratchpad | 38 | 0 | 38 |
| scratchpad_compat | 0 | 0 | 0 |
| scratchpad_contracts | 5 | 0 | 5 |
| scratchpad_core | 20 | 5 | 15 |
| scratchpad_keys | 11 | 3 | 8 |
| scratchpad_qt | 1 | 0 | 1 |
| scratchpad_quality | 10 | 0 | 10 |
| **Total** | **85** | **8** | **77** |

The eight required functions have 15–20 contracts each (134 total).
The remaining 77 have no Deal decorators under the documented exception
policy. Another 128 named functions belong to the test and fixture
modules, and 111 anonymous lambdas are contract specification predicates.
Neither group is independently subject to the 15-contract threshold.
Thus this is full classification, not a claim of 15 contracts on every
Python function.

The new [scope regression](tests/test_contract_scope.py) enumerates
qualified lexical names using the standard AST library, compares the
actual production declarations with the real runtime audit inventory
and an explicit, reason-grouped exemption manifest, rejects duplicate
or unclassified names, and requires at least 15 decorators at every
applicable boundary. The original runtime Deal introspection tests
remain responsible for validating the actual contracts and their
negative controls; source counting alone is not sufficient. Moving a
function from the exemption list to the policy inventory requires
updating both tests. The manifest is a design decision for review, not
an automatic proof that an exemption is justified.

## Source explanation coverage

The repository owner requested explicit explaining comments for every
function, every Deal contract and every file. Each named function
(including nested helpers, native API adapters, protocol methods and
tests) now has a purpose comment immediately before its definition.
Existing Python docstrings are preserved. Every predicate lambda has an
adjacent condition explanation. Each individual Deal decorator has its
own explanation of the contract's purpose, including the effect and
exception declarations, not merely a heading for the decorator stack.

| Python file | Named functions commented | Predicate lambdas commented | Deal decorators commented |
|---|---:|---:|---:|
| `scratchpad.py` | 38 | 0 | 0 |
| `scratchpad_compat.py` | 0 | 0 | 0 |
| `scratchpad_contracts.py` | 5 | 0 | 0 |
| `scratchpad_core.py` | 20 | 63 | 80 |
| `scratchpad_keys.py` | 11 | 48 | 54 |
| `scratchpad_qt.py` | 1 | 0 | 0 |
| `scratchpad_quality.py` | 10 | 0 | 0 |
| `tests/__init__.py` | 0 | 0 | 0 |
| `tests/test_clipboard.py` | 14 | 0 | 0 |
| `tests/test_contract_scope.py` | 4 | 0 | 0 |
| `tests/test_contracts.py` | 18 | 0 | 0 |
| `tests/test_deletion.py` | 17 | 0 | 0 |
| `tests/test_editor_input.py` | 12 | 0 | 0 |
| `tests/test_qt_compat.py` | 3 | 0 | 0 |
| `tests/test_quality.py` | 14 | 0 | 0 |
| `tests/test_scratchpad.py` | 16 | 0 | 0 |
| `tests/test_tabs.py` | 16 | 0 | 0 |
| `tests/widget_fixture.py` | 14 | 0 | 0 |
| **Total** | **213** | **111** | **134** |

A regression now checks every named function, lambda and Deal decorator
location in all 18 Python files and confirms the immediately preceding
source line is a comment. The earlier documentation-only revision
verified equivalent token streams and syntax trees for its 17 Python
files. Cycle 9 deliberately changes implementation code, while
preserving the original decorators, predicate lambda dictionaries and
negative witness tables by AST comparison. Comment location is an
automated check, not a proof of the accuracy of every English comment.

All 29 non-license tracked files start with a purpose comment in their
own file syntax (Python/configuration comments or Markdown HTML
comments). The added scope test also checks the existing authored
documentation/configuration header formats. LICENSE starts with the
standard AGPL-3.0 license title and is preserved verbatim to avoid
modifying the legal text.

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

## Documented exceptions

| Functions or methods | Reason for exception |
|---|---|
| `merge_ranges` | One-shot iterable snapshot adapter to the contracted union. |
| `enum_value`, `KeyEvent.modifier_flags` | Small Qt5/Qt6 representation/type adapters; the property returns the stored value unchanged. |
| `_ordinary_text`, `_same_ascii_letter`, `_shortcut`, `_native_navigation`, `_native_edit`, `_valid_route` | Small library/predicate helpers used in the contracted input and routing policies. |
| `_exact_int`, `_content_lines`, `_first_body`, `_last_body`, `_middle_bodies`, `_pairs`, `_integers`, `_separate`, `_active`, `_contains_inputs`, `_no_fabricated_coverage`, `_disjoint`, `_carets_in_document`, `_middle_segments` | Internal contract specification helpers/shared predicates. Some perform nontrivial verification but are not separate public policy functions. Adding runtime contracts recursively to validators is not useful: Deal suspends nested checks while validating. Their outputs are exercised by the deliberate negative controls and property tests. |
| `Clipboard.__init__`, `read`, `write` | Native Qt clipboard adapter. The read/write ordering and failure cases are separately integration-tested. |
| `Editor.__init__`, `apply_palette` (including local `color`) | Declarative widget configuration and palette mapping. |
| `Editor.length`, `contents`, `raw_ranges`, `ranges`, `set_ranges` | Native Scintilla document and selection adapters. No independent selection algorithm here. |
| `Editor.replace_ranges`, `delete_character`, `type_text`, `move_cursor` | Native byte-range editing and navigation adapters. Multi-caret planning and union are contracted; actual native insertion counts and final length are checked before restoring planned carets, including injected failure tests. |
| `Editor.eventFilter`, `_route_key_event` | Qt event delivery, active-page gating, dispatch or suppression wrappers; key policy is contracted separately. |
| `Scratchpad.__init__`, `editor`, `_configure_tabs`, `_build_toolbar`, `_create_tab` (including local `is_active`), `_delete_tab`, `_activate_tab`, `_button_action`, `_button_arrow`, `set_shortcuts_enabled`, `refresh_buttons`, `perform`, `_perform`, `_perform_selection_action` | Native Qt page construction/ownership, focus, signal connections, button state and command dispatch. The tab tests verify one remaining page, page identity, lifetime, and independent editor state. |
| `Scratchpad._copy_selection`, `_paste`, `_swap` | Thin I/O orchestration of contracted text operations, including active-page checks after clipboard calls, verified by real/fake clipboard and injected tab-switch tests; must not be declared pure. |
| `main` | Qt event-loop bootstrap, not a pure transformation. |
| `ClipboardAccess`, `_PredicateAPI`, `_RoutePre`, `_RoutePost`, typed predicate records, `KeyEvent` and `TypingPlan` | Static interface/specification declarations and standard-library data records; their relevant fields are validated by the contracted policies. |
| `scratchpad_contracts.pre`, `ensure`, `_require_predicate_api` | Thin runtime capability check and typed delegates that return Deal’s original decorators; no application policy or replacement validation engine. |
| Test methods and fixtures; scratchpad_quality.py | Verification/development tooling, not application policy functions. The quality gate runs external analyzers and checks their raw reports; its scope, exception policy and failure handling are regression-tested. |

The Qt methods are not claimed to have 15 Deal contracts each. They are
library adapters and I/O orchestration, with the corresponding state changes
verified by integration tests rather than by duplicating Qt/Scintilla internals
or introducing meaningless contracts. This scope can be tightened if new
substantive application logic is added.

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

Run the test suite with a normal Python interpreter and installed Deal.
The audit checks the contract inventory and names, verifies every one of
the 43 preconditions rejects a deliberately invalid argument set, and
challenges each of the 75 postconditions with a deliberately incorrect
result via Deal's public introspection API. It also verifies the eight
effect and eight exception declarations. Valid cases are exercised by
deterministic randomized interval tests, exhaustive short byte-string
normalization, modifier combinations, and real widget regressions.
A finite test suite is not a mathematical proof of correctness.
