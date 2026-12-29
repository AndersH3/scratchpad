# Independent native Qt/Scintilla state and result specifications.
"""Read-only checks of the editor configuration and byte geometry."""

from collections.abc import Callable, Sequence
from typing import TypedDict, cast

from scratchpad_geometry import Range
from scratchpad_geometry_contracts import (
    contains_inputs,
    no_fabricated_coverage,
)
from scratchpad_qt import STRONG_FOCUS, Event, Qt, QtCore, QtGui, S, sip
from scratchpad_specifications import range_check


class EditorState(TypedDict):
    """The native editor used by shared boundary checks."""

    self: S


STATE: tuple[Callable[[EditorState], bool], ...] = (
    # UTF-8 byte coordinate mode.
    lambda _: _["self"].SendScintilla(S.SCI_GETCODEPAGE) == S.SC_CP_UTF8,
    # LF is the native insertion newline.
    lambda _: _["self"].SendScintilla(S.SCI_GETEOLMODE) == S.SC_EOL_LF,
    # Multiple native selections remain enabled.
    lambda _: bool(_["self"].SendScintilla(S.SCI_GETMULTIPLESELECTION)),
    # Additional carets participate in typing.
    lambda _: bool(
        _["self"].SendScintilla(S.SCI_GETADDITIONALSELECTIONTYPING)
    ),
    # Virtual space cannot create phantom offsets.
    lambda _: _["self"].SendScintilla(S.SCI_GETVIRTUALSPACEOPTIONS) == 0,
    # Wrapping remains word based.
    lambda _: _["self"].SendScintilla(S.SCI_GETWRAPMODE) == S.SC_WRAP_WORD,
    # Editor has no native margins.
    lambda _: _["self"].SendScintilla(S.SCI_GETMARGINS) == 0,
    # Undo collection remains disabled.
    lambda _: not _["self"].SendScintilla(S.SCI_GETUNDOCOLLECTION),
    # No stored undo action is available.
    lambda _: not _["self"].SendScintilla(S.SCI_CANUNDO),
    # No stored redo action is available.
    lambda _: not _["self"].SendScintilla(S.SCI_CANREDO),
    # Native selection set contains a caret.
    lambda _: _["self"].SendScintilla(S.SCI_GETSELECTIONS) >= 1,
    # Main selection index identifies a caret.
    lambda _: (
        0
        <= _["self"].SendScintilla(S.SCI_GETMAINSELECTION)
        < _["self"].SendScintilla(S.SCI_GETSELECTIONS)
    ),
    # Document retains at least one logical line.
    lambda _: _["self"].SendScintilla(S.SCI_GETLINECOUNT) >= 1,
    # Current position is inside byte document.
    lambda _: (
        0
        <= _["self"].SendScintilla(S.SCI_GETCURRENTPOS)
        <= _["self"].SendScintilla(S.SCI_GETLENGTH)
    ),
    # Anchor is inside byte document.
    lambda _: (
        0
        <= _["self"].SendScintilla(S.SCI_GETANCHOR)
        <= _["self"].SendScintilla(S.SCI_GETLENGTH)
    ),
    # Editor rejects native drop delivery.
    lambda _: not _["self"].acceptDrops(),
    # Viewport rejects native drop delivery.
    lambda _: (
        (view := _["self"].viewport()) is not None and not view.acceptDrops()
    ),
    # Native context editing menu is disabled.
    lambda _: (
        _["self"].contextMenuPolicy()
        == Qt.ContextMenuPolicy.PreventContextMenu
    ),
    # Editor retains strong typing focus.
    lambda _: _["self"].focusPolicy() == STRONG_FOCUS,
    # Document is writable for scratchpad edits.
    lambda _: not _["self"].SendScintilla(S.SCI_GETREADONLY),
    # Selection anchors stay inside document.
    lambda _: all(
        0
        <= _["self"].SendScintilla(S.SCI_GETSELECTIONNANCHOR, i)
        <= _["self"].SendScintilla(S.SCI_GETLENGTH)
        for i in range(_["self"].SendScintilla(S.SCI_GETSELECTIONS))
    ),
    # Selection carets stay inside document.
    lambda _: all(
        0
        <= _["self"].SendScintilla(S.SCI_GETSELECTIONNCARET, i)
        <= _["self"].SendScintilla(S.SCI_GETLENGTH)
        for i in range(_["self"].SendScintilla(S.SCI_GETSELECTIONS))
    ),
    # Editor has live internal viewport.
    lambda _: (
        (view := _["self"].viewport()) is not None and not sip.isdeleted(view)
    ),
    # Selection mode is stream after explicit reset.
    lambda _: (
        _["self"].SendScintilla(S.SCI_GETSELECTIONMODE) == S.SC_SEL_STREAM
    ),
    # Selection reset disables movement extension.
    lambda _: not _["self"].SendScintilla(S.SCI_GETMOVEEXTENDSSELECTION),
)


