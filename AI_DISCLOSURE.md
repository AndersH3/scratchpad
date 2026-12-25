# AI disclosure — Scratchpad

- Project: [AndersH3/scratchpad](https://github.com/AndersH3/scratchpad)
- Date of this revision: 2026-12-25 (UTC)
- AI system: OpenAI ChatGPT (GPT-6.2), with a Python shell, GitHub
  connector and web research tools.
- Requested and directed by: Anders Hellström (repository owner).
- Starting Git revision:
  `426a25065d61e6e7dde647d2e4fc48eaebbbdf474f9e71d091bad507ae5396a4`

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

In this revision the user reported that keypad arrows still worked when
shortcuts were off. The AI identified the loss of the keypad modifier
prior to routing and added a portable keypad classification plus Linux
XKB keysym and standard physical scan-code fallbacks. Both Num Lock modes
of the four arrow positions (2, 4, 6, 8) are blocked while shortcuts are off,
along with keypad Home/End/Page navigation. Dedicated Home/End/Page keys
and ordinary number-row digits remain usable. The AI selected this broader
keypad-navigation policy to prevent alternate navigation paths; other
keypad digits and operators are unaffected. User confirmation of the exact
physical event representation is still pending. Native mapping references
are in CREDITS.md.

## External software and research

The application relies on existing Python, Qt, PyQt, QScintilla, Scintilla,
SIP, and Deal APIs rather than reimplementing the editing engine. The
[credits](CREDITS.md) identify these projects and their licenses. No third-party
library source or binary is included in the commit. Official upstream
documentation and package information were consulted for the credits and
dependency version. No personal scratchpad contents were submitted to a
third-party service as part of this revision.

## Verification performed by the AI

- Ran the full 59-test unittest suite using real QScintilla widgets in Qt's
  offscreen platform, Python 3.13.5, PyQt 5.15.11, Qt 5.15.15, QScintilla
  2.14.1, SIP 6.10.0, and real Deal 4.24.6.
- Because Deal was not installed in the execution environment, the AI
  fetched the necessary unmodified Python runtime modules from the upstream
  4.24.6 release tree (Git tree
  `751c0a7ebdf8527c8231b15038e4656d2a6a75c6`), independently checked each
  downloaded file against its Git blob SHA, and used a temporary PYTHONPATH
  for testing. This dependency copy is not part of the repository. Users
  install the version pinned in requirements.txt.
- Result: 59 test methods passed, including new native extended QKeyEvent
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
- Python compilation also passed. No formal verification, exhaustive large
  document testing, complete static-analysis audit, external security audit,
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
| `CONTRACTS.md` | 6816 | `bcfc760af33fa129d3a6888a1c39e7ca3b695b79ef182bfcd7081b1a6921ba6e` | `0d87fecfd8a4460639ce794fdddd7a09` |
| `CREDITS.md` | 3965 | `a46d1806e021e751f7553b58b32a34e04e430cbadc733b803a51fa7ceb6ba560` | `486d3e73e1b56c6fce651aec8368f60c` |
| `LICENSE` | 34523 | `8486a10c4393cee1c25392769ddd3b2d6c242d6ec7928e1414efff7dfb2f07ef` | `4ae09d45eac4aa08d013b5f2e01c67f6` |
| `NOTES.md` | 5443 | `1bf6108ff192515194944cfd1235e5097d6165159d07abe6f12206bc3e05f484` | `256fbd4d4edb17acb4caa154d03f6dfc` |
| `README.md` | 11952 | `83ab2ce950da63d7cc51492092608359d4cc9ea800e9e3aa864650f220ed1c10` | `f46dcc733c11f7c02c4e11e3953e96ba` |
| `requirements.txt` | 13 | `7d3edcadc2592b5b58c4540734e81fdbf7397f8f32ebb92a72e3c8279335c369` | `353b139017c94dfc3ffb099a33ec1bc7` |
| `scratchpad.py` | 15693 | `934821f1d0b6b83ee0bcf554cba86653eff17ca62dfec77de75bdbf5ee9ce2bb` | `e8f310ee4da1b4bfbe70b24802b42607` |
| `scratchpad_core.py` | 14549 | `6e4414e9e09c5b0bc6a8be56ab866d78cf14a7c42aab9c3a561a2830bb3b3588` | `4968c8753210396ead2748fa07398b2d` |
| `scratchpad_keys.py` | 17761 | `c243d8f73b15e6bfe0eec45654bd6c35f6a6b29038aa9a423b7f144d9d70bcda` | `82c3fd72c1759132e5082db595f88a51` |
| `tests/test_contracts.py` | 17111 | `a2a0e999faf5ed2a73f4270934813fee7082b325ba52b31ebd77acbbd9d1f9a1` | `2756bbcfc9af1b1561ebc75d703db971` |
| `tests/test_scratchpad.py` | 40132 | `cd184a0a82a6426c3c6c3280c0ebebef0178460908fbf7940e3faa9924089d5c` | `38d733daa6313bad2705d4f537f32383` |
