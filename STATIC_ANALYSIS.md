# Static-analysis reduction — cycle 1

Date: 2026-12-26. Starting revision:
`896d4d59bbe8623afe986f3c9b42b1c2173ec89142afed61a6a408a4cae1bfc5`.

Target: reduce each analyzer's **raw finding count** by at least 50% per
cycle, while preserving behavior and all meaningful Deal contracts. Counts
include production code and tests. No rule suppressions, blanket ignores,
severity downgrades, deleted tests, excluded Python files or disabled
contracts were introduced. Prospector uses the same explicit medium
profile as the baseline, including test warnings and no blending.

| Tool | Baseline | Target maximum | Cycle 1 | Reduction |
|---|---:|---:|---:|---:|
| Pylint | 140 | 70 | 28 | 80.0% |
| Prospector | 30 | 15 | 9 | 70.0% |
| BasedPyright | 2245 | 1122 | 276 | 87.7% |
| Ruff | 19 | 9 | 0 | 100.0% |
| Flake8 | 243 | 121 | 13 | 94.7% |

BasedPyright: 42 errors and 2203 warnings initially; **0 errors and 276
warnings** after the cycle. Pylint score improved from 8.82 to 9.80/10
(0 fatal, 0 error, 1 warning, 12 refactor and 15 convention findings).
All 59 runtime tests passed, including the executable Deal audit
(130 contracts across eight functions, 114 individual predicate negative
controls and 16 effect/exception declarations). The PRE and POST fixture
tables were compared by AST to the starting revision: identical after
removing solely the typing casts from Qt flag expressions.

## Changes and scope

- Typed Qt interfaces, the discriminated keyboard route result, clipboard
  protocol, widget adapters, and test fixtures. Qt5 SIP stubs are the
  explicit static target; runtime binding selection still prefers a
  complete Qt6 installation and falls back to Qt5.
- Added typed predicate records so the original Deal validators have
  contextual parameter types. Kept decorator order, messages, witnesses,
  default keypad argument, and keyword result binding. Consolidated
  exact-integer checks without weakening them to accept bool/subclasses.
- Preserved the actual QTest namespace using a narrowly typed interface
  for its six static methods (Qt5's SIP stub declares instance methods);
  test fixtures still use real Qt widgets and a fresh clipboard.
- Documented legacy exported names; used Qt slots with explicit None
  return and functools.partial for button binding. No new runtime
  dependency or new user-visible editing command.
- Added comments, method descriptions, simplified set comprehensions and
  line formatting. Removed the shebang from the non-executable module:
  the documented invocation remains `python scratchpad.py`.

## Remaining findings

No findings are silently discarded. These are explicitly reported:

| Tool / class | Count | Explanation |
|---|---:|---|
| Pylint invalid-name | 13 | 7 Qt event overrides and 6 names matching QTest's native methods; renaming would break the interface. |
| Pylint too-many-arguments / too-many-positional-arguments | 7 | Existing keyboard-route signature, corresponding typed validator protocols, and native event simulation helper. |
| Pylint too-few-public-methods | 2 | The route-validator callable protocols intentionally specify a single operation. |
| Pylint too-many-return-statements | 1 | Central command dispatcher; explicit success/failure paths. |
| Pylint unidiomatic-typecheck | 1 | Exact integer check must reject bool and integer subclasses. |
| Pylint unused-argument | 1 | Document length is used by Deal's typing_carets contracts, not the pure calculation. |
| Pylint too-many-lines / too-many-public-methods / duplicate-code | 3 | Test-suite organization and explicit Qt compatibility exports; possible future refactoring. |
| Prospector | 9 | Seven argument-count findings plus the exact integer and contract-only parameter findings already described. |
| Flake8 N802 | 13 | The same mandatory Qt and QTest method spellings. |
| Ruff | 0 | All checked rules pass. |
| BasedPyright | 276 | 116 unknown-member, 83 unused-result, 26 unnecessary-isinstance, 23 unknown-lambda, 11 implicit-override, and 17 other warnings. Runtime contract type checks are intentional even when annotated input types are narrower. Library-stub limitations, intentionally ignored return values and remaining annotation issues need further review. |

In later cycles, distinguish genuine corrections from library interface
requirements, contract-negative controls and third-party stub limitations.
The 50% goal is an improvement target, not a reason to weaken validation,
misname Qt callbacks or hide remaining findings. This is one completed
cycle; intermediate worktree results are not separate release baselines.

## Reproduction

The baseline and final checks used Python 3.13.5, PyQt5 5.15.11, Qt 5.15.15,
QScintilla 2.14.1 and Deal 4.24.6, with the following tools:
Pylint 4.2.1 (astroid 4.4.2), Prospector 1.21.0, BasedPyright 1.40.3,
Ruff 0.17.8 and Flake8 7.5.0 (Deal 4.24.6, mccabe 0.7.0,
pep8-naming 0.10.0, pycodestyle 2.15.0, pyflakes 4.1.0).

Install the runtime prerequisites as described in README, then install the
optional development tools in the same virtual environment.
The explicit profile is `prospector-all-files.yaml`.

```bash
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
files=(scratchpad.py scratchpad_core.py scratchpad_keys.py tests/test_contracts.py tests/test_scratchpad.py)
pylint --output-format=json2 "${files[@]}"
prospector --profile prospector-all-files.yaml --no-blending --die-on-tool-error --output-format=json --show-profile "${files[@]}"
basedpyright --pythonpath "$(command -v python)" --pythonversion 3.13 --outputjson "${files[@]}"
ruff check --output-format=json "${files[@]}"
flake8 --format='%(path)s:%(row)d:%(col)d: %(code)s %(text)s' "${files[@]}"
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
```

Use the same analyzer versions and scope when comparing later results;
include any newly added Python source/test files in the analysis. The
checks were performed in an offscreen Debian-style environment, not on
computer10's live Wayland desktop. The user confirmed the preceding keypad
fix visually; the revised application has not yet been manually retested
on that desktop or against Qt6. The static and runtime checks are not a
formal proof or a security audit.