class LengthResult(EditorState):
    """The native byte-length result."""

    result: int


LENGTH: tuple[Callable[[LengthResult], bool], ...] = (
    # Byte length agrees with native text length.
    lambda _: _["result"] == _["self"].SendScintilla(S.SCI_GETTEXTLENGTH),
    # Length covers the current position.
    lambda _: _["self"].SendScintilla(S.SCI_GETCURRENTPOS) <= _["result"],
    # Length covers the current anchor.
    lambda _: _["self"].SendScintilla(S.SCI_GETANCHOR) <= _["result"],
    # Length covers all selection starts.
    lambda _: all(
        _["self"].SendScintilla(S.SCI_GETSELECTIONNSTART, i) <= _["result"]
        for i in range(_["self"].SendScintilla(S.SCI_GETSELECTIONS))
    ),
    # Length covers all selection ends.
    lambda _: all(
        _["self"].SendScintilla(S.SCI_GETSELECTIONNEND, i) <= _["result"]
        for i in range(_["self"].SendScintilla(S.SCI_GETSELECTIONS))
    ),
    # Length covers the final line start.
    lambda _: (
        _["self"].SendScintilla(
            S.SCI_POSITIONFROMLINE,
            _["self"].SendScintilla(S.SCI_GETLINECOUNT) - 1,
        )
        <= _["result"]
    ),
    # The final logical line ends exactly at EOF, including empty trailing
    # lines.
    lambda _: (
        _["self"].SendScintilla(
            S.SCI_GETLINEENDPOSITION,
            _["self"].SendScintilla(S.SCI_GETLINECOUNT) - 1,
        )
        == _["result"]
    ),
    # Convert the returned byte boundary back to the final native line.
    lambda _: (
        _["self"].SendScintilla(S.SCI_LINEFROMPOSITION, _["result"])
        == _["self"].SendScintilla(S.SCI_GETLINECOUNT) - 1
    ),
    # Native Unicode character navigation cannot move beyond EOF.
    lambda _: (
        _["self"].SendScintilla(S.SCI_POSITIONAFTER, _["result"])
        == _["result"]
    ),
    # Independently check the final line's start plus byte length.
    lambda _: (
        _["self"].SendScintilla(
            S.SCI_POSITIONFROMLINE,
            last := _["self"].SendScintilla(S.SCI_GETLINECOUNT) - 1,
        )
        + _["self"].SendScintilla(S.SCI_LINELENGTH, last)
        == _["result"]
    ),
)


class BytesResult(EditorState):
    """A bounded or complete byte snapshot and its native source."""

    span: Range | None
    result: bytes


