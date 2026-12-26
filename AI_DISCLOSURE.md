# AI disclosure — Scratchpad

- Project: [AndersH3/scratchpad](https://github.com/AndersH3/scratchpad)
- Date of this revision: 2026-12-26 (UTC)
- AI system: OpenAI ChatGPT (GPT-6.2), with a Python shell, GitHub
  connector and web research tools.
- Requested and directed by: Anders Hellström (repository owner).
- Starting Git revision:
  `686d1b861d5123e4970d0ee310e60b4dfecb48f47d068c51df96d40b9936674d`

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
- The current cycle-2 run passed 61 tests and Python compilation. The
  existing 130 contracts and individual negative controls were retained.
  Python compilation also passed. No formal verification, exhaustive large
  document testing, independent comprehensive security audit,
  independent legal review, or independent human code review was performed.

## Limitations and human responsibilities

The GUI was tested offscreen rather than on the user's physical Wayland
desktop. Qt6, other operating systems, complex input-method composition,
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
| `.gitignore` | 73 | `42c74a266546cb735ff3aa927f8268eb74ab97dc56a9888e272278c78f012ffb` | `f22b4a9deea54f84ea0d4d2118fc954e` |
| `CONTRACTS.md` | 7692 | `f11574a44cc59281ef32ad1fb8ebca35e463dbf7ea84268ebd385ae8f625bf98` | `ddf8e62f7ecf5b26195fff442e9a855f` |
| `CREDITS.md` | 4582 | `7db7eb796d9d1d200b52d4d3dcef4935fe5b0f65ea81270174af2cda8a4e550c` | `c5789a2131ebb869e94c4ba68ada17ba` |
| `LICENSE` | 34523 | `8486a10c4393cee1c25392769ddd3b2d6c242d6ec7928e1414efff7dfb2f07ef` | `4ae09d45eac4aa08d013b5f2e01c67f6` |
| `NOTES.md` | 6267 | `9edc311cf752a8cef8b1e7692b6cf29f7cf5ffa4f4eeac34b60fb9765135fb49` | `bdc21893af438979a0571e8933a75e06` |
| `README.md` | 12721 | `b9a107dac799feb4635f1938ebce3c14a6047bbb3240fca46b3ee6c626db1a2a` | `a7ceeaefa43be9e41776ec47096274f2` |
| `STATIC_ANALYSIS.md` | 11307 | `94672f270bec75f641d4d5e3691c605c8965bca7eb23ff78d696dc40b62596d0` | `d549d14a023d501a16e955dafa60a2c5` |
| `prospector-all-files.yaml` | 99 | `70a9dc42a2aff8d2846bc7865702e1da2a89d867d782dea0c6da2afba6afcebe` | `03504f10fa5dd8cc094e79322901e8b3` |
| `requirements-dev.txt` | 196 | `613fe496da9b84928ac2863e86f3a5af9c41ce1bcfd82b887ca26c56a731eb16` | `dda6b5e4a95c997daf90c1d723a72d82` |
| `requirements.txt` | 13 | `7d3edcadc2592b5b58c4540734e81fdbf7397f8f32ebb92a72e3c8279335c369` | `353b139017c94dfc3ffb099a33ec1bc7` |
| `scratchpad.py` | 19549 | `61d53de000bdc3c69a3cbcceed0b87585e6339b4e84d7ffc2215b506b4248703` | `c500ee989543a69650671f743cd0a57e` |
| `scratchpad_contracts.py` | 1204 | `186f0b965d622d73acedb24396f06109d49331591fa837b833313cdcb93d9f1b` | `065f1fbf8c23110743d9d8c2cc5e76ec` |
| `scratchpad_core.py` | 24518 | `fc3352c45dc46b2f3800a3f52ffeec9d2edd369310e1039ad6a968588cd7a77d` | `24fae9dc5fffa06ae89a0ec207f73a81` |
| `scratchpad_keys.py` | 29027 | `da62885c8e1faa64db08648b1c96938d44845bbf8b582065022270f1a78331d7` | `fcf1554b620b153921fec6cd59978582` |
| `tests/__init__.py` | 58 | `f67e1f4e13f56a15c30fd71843c9715be288d1c2f87afe531e4084163d8501ba` | `30a98a1c1fc86e36c92eaf50e02e07bb` |
| `tests/test_clipboard.py` | 8270 | `7a499dfca8ad4a007ddabb129e9494da4939c86b5911907887b0f2cd77a56afc` | `2dc9893c3964a273ec30add10be1d55a` |
| `tests/test_contracts.py` | 22139 | `9ffc435f1096206d80bc1aa2a2232e7ba7240da4eca3d3d105f4e67fca6d9538` | `d5aa67e0374ce43c02f99bc4534d65e5` |
| `tests/test_deletion.py` | 12857 | `62c38dc7dfa24678bb67227af9198e0102ed0c895e0f9c832cc13e727fd36dc9` | `0550a777be6641c2d8ce2e5d09f76dd0` |
| `tests/test_editor_input.py` | 7587 | `99ed25573075362717aa22d87cd90df206a7ac800c946a256ace4f692ec74e4d` | `ebcf67f9c19631bb4196a9448e2e0f77` |
| `tests/test_scratchpad.py` | 20472 | `2cf9db63ff4d7306345073e97ac98e479a8e65cb30b1249fab2b148a139c8a71` | `b9c14669751faac6678b5239b3784ffe` |
| `tests/widget_fixture.py` | 5104 | `1eb3d830768827e1ecfccca408c833ec1bb178b30d53a059b2f7a38281479828` | `e8bafaa83a4ccdf0e7bb109786e6d5a5` |
