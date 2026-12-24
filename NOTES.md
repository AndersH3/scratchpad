# Editor Selection Notes

## Goal
Find the smallest open-source GUI text editor (excluding library size) that can be stripped down to a menu-free clipboard scratchpad with five buttons: **Cut**, **Copy**, **Paste**, **Select All**, and **Invert Selection**.

## Why Invert Selection Narrows the Field
Inverting a selection in the middle of a document produces **two disconnected selections** (before and after).

- **No true multi-range selection natively:** Qt `QPlainTextEdit` (`No2Pads`), FLTK `Fl_Text_Editor`, and GTK `GtkSourceView` (`Janus`). Implementing Invert Selection there requires custom highlight overlays and custom editing handlers.
- **Native multi-range selection:**
  - **Textadept (Scintilla):** Small app shell (capped under ~2,000 lines of C/C++ and ~4,000 lines of Lua, MIT), built-in multiple selections once enabled, Lua API handles everything except native toolbar buttons (which require a small GTK/Qt C/C++ patch).
  - **Tkinter / Tcl/Tk (`Text` widget):** `"sel"` is a tag supporting arbitrary disconnected ranges natively; minimal single-file Python prototype included at `prototypes/tkinter_scratchpad.py`.
  - **CodeMirror 6 (e.g. Tauri 2 shell):** Native multi-range selection and easy HTML toolbar replacement.

## Clipboard Design Decisions
- Source/destination: text fields and online editors (not general HTML web pages), so no NBSP/smart-quote/blank-line HTML scrubbing is added.
- `ui.clipboard_text` automatically reads plain UTF-8 text and drops rich formatting.
- `strip_whitespace()` normalizes `\r\n` / `\r` to `\n`, drops spaces/tabs before newlines, and trims leading and trailing spaces, tabs, and newlines.