BYTES: tuple[Callable[[BytesResult], bool], ...] = (
    # First byte matches the native start of the requested extent.
    lambda _: (
        not _["result"]
        or _["result"][0]
        == (_["self"].SendScintilla(
            S.SCI_GETCHARAT, _["span"][0] if _["span"] else 0
        ) & 255)
    ),
    # Last byte matches the native end of the requested extent.
    lambda _: (
        not _["result"]
        or _["result"][-1]
        == (_["self"].SendScintilla(
            S.SCI_GETCHARAT,
            (_["span"][1] if _["span"] else len(_["result"])) - 1,
        ) & 255)
    ),
    # Every native line-end position inside the requested extent corresponds
    # to an actual CR/LF byte, using only the intersected native lines.
    lambda _: all(
        _["result"][pos - start:pos - start + 1] in (b"\r", b"\n")
        for start, stop in (
            _["span"] if _["span"] is not None else (0, len(_["result"])),
        )
        for line in range(
            _["self"].SendScintilla(S.SCI_LINEFROMPOSITION, start),
            min(
                _["self"].SendScintilla(S.SCI_LINEFROMPOSITION, stop) + 1,
                _["self"].SendScintilla(S.SCI_GETLINECOUNT) - 1,
            ),
        )
        if start <= (
            pos := _["self"].SendScintilla(S.SCI_GETLINEENDPOSITION, line)
        ) < stop
    ),
)


class RangeResult(EditorState):
    """Snapshot of native selection byte ranges."""

    result: list[Range]


RAW: tuple[Callable[[RangeResult], bool], ...] = (
    # Native range starts reflect anchor and caret.
    lambda _: all(
        start
        == min(
            _["self"].SendScintilla(S.SCI_GETSELECTIONNANCHOR, i),
            _["self"].SendScintilla(S.SCI_GETSELECTIONNCARET, i),
        )
        for i, (start, _end) in enumerate(_["result"])
    ),
    # Native range ends reflect anchor and caret.
    lambda _: all(
        end
        == max(
            _["self"].SendScintilla(S.SCI_GETSELECTIONNANCHOR, i),
            _["self"].SendScintilla(S.SCI_GETSELECTIONNCARET, i),
        )
        for i, (_start, end) in enumerate(_["result"])
    ),
    # Main range contains native current position.
    lambda _: (
        (i := _["self"].SendScintilla(S.SCI_GETMAINSELECTION))
        < len(_["result"])
        and _["result"][i][0]
        <= _["self"].SendScintilla(S.SCI_GETCURRENTPOS)
        <= _["result"][i][1]
    ),
)


class FilterResult(TypedDict):
    """Qt filter input and consumption decision."""

    a1: QtCore.QEvent | None
    result: bool


FILTER: tuple[Callable[[FilterResult], bool], ...] = (
    # Shortcut override is consumed.
    lambda _: (
        _["a1"] is None
        or _["a1"].type() != Event.ShortcutOverride
        or _["result"] is True
    ),
    # Shortcut override is accepted.
    lambda _: (
        _["a1"] is None
        or _["a1"].type() != Event.ShortcutOverride
        or _["a1"].isAccepted()
    ),
    # Context menu event is accepted.
    lambda _: (
        _["a1"] is None
        or _["a1"].type() != Event.ContextMenu
        or _["a1"].isAccepted()
    ),
    # Routed key event is accepted.
    lambda _: (
        not isinstance(_["a1"], QtGui.QKeyEvent)
        or _["a1"].type() != Event.KeyPress
        or _["a1"].isAccepted()
    ),
    # Middle button events cannot reach native paste.
    lambda _: (
        not isinstance(_["a1"], QtGui.QMouseEvent)
        or _["a1"].type()
        not in (
            Event.MouseButtonPress,
            Event.MouseButtonRelease,
            Event.MouseButtonDblClick,
        )
        or _["a1"].button() != Qt.MouseButton.MiddleButton
        or _["result"] is True
    ),
    # Middle button events are accepted.
    lambda _: (
        not isinstance(_["a1"], QtGui.QMouseEvent)
        or _["a1"].type()
        not in (
            Event.MouseButtonPress,
            Event.MouseButtonRelease,
            Event.MouseButtonDblClick,
        )
        or _["a1"].button() != Qt.MouseButton.MiddleButton
        or _["a1"].isAccepted()
    ),
    # Drag delivery is intercepted.
    lambda _: (
        _["a1"] is None
        or _["a1"].type() not in (Event.DragEnter, Event.DragMove, Event.Drop)
        or _["result"] is True
    ),
    # Drag delivery is explicitly ignored.
    lambda _: (
        _["a1"] is None
        or _["a1"].type() not in (Event.DragEnter, Event.DragMove, Event.Drop)
        or not _["a1"].isAccepted()
    ),
    # Ordinary mouse movement is not swallowed.
    lambda _: (
        _["a1"] is None
        or _["a1"].type() != Event.MouseMove
        or _["result"] is False
    ),
)


