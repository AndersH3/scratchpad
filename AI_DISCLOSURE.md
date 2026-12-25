# AI disclosure — Scratchpad

- Project: [AndersH3/scratchpad](https://github.com/AndersH3/scratchpad)
- Date of this revision: 2026-12-25 (UTC)
- AI system: OpenAI ChatGPT (GPT-6.2), with a Python shell, GitHub
  connector and web research tools.
- Requested and directed by: Anders Hellström (repository owner).
- Starting Git revision:
  `043ad3db8726c9785cce19e9da859c4a953440c5f78451ad9a38a59240c7cea2`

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
arrangement. In the present follow-up revision, the user explicitly requested
that physical arrows stop working when shortcuts are off. The AI changed
the keyboard-only routing policy, added a distinct Deal postcondition and
regression tests, corrected the previous toolbar comparison test to enable
shortcuts before each keyboard baseline, updated the toggle tooltip and
documentation, and recomputed the file hashes. Home, End and page navigation
retain their existing behavior.

## External software and research

The application relies on existing Python, Qt, PyQt, QScintilla, Scintilla,
SIP, and Deal APIs rather than reimplementing the editing engine. The
[credits](CREDITS.md) identify these projects and their licenses. No third-party
library source or binary is included in the commit. Official upstream
documentation and package information were consulted for the credits and
dependency version. No personal scratchpad contents were submitted to a
third-party service as part of this revision.

## Verification performed by the AI

- Ran the full 57-test unittest suite using real QScintilla widgets in Qt's
  offscreen platform, Python 3.13.5, PyQt 5.15.11, Qt 5.15.15, QScintilla
  2.14.1, SIP 6.10.0, and real Deal 4.24.6.
- Because Deal was not installed in the execution environment, the AI
  fetched the necessary unmodified Python runtime modules from the upstream
  4.24.6 release tree (Git tree
  `751c0a7ebdf8527c8231b15038e4656d2a6a75c6`), independently checked each
  downloaded file against its Git blob SHA, and used a temporary PYTHONPATH
  for testing. This dependency copy is not part of the repository. Users
  install the version pinned in requirements.txt.
- Result: 57 test methods passed, including the new widget test for disabled
  physical arrows with selections, keypad modifiers and repeat, and the
  new exhaustive arrow-routing modifier test. The user also supplied
  computer10 output showing all 55 tests passed before this follow-up.
- Deal introspection verified 113 actual contracts across seven functions,
  with at least 15 each. The tests challenged every one of 99 precondition
  or postcondition predicates with deliberately invalid inputs/results and
  verified 14 side-effect/exception declarations. The tests also include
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
| `CONTRACTS.md` | 6462 | `cb42e1e12178c0e72a0334df0b8ca8cd2be583f847b16aa57eb5cba07d3526c0` | `3a1d7efd32242eaa58fa227dc9189dcc` |
| `CREDITS.md` | 3251 | `5e19819a294abcbc430475fdaa4e83b1e92f95139165b67b59e0ad131efaf6ca` | `7241de75a8bfdd27e32f00587058fa59` |
| `LICENSE` | 34523 | `8486a10c4393cee1c25392769ddd3b2d6c242d6ec7928e1414efff7dfb2f07ef` | `4ae09d45eac4aa08d013b5f2e01c67f6` |
| `NOTES.md` | 5071 | `3c6fcc38a2efb84e63922f76f84bb6d1072e5fafc88b3792d18d8ca267b7eb14` | `f8a8a51302079f3b6fb8c95772bd318f` |
| `README.md` | 11703 | `7018935daeb70eec042807c9f1b4dce229e11cf81662023ea11023c2912c3ef5` | `d68de414ff8b182a45bd9e26a2826925` |
| `requirements.txt` | 13 | `7d3edcadc2592b5b58c4540734e81fdbf7397f8f32ebb92a72e3c8279335c369` | `353b139017c94dfc3ffb099a33ec1bc7` |
| `scratchpad.py` | 15142 | `daa557e96ef170d1b56515bdc7900fddb18ba79556c3833c38667abe74a269c6` | `07535b9dca5363270fc8ca4e65f8b545` |
| `scratchpad_core.py` | 14549 | `6e4414e9e09c5b0bc6a8be56ab866d78cf14a7c42aab9c3a561a2830bb3b3588` | `4968c8753210396ead2748fa07398b2d` |
| `scratchpad_keys.py` | 12203 | `d3155d7ec248d69179ce105fe4b3e1544dcf92b98a64122c716153592b3e3075` | `db950067977173a10eccb4c96c7f8f9d` |
| `tests/test_contracts.py` | 13453 | `c09d4c9b78186449fed4d1b7d8464e232b1a429bc843ee3f581c81b8a89f22cb` | `4e8074264b90a3df7fc0b5e326af32b7` |
| `tests/test_scratchpad.py` | 36955 | `f4b6fd74b408b1df7abf957e34224feb47c0702330091a2e31b94bca8171df1a` | `39b862bbdedb5bee35ac6bbb0e813212` |
