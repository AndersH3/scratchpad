<!-- Attribution, upstream dependencies and licensing information. -->

# Software credits and licenses

Scratchpad is maintained in [AndersH3/scratchpad](https://github.com/AndersH3/scratchpad).
Its project license is [AGPL-3.0](LICENSE). The following independent software
projects provide the functionality reused by Scratchpad. Their authors and
contributors deserve credit; their licenses remain their own. The standard
AGPL-3.0 text in LICENSE is kept byte-for-byte unchanged, including its
original title rather than a project-specific comment header.

| Software / contributors | Use in Scratchpad | Upstream license information |
|---|---|---|
| [Scintilla](https://www.scintilla.org/) — Neil Hodgson and contributors | Native document buffer, Unicode positions, selection, caret movement, line layout and editing | [Scintilla's permissive license](https://www.scintilla.org/License.txt) |
| [QScintilla](https://riverbankcomputing.com/software/qscintilla/intro) — Riverbank Computing, Neil Hodgson and contributors | Qt port/binding of Scintilla, including the raw widget and native messages | GPL v3 or commercial licensing; see upstream page |
| [Qt](https://www.qt.io/) — Qt Project, The Qt Company and contributors | Widgets, native QTabWidget/QTabBar, layouts, palette, font database, clipboard, event loop, input methods and QtTest | [Open-source GPL/LGPL and commercial options](https://www.qt.io/development/open-source-lgpl-obligations); exact terms depend on module/build |
| [PyQt5 / PyQt6](https://riverbankcomputing.com/software/pyqt) — Riverbank Computing and contributors | Python bindings for Qt and QtTest | GPL v3 or commercial licensing |
| [SIP](https://www.riverbankcomputing.com/software/sip/) — Phil Thompson, Riverbank Computing and contributors | Writable buffer pointer for retrieving exact Scintilla bytes; binding support | The tested Debian PyQt5-sip package uses BSD-2-Clause; consult the installed package's copyright information for the precise build |
| [Python](https://www.python.org/) — Python Software Foundation and contributors | Interpreter, byte methods, sorting, regular expressions, itertools, bisect, dataclasses, logging and unittest (including mock) | [PSF licensing and included third-party notices](https://docs.python.org/3/license.html) |
| [Deal](https://github.com/life4/deal) — Gram (Orsinium) and contributors | Runtime design-by-contract checks and contract introspection | [MIT license](https://deal.readthedocs.io/details/recipes.html); pinned release [4.24.6](https://pypi.org/project/deal/4.24.6/) |
| [Debian](https://www.debian.org/) — Debian Project and package maintainers | System Python, Qt and QScintilla packaging used in testing/deployment | Individual packages have their own licenses and copyright notices |
| [typing-extensions](https://github.com/python/typing_extensions) — Python typing contributors | Backport of typing.override on Python 3.10/3.11; pinned 4.16.0 for analysis of both import paths in the optional development environment | [Upstream license](https://github.com/python/typing_extensions/blob/main/LICENSE) |

The previous Textadept-based configuration and prototype were superseded
by the direct Scintilla approach; [Textadept](https://orbitalquark.github.io/textadept/)
and [SciTE](https://www.scintilla.org/SciTE.html) are acknowledged for
context, not represented as present runtime dependencies.

This repository does not vendor, patch, or redistribute these libraries'
source trees or binary distributions. Installing or redistributing a package
requires respecting the terms and notices of its actual installed version.
The links above are credits and references, not a blanket relicensing of
third-party software or a legal compatibility determination.

AI-assisted project work is described in [AI_DISCLOSURE.md](AI_DISCLOSURE.md).

## Native keyboard mapping references

The keypad fallback uses standardized XKB keysym values from
[libxkbcommon's keysym definitions](https://github.com/xkbcommon/libxkbcommon/blob/master/include/xkbcommon/xkbcommon-keysyms.h)
and standard Linux evdev XKB keycodes from the system XKB configuration
(`/usr/share/X11/xkb/keycodes/evdev`). Qt's Wayland/XCB backends use XKB
keyboard mapping; see [Qt Wayland input handling](https://codebrowser.dev/qt6/qtbase/src/plugins/platforms/wayland/qwaylandinputdevice.cpp.html).
Thanks to the libxkbcommon, XKeyboardConfig, Linux kernel and Qt contributors.
Only numeric interface constants are used; no additional library dependency
or copied implementation is included.

## Development and static-analysis tools

The optional checks described in [STATIC_ANALYSIS.md](STATIC_ANALYSIS.md)
use [Pylint](https://github.com/pylint-dev/pylint),
[Prospector](https://github.com/prospector-dev/prospector),
[BasedPyright](https://github.com/DetachHead/basedpyright),
[Ruff](https://github.com/astral-sh/ruff), and
[Flake8](https://github.com/PyCQA/flake8), including Flake8 plugins and the
analyzers Prospector invokes. Credit to their maintainers and contributors;
the tools and their respective licenses are separate from this application.
They are not vendored or required to run Scratchpad.