class Replacement(EditorState):
    """Native replace inputs, retained for result geometry."""

    ranges: Sequence[Range]
    data: bytes


REPLACE: tuple[Callable[[Replacement], bool], ...] = (
    # Replacement collapses the main selection.
    lambda _: (
        _["self"].SendScintilla(S.SCI_GETANCHOR)
        == _["self"].SendScintilla(S.SCI_GETCURRENTPOS)
    ),
    # Replacement discards secondary selections.
    lambda _: _["self"].SendScintilla(S.SCI_GETSELECTIONS) == 1,
    # Replacement caret follows the inserted bytes.
    lambda _: (
        not _["ranges"]
        or _["self"].SendScintilla(S.SCI_GETCURRENTPOS)
        == _["ranges"][0][0] + len(_["data"])
    ),
    # Inserted first byte matches replacement.
    lambda _: (
        not _["data"]
        or not _["ranges"]
        or (_["self"].SendScintilla(S.SCI_GETCHARAT, _["ranges"][0][0]) & 255)
        == _["data"][0]
    ),
    # Inserted last byte matches replacement.
    lambda _: (
        not _["data"]
        or not _["ranges"]
        or (
            _["self"].SendScintilla(
                S.SCI_GETCHARAT, _["ranges"][0][0] + len(_["data"]) - 1
            )
            & 255
        )
        == _["data"][-1]
    ),
)


CANONICAL: tuple[Callable[[RangeResult], bool], ...] = (
    # Canonical union covers every native selected interval.
    lambda _: contains_inputs(
        [
            (
                _["self"].SendScintilla(S.SCI_GETSELECTIONNSTART, i),
                _["self"].SendScintilla(S.SCI_GETSELECTIONNEND, i),
            )
            for i in range(_["self"].SendScintilla(S.SCI_GETSELECTIONS))
        ],
        False,
        _["result"],
    ),
    # Canonical union cannot fabricate selected bytes.
    lambda _: no_fabricated_coverage(
        [
            (
                _["self"].SendScintilla(S.SCI_GETSELECTIONNSTART, i),
                _["self"].SendScintilla(S.SCI_GETSELECTIONNEND, i),
            )
            for i in range(_["self"].SendScintilla(S.SCI_GETSELECTIONS))
        ],
        False,
        _["result"],
    ),
    # Canonical selection snapshot matches native empty flag.
    lambda _: (
        bool(_["result"])
        == (not _["self"].SendScintilla(S.SCI_GETSELECTIONEMPTY))
    ),
    # The public result is a materialized list rather than an iterator.
    lambda _: isinstance(cast(object, _["result"]), list),
    # Native API coordinates must be two-element tuples.
    lambda _: range_check(_["result"], "pairs"),
    # No Boolean, float or overloaded integer can masquerade as an offset.
    lambda _: range_check(_["result"], "integers"),
    # Each canonical interval starts at an actual nonempty source start.
    lambda _: (
        {a for a, _b in _["result"]}
        <= {
            a
            for i in range(_["self"].SendScintilla(S.SCI_GETSELECTIONS))
            if (a := _["self"].SendScintilla(S.SCI_GETSELECTIONNSTART, i))
            < _["self"].SendScintilla(S.SCI_GETSELECTIONNEND, i)
        }
    ),
    # Each canonical interval ends at an actual nonempty source end.
    lambda _: (
        {b for _a, b in _["result"]}
        <= {
            b
            for i in range(_["self"].SendScintilla(S.SCI_GETSELECTIONS))
            if _["self"].SendScintilla(S.SCI_GETSELECTIONNSTART, i)
            < (b := _["self"].SendScintilla(S.SCI_GETSELECTIONNEND, i))
        }
    ),
    # Merging cannot increase the number of nonempty native selections.
    lambda _: (
        len(_["result"])
        <= sum(
            _["self"].SendScintilla(S.SCI_GETSELECTIONNSTART, i)
            != _["self"].SendScintilla(S.SCI_GETSELECTIONNEND, i)
            for i in range(_["self"].SendScintilla(S.SCI_GETSELECTIONS))
        )
    ),
)


