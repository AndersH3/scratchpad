# scratchpad

A minimal, button-only GUI clipboard scratchpad adapted from **Textadept**.

The standard menu bar, tabs, margins, and save prompts are removed and replaced with five clickable buttons backed by Scintilla multi-range selections:

- **Cut**
- **Copy**
- **Paste**
- **Select All**
- **Invert Selection** (creates true disconnected selections; clicking twice restores the original selection)

Text is copied in from and out to other editors or text fields/online editors—nothing is saved to disk. Both leading and trailing spaces, tabs, and newlines are stripped on clipboard operations, and line endings are normalized to `\n`.

## Repository Contents

| Path | Description |
| :--- | :--- |
| `init.lua` | Complete Textadept Lua configuration (`~/.textadept/init.lua`) with the 5 multi-range actions, UI stripping, shortcut overrides, quit-without-saving, and `strip_whitespace()`. |
| `patches/gtk_toolbar.c` | C snippet to hide the GTK 3 menu bar and pack the 5-button toolbar calling `toolbar_action(name)`. |
| `patches/qt_toolbar.cpp` | C++ snippet to hide the Qt 5/6 menu bar and add the 5-button toolbar calling `toolbar_action(name)`. |
| `prototypes/tkinter_scratchpad.py` | Earlier single-file Python/Tkinter prototype (without whitespace stripping or shortcut overrides). |
| `NOTES.md` | Summary of minimal GUI editor comparisons and why Textadept / Tkinter / CodeMirror 6 were shortlisted for multi-range Invert Selection. |

## Setup

### 1. Install the Lua script

Copy `init.lua` into your Textadept user config directory:

```bash
mkdir -p ~/.textadept
cp init.lua ~/.textadept/init.lua
```

### 2. Locate the menu bar and Lua state in your Textadept source tree

Run from the root of your Textadept checkout:

```bash
ls src/
grep -rn "gtk_menu_bar_new\|QMenuBar\|menuBar(" src/
grep -rn "menubar" src/
grep -rn "lua_State" src/
```

Note the frontend source file (GTK 3 or Qt 5/6), where the menu bar is created and packed, and the exact `lua_State *` variable name (commonly `lua` or `L`).

### 3. Apply the toolbar patch

- **GTK 3:** Insert the helpers from `patches/gtk_toolbar.c`, replace `LUA_STATE`, hide `menubar` with `gtk_widget_set_no_show_all(menubar, TRUE)` / `gtk_widget_hide(menubar)`, and pack `create_button_toolbar()` at the top of the main vertical `GtkBox` before the editor pane.
- **Qt 5/6:** Insert the code from `patches/qt_toolbar.cpp` in the main window constructor (making sure `<QPushButton>`, `<QToolBar>`, and Lua C headers are included) and replace `LUA_STATE`.

### 4. Rebuild Textadept

Check whether your checkout uses CMake or Make:

```bash
# CMake:
cmake -B build
cmake --build build -j

# Or Make:
make -C src
```

If `LUA_STATE`, `lua_getglobal`, or `LUA_OK` is undeclared, check `grep -rn "LUA_OK\|extern lua_State" src/` and include the declaring header (wrapped in `extern "C"` in C++ if needed).

### 5. Verify

1. Confirm menus, tabs, and line-number margins are hidden and only the 5 buttons sit above the editor.
2. Type or paste `one two three`, select `two`, and click **Invert Selection** (`one ` and ` three` highlight). Click **Copy** and paste elsewhere to confirm leading/trailing whitespace and newlines are stripped.
3. Click **Invert Selection** again to confirm `two` is re-selected.
4. Test **Cut**, **Paste**, and **Select All**.
5. Close the window with unsaved text—it should exit immediately with no save prompt.

Check your built binary's `--help` output for its no-session startup flag if you want it to launch empty every time.

## Customization Notes (`init.lua`)

- **Wrapping:** Change `view.WRAP_WORD` to `view.WRAP_NONE` if you mainly paste code or indented text.
- **Disjoint selection separator:** Change `table.concat(parts)` in `copy()` to `table.concat(parts, '\n')` to separate disconnected chunks with a newline.
- **Per-line leading whitespace:** Uncomment `s = s:gsub('\n[ \t]+', '\n')` inside `strip_whitespace()` to also strip leading spaces/tabs on every subsequent line.
- **Whitespace-only clipboard:** Pasting only spaces/tabs/newlines returns early without wiping your current selection. Copying only whitespace writes an empty string to the clipboard.
