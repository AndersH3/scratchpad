# AI disclosure — Scratchpad

- Project: [AndersH3/scratchpad](https://github.com/AndersH3/scratchpad)
- Date of this revision: 2026-12-25 (UTC)
- AI system: OpenAI ChatGPT (GPT-6.2), with a Python shell, GitHub
  connector and web research tools.
- Requested and directed by: Anders Hellström (repository owner).
- Starting Git revision:
  `ddeb8347a3cc17c34f2c9d7afd072cf63fa3c1ab7eb8cc5e61c302c0bf1bce09`

## Scope and provenance

The repository began with a user-provided scratchpad ZIP. The provenance
and authorship of every line of that original material have not been
independently established. The previous standalone Python/QScintilla
implementation and subsequent toolbar/shortcut changes were developed with
AI assistance during this conversation. Earlier commits and the original
material remain in the Git history. No claim is made that the original ZIP
or all historic library code was written by AI.

For this revision, the AI read the parent repository files and generated or
modified the files listed below. The AI designed the two-row button layout,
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

The arrow buttons use built-in Scintilla commands; ordinary physical arrow
keys continue to navigate under either shortcut state, and unmodified
movement may collapse a selection. This preserves the earlier navigation
policy. The AI chose auto-repeat, labeled accessible directions, and two
toolbar rows. The user did not prescribe a specific arrangement.

## External software and research

The application relies on existing Python, Qt, PyQt, QScintilla, Scintilla,
SIP, and Deal APIs rather than reimplementing the editing engine. The
[credits](CREDITS.md) identify these projects and their licenses. No third-party
library source or binary is included in the commit. Official upstream
documentation and package information were consulted for the credits and
dependency version. No personal scratchpad contents were submitted to a
third-party service as part of this revision.

## Verification performed by the AI

- Ran the full 55-test unittest suite using real QScintilla widgets in Qt's
  offscreen platform, Python 3.13.5, PyQt 5.15.11, Qt 5.15.15, QScintilla
  2.14.1, SIP 6.10.0, and real Deal 4.24.6.
- Because Deal was not installed in the execution environment, the AI
  fetched the necessary unmodified Python runtime modules from the upstream
  4.24.6 release tree (Git tree
  `751c0a7ebdf8527c8231b15038e4656d2a6a75c6`), independently checked each
  downloaded file against its Git blob SHA, and used a temporary PYTHONPATH
  for testing. This dependency copy is not part of the repository. Users
  install the version pinned in requirements.txt.
- Result: 55 test methods passed; all 47 former integration regressions pass.
  Added four real-widget arrow tests and four contract/property tests.
- Deal introspection verified 112 actual contracts across seven functions,
  with at least 15 each. The tests challenged every one of 98 precondition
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
| `CONTRACTS.md` | 6349 | `6ec673939bb3c72eeb27b944978f8176d4bb048da61a6958712382271d2c919f` | `25646b41acb9dd144027e9dc999a9029` |
| `CREDITS.md` | 3251 | `5e19819a294abcbc430475fdaa4e83b1e92f95139165b67b59e0ad131efaf6ca` | `7241de75a8bfdd27e32f00587058fa59` |
| `LICENSE` | 34523 | `8486a10c4393cee1c25392769ddd3b2d6c242d6ec7928e1414efff7dfb2f07ef` | `4ae09d45eac4aa08d013b5f2e01c67f6` |
| `NOTES.md` | 4912 | `d14b1cace806c904c8de73fbf54a2a3731394ae917bac774282dc394bb54c425` | `f9cd35768bd015c08908afb614d7768a` |
| `README.md` | 11507 | `4e381a69657c3453b1123b17a8bac50fd9cde66d8b1d02726be9c8ca383c1136` | `60e0534477ba2158f6af7aaecb6d275c` |
| `requirements.txt` | 13 | `7d3edcadc2592b5b58c4540734e81fdbf7397f8f32ebb92a72e3c8279335c369` | `353b139017c94dfc3ffb099a33ec1bc7` |
| `scratchpad.py` | 15121 | `5714d6397b65997dfb2d88662967a6d859a969ad8003905a5c84ef0fa0fbc662` | `fb7b63812d97c3ec3ba5b18942117559` |
| `scratchpad_core.py` | 14549 | `6e4414e9e09c5b0bc6a8be56ab866d78cf14a7c42aab9c3a561a2830bb3b3588` | `4968c8753210396ead2748fa07398b2d` |
| `scratchpad_keys.py` | 11426 | `e36051f3a0153fd8af307b6d1e64f3a710bdf27e84ffaa81af4ba9b44f21e1fd` | `965b26e6fe174a3c8c8dd2227fffe425` |
| `tests/test_contracts.py` | 12034 | `d4c315af1b4c81c9a991bbcce0d5b6c6e1f3e92bb02fbcba2f78be66d8cadd58` | `398f1b0b8cb9155857931112af83aaa6` |
| `tests/test_scratchpad.py` | 34177 | `2ab855b2568c3e5a46f1e0d916138e8481a209f4702eacb12c9adec34d6867d5` | `18d5f5a1d26e5bf5981c3c1bc6f28083` |