PALETTE: tuple[Callable[[EditorState], bool], ...] = (
    # Normal foreground matches desktop text color.
    lambda _: (
        _["self"].SendScintilla(S.SCI_STYLEGETFORE, S.STYLE_DEFAULT)
        == int.from_bytes(bytes([c.red(), c.green(), c.blue()]), "little")
        if (
            c := _["self"].palette().color(QtGui.QPalette.ColorRole.Text)
        ).isValid()
        else True
    ),
    # Normal background matches desktop base color.
    lambda _: (
        _["self"].SendScintilla(S.SCI_STYLEGETBACK, S.STYLE_DEFAULT)
        == int.from_bytes(bytes([c.red(), c.green(), c.blue()]), "little")
        if (
            c := _["self"].palette().color(QtGui.QPalette.ColorRole.Base)
        ).isValid()
        else True
    ),
    # Main caret uses desktop text color.
    lambda _: (
        _["self"].SendScintilla(S.SCI_GETCARETFORE)
        == int.from_bytes(bytes([c.red(), c.green(), c.blue()]), "little")
        if (
            c := _["self"].palette().color(QtGui.QPalette.ColorRole.Text)
        ).isValid()
        else True
    ),
    # Additional caret uses desktop text color.
    lambda _: (
        _["self"].SendScintilla(S.SCI_GETADDITIONALCARETFORE)
        == int.from_bytes(bytes([c.red(), c.green(), c.blue()]), "little")
        if (
            c := _["self"].palette().color(QtGui.QPalette.ColorRole.Text)
        ).isValid()
        else True
    ),
    # Style size uses desktop fixed font minimum.
    lambda _: (
        _["self"].SendScintilla(S.SCI_STYLEGETSIZE, S.STYLE_DEFAULT)
        == max(
            10,
            QtGui.QFontDatabase.systemFont(
                QtGui.QFontDatabase.SystemFont.FixedFont
            ).pointSize(),
        )
    ),
    # Style zero is the actual unstyled scratchpad text, not the template.
    lambda _: (
        _["self"].SendScintilla(S.SCI_STYLEGETFORE, 0)
        == _["self"].SendScintilla(S.SCI_STYLEGETFORE, S.STYLE_DEFAULT)
    ),
    # The actual text background must receive the template background.
    lambda _: (
        _["self"].SendScintilla(S.SCI_STYLEGETBACK, 0)
        == _["self"].SendScintilla(S.SCI_STYLEGETBACK, S.STYLE_DEFAULT)
    ),
    # Style clear must copy the template's point size to the displayed text.
    lambda _: (
        _["self"].SendScintilla(S.SCI_STYLEGETSIZE, 0)
        == _["self"].SendScintilla(S.SCI_STYLEGETSIZE, S.STYLE_DEFAULT)
    ),
    # Allocate the queried native font buffer, verify its copied UTF-8 family.
    lambda _: (
        (size := _["self"].SendScintilla(S.SCI_STYLEGETFONT, 0)) >= 0
        and _["self"].SendScintilla(
            S.SCI_STYLEGETFONT, 0, sip.voidptr(buffer := bytearray(size + 1))
        )
        == size
        and bytes(buffer[:-1])
        == QtGui.QFontDatabase.systemFont(
            QtGui.QFontDatabase.SystemFont.FixedFont
        )
        .family()
        .encode("utf-8")
    ),
)
