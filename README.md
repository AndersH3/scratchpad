<!-- User-facing installation, controls, usage and developer verification guide. -->

# Scratchpad

A minimal, memory-only graphical clipboard scratchpad using the native Scintilla
editing widget through QScintilla. It is not a general-purpose text editor.

The window has native tabs and exactly twenty-four buttons (four tab commands,
a clear-clipboard command, ten editing commands, four arrow buttons,
three text-size buttons, one always-on-top toggle and a shortcut toggle). Each tab is
an independent memory-only text area supporting true disconnected selections.
The application does not open or save documents, restore sessions, offer menus,
or maintain undo history. Closing the window discards all tabs without a prompt.

![Scratchpad with 24 buttons, zoom reset and Always on Top switched on](assets/scratchpad-controls.png)

Current screenshot captured from the actual Qt5 app in offscreen mode.
The [previous zoom screenshot](assets/scratchpad-zoom.png) and
[owner-supplied screenshot](assets/scratchpad.png) are retained.

## Run on Windows 11 (x64)

The Windows port uses the same Python source, native QScintilla editor and
Deal contracts as Linux. A separate Windows environment installs the pinned
Qt 6, PyQt6, SIP and QScintilla wheels; no compiler, separate Qt installation
or administrator access is required. The intended target is Windows 11
x64 with [CPython 3.13 x64](https://www.python.org/downloads/windows/)
(including the Python launcher). Windows 10 x64, ARM64 and 32-bit Windows
are not validated targets.

Open PowerShell in your checkout of this repository, or clone it first
with Git for Windows:

```powershell
git clone https://github.com/AndersH3/scratchpad.git
cd scratchpad
py -3.13 --version
.\setup-windows.cmd
.\run-windows.cmd
```

Run setup once and again after dependency updates. It creates
`.venv-windows` alongside the source and leaves the Linux `.venv` untouched.
If you already have the repository, use `git pull --ff-only` instead of
cloning it again. If setup detects the wrong architecture or interpreter,
remove and recreate only the generated Windows virtual environment.

The launcher starts the actual Windows Qt platform and keeps contracts
enabled. The same twenty-four-button source, tabs, shortcuts, Unicode and clipboard
operations are available; the two newest controls have not yet been
retested on Windows. The application neither opens nor saves files.
All editor contents remain volatile.

### Optional portable Windows executable

To build a local standalone, unsigned executable on Windows, after setup
run:

```powershell
.\build-windows.cmd
.\dist-windows\Scratchpad\Scratchpad.exe
```

The optional builder installs pinned PyInstaller and its dependencies into
the same virtual environment. It uses a one-folder build; copy the **whole**
`dist-windows\Scratchpad` directory, including `_internal`, not just the
EXE. After building, Python does not need to be installed on the destination
Windows x64 machine. Subsequent builds replace the previous generated
output; the scratchpad never writes user documents there. Build and test
on Windows, not by renaming a Linux binary. The EXE is not code-signed;
do not disable Windows security protections to run an untrusted binary.
See [CREDITS.md](CREDITS.md) for the additional packaging software and
redistribution considerations. This repository does not publish a
pre-built or signed executable.

### Windows verification

The [Windows verification workflow](.github/workflows/windows.yml) runs
the complete offscreen suite, native Windows clipboard tests and an
executable startup check on a Windows x64 runner. It is also manually
dispatchable. To run the tests locally from PowerShell:

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv-windows\Scripts\python.exe -m unittest discover -s tests -v
$env:QT_QPA_PLATFORM = 'windows'
.\.venv-windows\Scripts\python.exe -m unittest tests.test_clipboard -v
Remove-Item Env:QT_QPA_PLATFORM
```

The native clipboard tests replace the system clipboard; copy anything
important elsewhere first. The pinned Qt6 stack passed 104 offscreen
tests on Linux. On the [Windows Server 2025 x64 verification run](https://github.com/AndersH3/scratchpad/actions/runs/52060019191),
all 104 offscreen tests and 15 native clipboard tests passed; the Windows
EXE built and stayed running during a ten-second native startup check.
The setup and build batch files were exercised on that runner.
Use a physical Windows 11 desktop to additionally check keypad arrows with
Num Lock on and off, AltGr, focus switching and multiline clipboard
exchanges with another Windows application.

## Install on Ubuntu or Debian and start at login

From the checkout, run the installer as your **desktop user**:

```bash
./install-linux.sh
```

On a fresh system, first install `python3-venv` and one native QScintilla
binding as described below. The installer uses the distribution's
`/usr/bin/python3`. It builds `~/.local/bin/scratchpad` with the application
and its pinned Python requirements. The installed command can run from any
directory, including after the checkout or its virtual environment is moved.

Open **Scratchpad** from the applications menu or run
`~/.local/bin/scratchpad` to start it immediately. At each subsequent
graphical login, MATE or XFCE starts it through the per-user
`~/.config/autostart/io.github.AndersH3.Scratchpad.desktop` entry.
The menu entry is in `~/.local/share/applications/`. Custom
`XDG_CONFIG_HOME` and `XDG_DATA_HOME` settings take precedence.

To update, pull the new revision and run `./install-linux.sh` again.
To disable only login startup, use your desktop's **Startup Applications**
settings. To uninstall the command and both entries, run:

```bash
./install-linux.sh --uninstall
```

## Run from the checkout on Ubuntu 26.04 (including ARM64) or Debian 13

From the repository directory, install one native QScintilla binding and use
the distribution's Python to create the virtual environment. For Qt 5,
including on an Ubuntu ARM64 desktop:

```bash
sudo apt install python3-pyqt5.qsci python3-venv qtwayland5
/usr/bin/python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -c 'from PyQt5 import Qsci; print(Qsci.QSCINTILLA_VERSION_STR)'
.venv/bin/python scratchpad.py
```

For Qt 6, use `python3-pyqt6.qsci` and (for Wayland) `qt6-wayland`
in the install command and `from PyQt6 import Qsci` in the import check.
Ubuntu supplies the QScintilla bindings in Universe. Scratchpad prefers Qt 6
if its QScintilla binding is present and uses Qt 5 otherwise.
Do not mix the two bindings in one process. Python 3.10 or newer is needed
for the standard-library APIs and type syntax used here.

An existing `--system-site-packages` environment picks up the APT-installed
binding. The [Ubuntu ARM64 workflow](.github/workflows/ubuntu-arm64.yml)
exercises the system Python 3.14 and each Qt binding offscreen.
No Textadept/SciTE installation, compiler, editor-source fork, web engine or
additional Python package is needed beyond Deal and the GUI dependencies
(on Python 3.10/3.11, requirements also installs typing-extensions for
the standard override decorator backport).
Deal must be installed before starting the program. Normal, non-optimized
Python execution checks contracts; do not use `python -O` if checking is
required.

## Run on Fedora / SecureBlue (Qt 6)

PyQt6 alone is insufficient: the matching QScintilla Python extension
must also be installed for the system Python version. On Fedora Atomic
or SecureBlue, including the owner's Fedora 45/Python 3.15 computer5:

```bash
rpm-ostree install python3-qscintilla-qt6
```

If an automatic staging transaction is in progress, inspect
`rpm-ostree status` and wait until it finishes before retrying. Reboot
after a successful installation. On conventional Fedora (non-Atomic),
use `sudo dnf install python3-qscintilla-qt6` instead.

```bash
cd ~/src/scratchpad
/usr/bin/python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -c 'from PyQt6 import Qsci; print(Qsci.QSCINTILLA_VERSION_STR)'
.venv/bin/python scratchpad.py
```

Fedora's package names are not Debian package names: do not add
`python3-pyqt5.qsci`, `python3-venv` or `qtwayland5` to the RPM
transaction. The system Python already has venv on computer5. No
Homebrew formula is needed for this native Qt6 route. Consult
[Fedora's QScintilla Qt6 package](https://packages.fedoraproject.org/pkgs/qscintilla/python3-qscintilla-qt6/)
and [SecureBlue's package-layering FAQ](https://secureblue.dev/faq).
The application reports both import failures if neither complete
binding is available. The actual Fedora host installation has not
been independently verified by the AI.

### Check the selected binding

```bash
.venv/bin/python -c 'import scratchpad as s; import deal; print(s.QtCore.__package__, s.QtCore.QT_VERSION_STR, s.Qsci.QSCINTILLA_VERSION_STR, deal.__version__)'
```

### Running from an SSH session

If Qt reports `could not connect to display`, check whether your terminal has
access to a graphical session:

```bash
printf 'DISPLAY=%s\nWAYLAND_DISPLAY=%s\n' "${DISPLAY-}" "${WAYLAND_DISPLAY-}"
```

Run from a graphical desktop terminal, or use authorized graphical forwarding
from a graphical client. For example, with Waypipe and Wayland on both hosts:

```bash
waypipe ssh user@host /path/to/scratchpad/.venv/bin/python /path/to/scratchpad/scratchpad.py
```

For X11 forwarding, if configured on both hosts:

```bash
ssh -X user@host /path/to/scratchpad/.venv/bin/python /path/to/scratchpad/scratchpad.py
```

For an existing Wayland session (as on computer10), if Qt defaults to XCB
despite a valid Wayland display:

```bash
QT_QPA_PLATFORM=wayland .venv/bin/python scratchpad.py
```

Do not use `QT_QPA_PLATFORM=offscreen` for interactive operation: it is for
automated tests and does not display a window. An empty or inaccessible
display is not cured by reinstalling the editor.

## Controls

| Button | Shortcut (Linux / Windows) | Operation |
|---|---|---|
| Create Tab | Mouse only | Append and activate an empty tab. |
| Delete Tab | Mouse only | Discard the current tab; disabled when only one remains. |
| Clear Tab | Mouse only | Erase the active tab while keeping it open, with its name unchanged. |
| Rename Tab | Mouse only | Enter a unique nonblank name for the active tab. |
| Clear Clipboard | Mouse only | Clear every MIME format from the system clipboard without editing any tab. |
| Cut | Ctrl+X | Copy selected text and remove the selected ranges. |
| Copy | Ctrl+C | Copy selected text in document order. |
| Paste | Ctrl+V | Insert clipboard text, replacing selected ranges if present. |
| Delete Selected | Delete | Remove selected text without changing the clipboard. |
| Delete Backwards | Backspace | Delete one Unicode code point before the main caret, preserving surviving selections. |
| Delete Forward | Mouse only | Delete one Unicode code point after the main caret, preserving surviving selections. |
| Select All | Ctrl+A | Select the entire active tab. |
| Invert Selection | Ctrl+I | Select all text not currently selected. |
| Swap Clipboard | Ctrl+Shift+X | Exchange the entire active tab and clipboard, regardless of selection. |
| Swap Selected | Ctrl+Shift+I | Exchange selected text and clipboard; leave all unselected text intact. |
| Shortcuts: On/Off | Mouse only | Toggle all nine command keys and the four physical arrow keys. |
| ← | Left | Move the caret left. |
| ↑ | Up | Move the caret up, using native visual-line navigation. |
| ↓ | Down | Move the caret down, using native visual-line navigation. |
| → | Right | Move the caret right. |
| + | Mouse only | Increase the active tab’s text size by one native zoom step. |
| - | Mouse only | Decrease the active tab’s text size by one native zoom step. |
| 0 | Mouse only | Restore the active tab to the default native text size (zoom offset 0). |
| Always on Top: On/Off | Mouse only | Toggle the window-wide native always-on-top hint. |

### Tabs

- The window opens with one empty **Tab 1**. The first two toolbar buttons
  are **Create Tab** and **Delete Tab**, in that order.
- Create Tab appends a new empty, active tab. Click the native tab label to
  switch documents; each retains its text, caret positions, selections and zoom offset.
  Default tab numbers increase within the window and skip names already
  occupied by a renamed tab.
- Delete Tab immediately discards the active tab and switches to its right
  neighbor (or its left neighbor if there is no right neighbor). It is
  disabled when only one tab remains, so the window always has a text area.
  There is no deletion confirmation, file saving, session restoration, or
  secure erasure guarantee.
- Clear Tab immediately erases the entire active document and resets its
  selections/caret at byte zero. It retains the tab, its name, the clipboard
  and all other tabs. Like Delete Tab, it has no confirmation or undo.
- Rename Tab opens a native text-input dialog containing the current name.
  Cancel leaves it unchanged. Names are trimmed, must be nonblank and unique
  (case-sensitive), and cannot contain control characters. Unicode and
  literal ampersands are allowed; ampersands do not create accelerators.
  Standard text-editing keys in this temporary dialog do not change the
  editor's shortcut policy.
- Clear Clipboard clears the standard system clipboard, including nontext
  MIME formats, not the X11 primary selection. It does not edit any tab.
- The ten editing commands, arrow buttons and text-size buttons apply only
  to the active tab.
  All tabs share the system clipboard and the one window-wide shortcut
  toggle. All five maintenance controls are mouse-only and remain usable
  when shortcuts are disabled. New tabs inherit the toggle setting.
  Native Ctrl+Tab, Ctrl+T/W and mnemonic tab switching are not added
  to the existing allowlist.

Cut, Copy, Delete Selected and Swap Selected are disabled when no text is
selected. Delete does nothing if no selected text exists.
Delete Backwards (or the Backspace key) deletes exactly one Unicode code point immediately before the main
caret, even when one or more selection ranges exist. It leaves all surviving
selected characters selected, preserves selection directions and the main
caret, and does not change the clipboard. If the main caret is at the start
of the document, Delete Backwards does nothing. Holding Backspace repeats one
character deletion per key event when shortcuts are enabled. The Delete Backwards
button is always available, including when shortcuts are off; holding the
button repeats deletion one character at a time.

Delete Forward similarly deletes exactly one Unicode code point immediately
after the main caret, leaving all surviving selected text selected and the
clipboard unchanged. It is available with shortcuts on or off, and holding
the button repeats deletion. At the end of the document it does nothing.
The physical Delete key remains assigned to Delete Selected.

**Shortcuts: On/Off** starts enabled on every launch. Click the button to
disable all nine keyboard command keys (including Delete and Backspace)
and the four physical arrow keys. Those keys are consumed without modifying
the document, selection, caret or clipboard, including Shift+arrow selection,
keypad arrows and held-key auto-repeat. The four keypad arrow positions
(2, 4, 6, 8) are blocked even in Num Lock digit mode; keypad Home, End,
Page Up and Page Down in navigation mode are also blocked. Ordinary number-row
digits still type. Click again to re-enable them. All editing and maintenance buttons remain
usable with the mouse according to their usual selection requirements. The
toggle applies to every existing and new tab in the window, has no keyboard
shortcut, and its state is not saved to disk.

The four arrow buttons work in either shortcut mode, retain the editor's
focus, support holding the button to repeat, and use exactly the same
native Scintilla navigation operations as the physical arrow keys. They
do not edit document contents or the clipboard. Like unmodified physical
arrows, they may collapse an existing selection. Only the toolbar arrows
remain available when shortcuts are off; turning shortcuts back on restores
physical arrow navigation and Shift+arrow selection.

**Text size:** Click **+** or **-** beside the arrows to change the active
tab’s displayed font by one point at a time, or **0** to restore its default
size in a single click. Each tab keeps its own native
zoom offset; a new tab starts at the default scratchpad font size (offset 0).
Scintilla’s native offsets range from -10 to +20 points; at a limit the
button does nothing until the opposite direction is used. Very small text
near the lower limit can be enlarged again with **+**. Zoom is view-only,
leaves text, clipboard and selections intact, works with shortcuts off
and is not persisted between sessions. No new keyboard shortcuts are
introduced: ordinary +, - and 0 still type and Ctrl+plus/minus/0 remain blocked.

**Always on Top:** Click the window-wide toggle on the navigation row.
It requests Qt’s native always-on-top window hint; the label and checked
state show that requested flag. Click again to return to normal stacking.
It starts off on every launch, preserves the tabs and their zoom, and works
with shortcuts disabled. The window manager or compositor ultimately
determines actual stacking, placement and activation.

Ordinary typing, dedicated Home, End, Page Up/Down (including Shift), Tab, Enter,
mouse selection, scrolling and native multiple selections remain available. Ctrl+drag selects additional ranges. Other application keyboard
commands are blocked; the program clears Scintilla's command-key table and
dispatches only the nine shortcuts and basic editing/navigation keys.
Operating-system and window-manager shortcuts are outside its control.

There is no File menu, open, save, printing, search, replace dialog, command
entry, scripting interface, context menu, document drag-and-drop, middle-click
clipboard paste, or undo/redo. Positional filenames are not opened.
System input methods are available for entering text.

## Clipboard rules

Clear Clipboard uses the native Qt clear operation and verifies that no
MIME formats remain. A swap with an empty outgoing document instead
writes empty plain text using Qt's setText, rather than calling native
clear. This keeps the two-click round trip independent of the platform's
clear behavior. Clipboard managers may retain historical copies;
this is not secure erasure.

Other clipboard operations use plain UTF-8 text. CRLF and CR become LF; spaces and
tabs before line endings are removed; leading and trailing spaces, tabs and
newlines are trimmed. Internal indentation and blank lines are otherwise
preserved, and non-ASCII whitespace is not automatically stripped.

- A disconnected selection is copied in document order, with no added separator.
  Cut removes every selected interval. Paste and Swap Selected insert clipboard
  contents **once**, at the first selected interval, and remove all selected
  intervals. After an edit, the caret is positioned after the inserted text.
- Clipboard operations read the old text before overwriting it when swapping.
  An empty clipboard is valid for a swap; a non-text-only clipboard causes paste
  and swap to do nothing. Blank or whitespace-only paste never erases a selection.
- A swap normalizes text in both directions. It is an exchange of normalized
  text, not a byte-for-byte reversible transformation. Swapping whitespace-only
  text can therefore produce an empty value. Two successful whole-tab
  swaps on the same unchanged tab restore both original normalized
  values. Production Deal contracts check the actual exchange in both
  directions, and five explicit Deal postconditions in the regression
  suite check the two-command round trip.
- Cut and swaps verify that the clipboard contains the outgoing text before
  modifying the document. On Windows, LF and CRLF are equivalent for
  read-back verification, but a missing character or changed whitespace
  still fails the check. System clipboard ownership can still change
  asynchronously; a clipboard exchange is not an OS-level atomic transaction.

The scratchpad itself does not write document contents to persistent files.
Clipboard commands capture the originating tab and recheck it before
destructive edits; if a clipboard backend switches tabs or changes the
originating document during a swap read or write, the original
replacement is aborted. A successfully completed
clipboard write may remain even when the document edit is aborted.
This is not a transactional clipboard exchange.
Clipboard managers, operating system memory/swap and other applications can
retain clipboard data; this is not a secure text-destruction guarantee.

### Swap Selected followed by Swap Clipboard

With an empty clipboard, type `testtset` and select the final four
bytes, `tset`.

| Operation | Tab | Clipboard |
|---|---|---|
| Before | testtset | empty |
| Swap Selected | test | tset |
| Swap Clipboard | tset | test |

This mixed sequence is not a two-whole-tab-swap round trip. Five
additional Deal postconditions observe the two real toolbar actions
in the regression suite and verify each intermediate and final state.
Both local Qt bindings passed the sequence; the owner also confirmed
the real desktop result. Production continues to validate each swap
separately without retaining cross-click document or clipboard history.

## Tests

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
```

There are 252 test methods, including real Qt/Scintilla integration,
the original 118 negative predicate controls, the complete
runtime/source inventory, direct validator and development-report checks,
and a stub declaration audit. The frozen interval corpus in
`tests/interval_cases.json` preserves all 300 seed-231 inputs, with
additional exhaustive single-interval coverage of all 1089 ordered
pairs of endpoints in the 32-byte test document. The complete contract inventory is in
[CONTRACTS.md](CONTRACTS.md); runtime checks are not formal proofs.

The tests load QtTest from the exact PyQt binding used by the application,
including systems with only the Qt5 QScintilla binding and an installed Qt6
QtTest module. The test suite uses real QScintilla widgets and tests all 256 possible selections
of an eight-byte ASCII document, both swaps, normalized clipboard operations,
UTF-8 offsets and input, disjoint ranges, all nine permitted command keys,
disabled shortcuts, no undo history and the Qt clipboard backend.
The toggle tests cover every command shortcut, Backspace, all four physical
arrows (including Shift, keypad, native XKB aliases, Windows numeric
keypad virtual keys, Num Lock digits and repeat), every toolbar command, ordinary
typing and remaining navigation, and restoring the default
enabled state in a new window. Delete Backwards button tests cover repeated clicks
and holding the button with keyboard shortcuts turned off. Both Delete Backwards
and Delete Forward are checked against every possible selection mask in an eight-byte document,
for every possible main selection in those masks, and tested on multibyte
Unicode characters, reversed selections and empty carets. Delete Selected is
tested with disconnected selections and an unchanged clipboard. Native
editor/viewport event filtering is checked for middle press/release/double
click, context menus and rejected drag/drop events. The typing planner
and native edit adapter also test empty/boundary edits, a reported native
insertion failure, and a mismatch between predicted and observed length.
Seventeen tab tests cover activation, focus, independent selections, last-tab
protection, native page destruction, shared clipboard operations, tab
changes during clipboard reads/writes, shortcut inheritance and blocked
native tab shortcuts. The additional tests cover clear-tab isolation,
native rename dialog acceptance, invalid and canceled names, default-name
collisions, reentrant tab switches, escaped ampersands and native clipboard
clearing including binary data and failed verification. Two additional
regressions check the exact two-click empty-clipboard round trip with
shortcuts on and off and verify that empty text is not native clear.
Cycle 19 adds an explicit contracted round-trip observation, individual
negative witnesses for the pair and production receipt validators, and
same-tab reentrant-edit safeguards. Cycle 20 adds five test-only
Deal contracts for Swap Selected followed by Swap Clipboard, with
individual negative witnesses.
Cycle 21 checks every byte span of representative documents, challenges
the seven added range preconditions and five revised output checks,
verifies selected-only Copy, protects Cut against same-tab reentrant
edits, and checks the missing-QScintilla diagnostic.
Cycle 22 tests isolated real startup and native event-loop exit,
every new startup predicate, native paste receipts and reentrant
changes, exact integer enum conversion and declared enum membership.
Cycle 23 exercises the built-in modifier descriptor, enum exception
reasons and exact Cut/Copy receipt predicates, including reentrant
selection changes, contradictory clipboard writes and CRLF read-back.
Cycle 24 challenges the shared verified-write decision, native selected
swap scope and all new selection/caret receipt checks. It also verifies
the zero-valued native enum invariants and the public entry point's
main-thread, argument-sequence and native integer status requirements.
Cycle 25 tests native zoom through both mouse buttons, actual rendered line
height, oriented selections and Unicode/NUL contents, per-tab independence,
native bounds, default offsets, the unchanged keyboard policy, and
positive/negative witnesses for the new zoom contracts.

The standalone implementation was exercised on Debian 13, Python
3.13, Qt 5.15.15, PyQt 5.15.11 and QScintilla 2.14.1 using the offscreen Qt
platform. All 187 tests also passed under the pinned Qt 6 wheel stack
on Linux in cycle 25. The cycle 26 expanded gate was tested with
190 passing tests on native Qt5 offscreen; cycle 27 increased this to
194 passing tests; cycle 28 increased this to 197, cycle 29 to 199,
cycle 30 to 202, cycle 31 to 205, cycle 32 to 214, cycle 33 to 223, and cycle 34 to 232, cycle 35 to 239, and cycle 36 to 249, and cycle 37 to 251, and cycle 38 to 252. Offscreen tests
do not
establish native Windows or
X11/Wayland clipboard persistence after exit or real desktop input-method
behavior.

## Source and history

- `scratchpad.py`: application entry point and compatibility exports.
- `scratchpad_window.py`: native Qt tabbed window, toolbar and dispatch.
- `scratchpad_zoom.py`: contracted native zoom operation and transient view evidence.
- `scratchpad_transactions.py`: tab-local clipboard and selection transactions
  with transient clipboard and native edit evidence.
- `scratchpad_swap_evidence.py`: immutable copy, cut, paste and swap receipts and byte-level
  contract predicates independent of the native command dispatcher.
- `scratchpad_editor.py`: native Scintilla editor using the QScintilla QColor overload.
- `scratchpad_clipboard.py`: stateless native clipboard transfer and
  immutable observation/verification record and shared pure text-write
  acceptance policy.
- `scratchpad_core.py`: contracted byte/range transformations and TypingPlan.
- `scratchpad_qt.py`: single Qt/QScintilla binding selection and compatibility exports.
- `scratchpad_compat.py`: feature-detected standard/official-backport override.
- `scratchpad_process.py`: checked shell-free process runner for development.
- `scratchpad_quality.py`: optional developer-only combined analyzer gate.
- `scratchpad_key_helpers.py`: shared native command tables and contracted
  small keyboard helpers (historical imports through scratchpad_keys remain).
- `scratchpad_keys.py`: KeyEvent, Unicode/keypad policy and contracted event routing.
- `scratchpad_native_contracts.py`, `scratchpad_editor_contracts.py`, and
  `scratchpad_window_contracts.py`: typed native Deal lifecycle, editor
  and window/clipboard command predicates, with additional native checks in
  `scratchpad_editor_invariants.py` and `scratchpad_window_invariants.py`.
  Individual decorators are
  written directly on each applicable function.
- `scratchpad_contracts.py` and `scratchpad_contracts.pyi`: direct Deal
  aliases and typed declarations; no executable forwarding functions.
- `scratchpad_geometry.py`, `scratchpad_specifications.py` and
  `scratchpad_geometry_contracts.py`: shared value types and contracted
  independent byte/geometry specifications.
- `scratchpad_types.pyi`: type-only structural Qt interfaces and the library descriptor signature.
- `scratchpad_bandit.py`: exact Bandit file metrics and finding evidence.
- `scratchpad_reports.py`: contracted analyzer-report parsing and validation.
- `scratchpad_radon.py`: independently parsed Radon declaration scope
  and grade evidence.
- `scratchpad_summary.py`: independently reconciled Pylint and BasedPyright
  diagnostic-category vectors.
- `scratchpad_contract_audit.py`: strict all-function Deal inventory,
  including unit tests, duplicate checks and per-function deficits.
- `scratchpad_json.py`: duplicate-member rejection at JSON decoding.
- `scratchpad_report_values.py`: typed validation of JSON report values.
- `scratchpad_diagnostics.py`: exact approved Qt diagnostic identity.
- `scratchpad_route_contracts.py`: closed route vocabulary and payload checks.
- `tests/test_json_evidence.py`: ambiguous JSON, contract witnesses and
  fail-closed gate regressions.
- `tests/test_new_contracts.py`: direct tests of newly covered validators.
- `tests/test_scratchpad.py`: toolbar, keypad and shortcut-toggle tests.
- `tests/test_tabs.py`: native tab lifecycle, focus, policy and isolation tests.
- `tests/test_clipboard.py`, `test_deletion.py`, `test_editor_input.py`:
  native Qt/Scintilla feature and isolation regressions.
- `tests/widget_fixture.py`: shared native-widget and QtTest fixture.
- `tests/test_contracts.py`: Deal introspection and negative controls.
- `tests/test_swap_contracts.py`: whole-tab and mixed selected/whole
  native swap regressions, actual validator coverage and negative witnesses.
- `tests/swap_context.py`: contracted native context snapshots and both
  real swap sequence observers.
- `tests/test_native_reads.py`: bounded native byte reads, their contract
  witnesses, selected-only Copy and reentrant Cut protection.
- `tests/test_paste_contracts.py`: exact native paste evidence and
  same-tab clipboard-read reentrancy protection.
- `tests/test_startup.py`: isolated native startup, individual Deal
  witnesses and actual Qt event-loop exit.
- `tests/test_contract_scope.py`: explicit function classification, minimum
  contract counts and source-comment coverage.
- `requirements.txt`: pinned Deal and conditional typing-extensions backport.
- [CONTRACTS.md](CONTRACTS.md): contract counts, zero-exemption scope and limits.
- [CREDITS.md](CREDITS.md): upstream software credits and license references.
- [AI_DISCLOSURE.md](AI_DISCLOSURE.md): AI contribution, validation and file hashes.
- `NOTES.md`: design rationale and limitations.
- `LICENSE`: AGPL-3.0 license of this project.

### Python helper interface migration (cycle 4)

The graphical controls and shortcut policy are unchanged. Two Python
helper interfaces intentionally changed with the repository owner's approval.
Direct Python callers should construct a record instead of passing six
routing arguments, and read the plan's caret list rather than using the
returned value itself as a list:

```python
from scratchpad import Key, KeyEvent, Mod, route_key, typing_carets

decision = route_key(
    KeyEvent(
        key=int(Key.Key_A), modifiers=Mod.NoModifier,
        enabled=True, repeat=False, value="a",
    )
)
plan = typing_carets([(1, 2)], size=2, length=3)
assert plan.carets == [(3, 3)]
assert plan.final_length == 4
```

The editor checks the byte count reported by each native replacement and
the final document length before restoring the planned carets. If the
native result disagrees, no further planned edits/caret restoration are
attempted, and a warning (counts only, not scratchpad contents) is emitted.
This is failure detection, not transactional rollback: undo is disabled.

In cycle 14, the internal Editor constructor takes a native QTabWidget
(or None for standalone editors) instead of an active-page callback. The
GUI retains the same tab and keyboard behavior. The command dispatcher
accepts Qt clicked(bool) directly, including mouse-only arrow commands.

Cycle 15 increases library reuse without changing GUI commands:
QScintilla accepts QColor directly, Python regular expressions classify
insertable Unicode, and standard bytes codecs validate clipboard text.
The redundant palette_color Python utility (including its historical
scratchpad re-export) is retired. Internal/developer callers of the old
pairs, integers and separate helpers now use range_check with an explicit
mode ("pairs", "integers" or "separate"); malformed numeric pairs return
False rather than triggering a nested precondition. Developer report
callers use report_value(value, int), report_value(value, ReportObject),
report_value(value, ReportRecords) or report_value(value, str), replacing
report_count/report_object. The private utf8 helper was also retired.

Cycle 16 unifies clipboard inspection and verified writes in a single
stateless native callable. Python integrations using the former Clipboard
class or its read/write/qt members must migrate to:

```python
from scratchpad import clipboard_transfer

incoming = clipboard_transfer().payload  # bytes or None for nontext
verified = clipboard_transfer(b"plain text").verified  # True or False
cleared = clipboard_transfer("clear").verified  # Explicit native clear
```

The native Qt handle is acquired on each transfer, not cached as
clipboard.qt. Injected clipboard backends are now callables accepting
None for read, bytes (including b"") for text writes, or the literal
"clear" for explicit native clearing, and returning ClipboardResult (from
scratchpad_clipboard). The result records
MIME availability, textual status, observed bytes, write verification
(None for a read) and Windows newline fallback. This allows contracts to
verify the evidence without rereading mutable external clipboard state.
The explicit clear request is separate from an empty text write.

For Python embedding, `start_application(arguments)` returns the actual
Qt application and visible scratchpad window as a tuple; keep both alive
while running `app.exec()`. Existing `scratchpad.main()` callers still
receive the integer Qt exit code. The command-line and Windows launchers
are unchanged.

The developer-only scratchpad_quality.main() now returns a GateResult
containing the analyzed file list, callback line and per-tool outcomes;
use main().exit_code for the previous integer return. Running the script
directly continues to produce the same process exit status.

The original Textadept Lua configuration, GTK/Qt patch snippets and Tkinter
prototype are preserved in Git history, but removed from the current source
tree because they are not used by the standalone application.

QScintilla, Qt and Scintilla remain external dependencies under their own
licenses. The program does not fork or redistribute their library sources.

## Source comments

Every named Python function, predicate lambda and individual Deal
declaration has an explanatory source comment. Project-authored
source, stubs, tests, configuration and documentation begin with a
purpose comment. The standard AGPL-3.0 license remains unchanged;
the original binary screenshot is supplied by the project owner, and the
current screenshot was captured from the running app. The scope regression
audits all 81 executable named production and development functions:
79 have at least fifteen contracts; two remain below the requested
target. Cycle 37 extended the strict audit to tests and nested callables.
Cycle 38 covers 397 named functions in 60 Python files.
89 meet 15+; 308 remain below target, with a combined gap of 4604.
There are 1504 direct Deal attachments (1350 production/development,
154 in tests). The strict audit exits nonzero until every named
function reaches the minimum without repeated declarations or labels.
The test suite remains a separate behavioral signal.
Cycle 38 adds 80 test-side attachments. Both real swap observers
now verify ten unchanged tab, window and editor properties alongside
their five original outcome checks. Three regression methods independently
verify actual validator coverage; all existing test cases are retained.
Cycle 36 rejects repeated decoded JSON object member names across all six
structured analyzer formats, preserving unique members and their order.
Cycle 35 reconciles every Pylint and BasedPyright diagnostic category
against its independent summary tally, rejecting same-total category
substitutions while preserving the existing raw counts and scope policy.
Cycle 34 reconciles each Radon outer function, class and method by file,
name, kind and source position against Python AST declarations. Exact
A-F grade intervals are checked against reported scores; the C-F review
threshold is unchanged.
Cycle 33 reconciles exact Bandit file scope, per-file severity and confidence
counts, and rejects skipped/suppressed checks. It requires an absolute
interpreter path before launching the developer analyzer. Both remaining
Bandit warnings are still visible and unapproved.
Cycle 32 adds the zoom reset and always-on-top controls, preserves all
1198 prior direct decorator ASTs, and places the native window in its
own module while retaining the historical Scratchpad import.
Cycle 31 enforces the trusted development module roster independently
of Deal and adds bounded analyzer execution with failure continuation.
Cycle 30 identifies the exact first malformed report record/key and
adds individual negative witnesses for its 13 postconditions.
Cycle 29 isolates MIME observation and shares immutable swap-target
validation across reentrant clipboard boundaries.
Cycle 28 adds two independently contracted analyzer-evidence helpers
and hardens installed analyzer execution against module shadowing.
Cycle 27 adds a 17-contract shell-free shared Python process runner,
with independent negative witnesses for every pre/postcondition.
The original byte and key predicates remain intact in immutable typed
tables. Cycle 25 adds a 16-contract native zoom function and one initial-zoom
constructor contract. Cycle 24 contracts the shared text-write acceptance policy, strengthens
selected swaps and promotes the native enum lookup to 15 contracts.
Cycle 23 replaces the redundant modifier getter with a read-only
standard-library descriptor, strengthens enum exception reasons and
adds exact Cut/Copy evidence. Cycle 22 isolated native startup with
19 direct contracts and added exact native Paste evidence.
The legacy main() retains its integer exit-code API. All previously
qualifying functions still meet the fifteen-contract target. The
strict audit individually enumerates every remaining shortfall by
source location and count; no artificial padding is used to claim
complete compliance. Under the cycle 37 policy, test functions and
helpers are inside the executable audit. Type-only signatures and
anonymous predicate specifications remain declaration/specification
source rather than executable named functions. See [CONTRACTS.md](CONTRACTS.md)
for the inventory and limits of runtime checking.

## Static analysis

See [STATIC_ANALYSIS.md](STATIC_ANALYSIS.md) for the measured reduction
cycles, remaining diagnostics, exact analyzer versions and reproducible
commands. Optional analysis dependencies are listed in
[requirements-dev.txt](requirements-dev.txt). The analysis includes the
tests, including all deliberate contract-negative controls.

Cycle 26 runs all nine requested tools: Ruff, Prospector, Radon,
Vulture, Bandit, Pyflakes, Flake8, Pylint and BasedPyright. See the
latest measured counts in [STATIC_ANALYSIS.md](STATIC_ANALYSIS.md).
Cycle 27 reduces grade C-F complexity findings from 14 to 7,
Vulture candidates from 240 to 102 and Bandit warnings from 7 to 3.
Cycle 28 reduces Radon C-F findings from 7 to 3 and Vulture from
102 to zero. Cycle 29 reduces Radon C-F findings from 3 to 1. Cycle 30 removes
the remaining Radon C-F finding and replaces runtime random generation
with all 300 original frozen cases plus all 1089 ordered endpoint pairs.
Cycle 32 adds both requested controls with eight new feature regression
tests and a Bandit output check.
Bandit runs in JSON quiet mode to prevent its progress bar contaminating
the structured report above 50 paths; the tests and findings are unchanged.
Cycle 31 hardens the existing subprocess boundary without changing
Bandit counts. The two remaining low-severity Bandit warnings remain
unapproved; the pinned analyzer rules remain unchanged.
No new exemptions, suppressed checks or removed negative controls
are used. The developer-only gate reports raw and unapproved counts. Radon
grades C-F are review findings (complexity greater than 10), and
Bandit and Vulture findings are included without new exemptions.
These review counts are not proof of defects: Vulture estimates
confidence and Radon measures complexity. The expanded gate returns
nonzero while any unapproved findings remain, even if the tools
themselves ran successfully. The gate permits
inspection of the explicitly named installed Qt extension modules in
Pylint/Prospector without suppressing member checks or other rules.
The gate also verifies JSON summary counts, available scope tallies,
the expected Prospector tools and its effective Qt allow-list, and
continues running later tools after a subprocess failure or a 600-second
per-analyzer timeout. Timeout evidence is logged without interpreting
an incomplete report, and the gate fails closed. The gate now
recursively includes every authored .py file, including nested tests,
except generated local environments, caches and build output. The two
type-only .pyi files are checked separately with all nine tools; Vulture
uses the full source context and Radon natively emits no blocks for
.pyi declarations. Neither declaration-only signatures nor anonymous
predicates are executable named functions.

Cycle 37 also checks all repository .sh files with ShellCheck and
`bash -n`. Install ShellCheck with the operating system package manager
(for Debian/Ubuntu: `sudo apt-get install shellcheck`).

Run all verification stages separately so a failing contract or lint
gate cannot hide the remaining logs:

```bash
.venv/bin/python scratchpad_quality.py
.venv/bin/python scratchpad_contract_audit.py
bash check-python-stubs.sh .venv/bin/python
bash check-shell.sh
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
```

A nonzero contract audit or stub gate is expected until the recorded
shortfalls are resolved; it does not mean those checks were skipped.
The owner confirmed cycle 16 on computer10 (6bdfade): all 130 tests passed
in 7.631 seconds with raw counts 1/0/0/0/1 and zero actionable findings.
The owner confirmed cycle 15 on computer10 (385d145): all 126 tests passed
in 6.921 seconds with raw counts 1/0/0/0/1 and zero actionable findings.
The owner also confirmed the same raw counts and zero actionable findings
on computer10 at 9b7b180: the gate exited 0 and all 87 tests passed
in 1.779 seconds. The owner subsequently confirmed the stricter cycle 8 gate at d68b43d:
identical raw counts, zero actionable findings, gate exit 0 and all
93 tests passed in 1.765 seconds on computer10. The owner also confirmed
the source documentation revision (401bbcd): the same analyzer counts,
zero actionable findings and 93 tests passed in 1.786 seconds. The
combined exit was reconstructed as 0 from the recorded reports,
not explicitly printed.
Use trusted installed dependencies:

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python scratchpad_quality.py
```

See STATIC_ANALYSIS.md for the raw counts, scope of the exceptions and
reproduction commands, and CONTRACTS.md for the current contracts.
