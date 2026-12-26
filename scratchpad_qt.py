"""Select one complete Qt/QScintilla binding and share its native types.

Keeping this compatibility boundary separate prevents the editor and keyboard
policy from detecting or importing different Qt versions in one process.
"""

from typing import TYPE_CHECKING

# Check the Scintilla binding first. Qt6 itself may be installed without
# QScintilla, in which case the application must use Qt5 consistently.
# The primary static-analysis target is Debian's PyQt5 SIP stubs.
# Runtime still prefers a complete PyQt6 installation.
if TYPE_CHECKING:
    from PyQt5 import Qsci, QtCore, QtGui, QtWidgets, sip

    ModifierFlags = QtCore.Qt.KeyboardModifier | QtCore.Qt.KeyboardModifiers
else:
    try:
        from PyQt6 import Qsci, QtCore, QtGui, QtWidgets, sip
    except ImportError:
        from PyQt5 import Qsci, QtCore, QtGui, QtWidgets, sip
    ModifierFlags = type(QtCore.Qt.KeyboardModifier.NoModifier) | type(
        QtCore.Qt.KeyboardModifier.NoModifier
        | QtCore.Qt.KeyboardModifier.ShiftModifier
    )


__all__ = [
    "Event",
    "Key",
    "Mod",
    "Qsci",
    "Qt",
    "QtCore",
    "QtGui",
    "QtWidgets",
    "S",
    "sip",
]

Qt = QtCore.Qt
Key = Qt.Key
Mod = Qt.KeyboardModifier
Event = QtCore.QEvent.Type
S = Qsci.QsciScintillaBase
