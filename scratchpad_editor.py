# Native memory-only Scintilla editor.

"""Native Qt/Scintilla editing boundaries."""

import logging
from collections.abc import Callable, Sequence
from typing import cast

import scratchpad_contracts as deal
import scratchpad_editor_contracts as editor_contracts
import scratchpad_editor_invariants as inv
import scratchpad_native_contracts as native
import scratchpad_zoom as zoom
from scratchpad_compat import override
from scratchpad_core import (
    Range,
    merge_ranges,
    typing_carets,
    union_ranges,
)
from scratchpad_keys import (
    NAVIGATION,
    KeyEvent,
    is_keypad_navigation,
    route_key,
)
from scratchpad_qt import (
    STRONG_FOCUS,
    Event,
    Mod,
    ModifierFlags,
    Qt,
    QtCore,
    QtGui,
    QtWidgets,
    S,
    sip,
)

__all__ = [
    "WINDOWS_KEYPAD_ARROW_VIRTUAL_KEYS", "Editor",
]


# Win32 VK_NUMPAD2/4/6/8 identify physical arrow-position digit keys
# even when the Windows Qt backend omits KeypadModifier.
WINDOWS_KEYPAD_ARROW_VIRTUAL_KEYS = frozenset((0x62, 0x64, 0x66, 0x68))


class Editor(S):
    """A raw Scintilla widget; no high-level editor or file commands."""

    # Fresh tabs use the native default zoom, not another tab's offset.
    @deal.ensure(zoom.default_zoom, message="new tab is unzoomed")
    # LF is the native insertion newline.
    @deal.ensure(inv.STATE[1], message='LF is the native insertion newline')
    # Multiple native selections remain enabled.
    @deal.ensure(inv.STATE[2],
                 message='multiple native selections remain enabled')
    # Additional carets participate in typing.
    @deal.ensure(inv.STATE[3],
                 message='additional carets participate in typing')
    # Virtual space cannot create phantom offsets.
    @deal.ensure(inv.STATE[4],
                 message='virtual space cannot create phantom offsets')
    # Wrapping remains word based.
    @deal.ensure(inv.STATE[5], message='wrapping remains word based')
    # Editor has no native margins.
    @deal.ensure(inv.STATE[6], message='editor has no native margins')
    # Viewport rejects native drop delivery.
    @deal.ensure(inv.STATE[16],
                 message='viewport rejects native drop delivery')
    # Native context editing menu is disabled.
    @deal.ensure(inv.STATE[17],
                 message='native context editing menu is disabled')
    # Editor retains strong typing focus.
    @deal.ensure(inv.STATE[18], message='editor retains strong typing focus')
    # Editor refuses native drops.
    @deal.ensure(native.EDITOR_INIT_PREDICATES['p_06'],
                 message='editor refuses native drops')
    # Editor starts with no document text.
    @deal.ensure(native.EDITOR_INIT_PREDICATES['p_05'],
                 message='editor starts with no document text')
    # Native undo collection is disabled.
    @deal.ensure(native.EDITOR_INIT_PREDICATES['p_04'],
                 message='native undo collection is disabled')
    # Native document uses UTF-8 code page.
    @deal.ensure(native.EDITOR_INIT_PREDICATES['p_03'],
                 message='native document uses UTF-8 code page')
    # Tab owner is a native widget or absent.
    @deal.pre(native.EDITOR_INIT_PREDICATES['p_02'],
              message='tab container is native or absent')
    # Command dispatcher is callable.
    @deal.pre(native.EDITOR_INIT_PREDICATES['p_01'],
              message='command dispatcher is callable')
    # Construction must occur on the application's owning thread.
    @deal.pre(native.APP_PRE['p_02'],
              message='construction runs on the Qt application thread')
    # Require the QApplication before constructing native objects.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Configure a native memory-only editor and intercept forbidden GUI
    # commands.
    def __init__(
        self,
        dispatch: Callable[[str], bool],
        tab_container: QtWidgets.QTabWidget | None = None,
    ) -> None:
        super().__init__()
        self.dispatch: Callable[[str], bool] = dispatch
        # Standalone editors retain their original behavior. Tabbed editors
        # share the native container querying Qt's current page, not a second
        # independently maintained selection index.
        self._tab_container: QtWidgets.QTabWidget | None = tab_container
        self.shortcuts_enabled: bool = True
        self.setAcceptDrops(False)
        viewport = self.viewport()
        if viewport is None:
            raise RuntimeError("Scintilla viewport is unavailable")
        viewport.setAcceptDrops(False)
        # Both editor and viewport receive Qt events. Filter before native
        # QScintilla processing; unrelated events pass through unchanged.
        self.installEventFilter(self)
        viewport.installEventFilter(self)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.PreventContextMenu)
        self.setFocusPolicy(STRONG_FOCUS)
        # Scintilla has its own document and key bindings; configure the
        # byte encoding and clear commands before accepting user input.
        send = self.SendScintilla
        _ = send(S.SCI_SETCODEPAGE, S.SC_CP_UTF8)
        _ = send(S.SCI_SETEOLMODE, S.SC_EOL_LF)
        _ = send(S.SCI_SETMULTIPLESELECTION, 1)
        _ = send(S.SCI_SETADDITIONALSELECTIONTYPING, 1)
        _ = send(S.SCI_SETVIRTUALSPACEOPTIONS, 0)
        _ = send(S.SCI_SETWRAPMODE, S.SC_WRAP_WORD)
        _ = send(S.SCI_SETMARGINS, 0)
        _ = send(S.SCI_USEPOPUP, 0)
        _ = send(S.SCI_CLEARALLCMDKEYS)
        # A scratchpad has no undo history, including native undo storage.
        _ = send(S.SCI_SETUNDOCOLLECTION, 0)
        _ = send(S.SCI_EMPTYUNDOBUFFER)
        self.apply_palette()

    # Displayed style uses desktop foreground.
    @deal.ensure(inv.PALETTE[5],
                 message="displayed style uses desktop foreground")
    # Displayed style uses desktop background.
    @deal.ensure(inv.PALETTE[6],
                 message="displayed style uses desktop background")
    # Displayed style uses fixed font size.
    @deal.ensure(inv.PALETTE[7],
                 message="displayed style uses fixed font size")
    # Displayed style uses fixed font family.
    @deal.ensure(inv.PALETTE[8],
                 message="displayed style uses fixed font family")
    # Normal foreground matches desktop text color.
    @deal.ensure(inv.PALETTE[0],
                 message='normal foreground matches desktop text color')
    # Normal background matches desktop base color.
    @deal.ensure(inv.PALETTE[1],
                 message='normal background matches desktop base color')
    # Main caret uses desktop text color.
    @deal.ensure(inv.PALETTE[2], message='main caret uses desktop text color')
    # Additional caret uses desktop text color.
    @deal.ensure(inv.PALETTE[3],
                 message='additional caret uses desktop text color')
    # Style size uses desktop fixed font minimum.
    @deal.ensure(inv.PALETTE[4],
                 message='style size uses desktop fixed font minimum')
    # Default background uses a valid RGB COLORREF.
    @deal.ensure(native.EDITOR_PALETTE_PREDICATES['p_03'],
                 message='default background uses a valid RGB COLORREF')
    # Default foreground uses a valid RGB COLORREF.
    @deal.ensure(native.EDITOR_PALETTE_PREDICATES['p_02'],
                 message='default foreground uses a valid RGB COLORREF')
    # Default style has a usable positive font size.
    @deal.ensure(native.EDITOR_PALETTE_PREDICATES['p_01'],
                 message='default style has a usable positive font size')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Keep native editor colors and fixed-width font aligned with desktop
    # settings.
    def apply_palette(self) -> None:
        """Map desktop palette and fixed font to native Scintilla styles."""
        palette = self.palette()
        role = QtGui.QPalette.ColorRole
        font = QtGui.QFontDatabase.systemFont(
            QtGui.QFontDatabase.SystemFont.FixedFont
        )

        send = self.SendScintilla
        _ = send(
            S.SCI_STYLESETFONT, S.STYLE_DEFAULT, font.family().encode("utf-8")
        )
        _ = send(
            S.SCI_STYLESETSIZE, S.STYLE_DEFAULT, max(10, font.pointSize())
        )
        # QScintilla accepts QColor and converts it to native COLORREF.
        _ = send(
            S.SCI_STYLESETFORE,
            S.STYLE_DEFAULT,
            palette.color(role.Text),
        )
        _ = send(
            S.SCI_STYLESETBACK,
            S.STYLE_DEFAULT,
            palette.color(role.Base),
        )
        _ = send(S.SCI_STYLECLEARALL)
        _ = send(
            S.SCI_SETSELFORE, 1, palette.color(role.HighlightedText)
        )
        _ = send(S.SCI_SETSELBACK, 1, palette.color(role.Highlight))
        _ = send(
            S.SCI_SETADDITIONALSELFORE,
            palette.color(role.HighlightedText),
        )
        _ = send(
            S.SCI_SETADDITIONALSELBACK, palette.color(role.Highlight)
        )
        _ = send(S.SCI_SETCARETFORE, palette.color(role.Text))
        _ = send(
            S.SCI_SETADDITIONALCARETFORE, palette.color(role.Text)
        )

    # Byte EOF maps to the last native logical line.
    @deal.ensure(inv.LENGTH[7], message="EOF maps to the final logical line")
    # Native character navigation cannot move beyond returned length.
    @deal.ensure(inv.LENGTH[8],
                 message="native character navigation stops at EOF")
    # Last line start plus byte count determines EOF independently.
    @deal.ensure(inv.LENGTH[9], message="final line byte count determines EOF")
    # Byte length agrees with native text length.
    @deal.ensure(inv.LENGTH[0],
                 message='byte length agrees with native text length')
    # Length covers the current position.
    @deal.ensure(inv.LENGTH[1], message='length covers the current position')
    # Length covers the current anchor.
    @deal.ensure(inv.LENGTH[2], message='length covers the current anchor')
    # Length covers all selection starts.
    @deal.ensure(inv.LENGTH[3], message='length covers all selection starts')
    # Length covers all selection ends.
    @deal.ensure(inv.LENGTH[4], message='length covers all selection ends')
    # Length covers the final line start.
    @deal.ensure(inv.LENGTH[5], message='length covers the final line start')
    # Final native line ends exactly at EOF.
    @deal.ensure(inv.LENGTH[6], message='final native line ends at EOF')
    # Native document length is nonnegative.
    @deal.ensure(editor_contracts.EDITOR_LENGTH_PREDICATES['p_02'],
                 message='native document length is nonnegative')
    # Native byte length is an integer.
    @deal.ensure(editor_contracts.EDITOR_LENGTH_PREDICATES['p_01'],
                 message='native byte length is an integer')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Use the editor engine's byte count rather than a decoded character count.
    def length(self) -> int:
        """Return the native document byte length."""
        return self.SendScintilla(S.SCI_GETLENGTH)

    # First byte matches the native start of the requested extent.
    @deal.ensure(inv.BYTES[0],
                 message='first byte matches the native document')
    # Last byte matches the native end of the requested extent.
    @deal.ensure(inv.BYTES[1], message='last byte matches the native document')
    # Document snapshot includes each intersected native line ending.
    @deal.ensure(inv.BYTES[2],
                 message='document snapshot includes each native line ending')
    # Snapshot preserves the exact requested byte length.
    @deal.ensure(editor_contracts.EDITOR_CONTENTS_PREDICATES['p_02'],
                 message='snapshot preserves the complete native byte length')
    # Document snapshot is immutable bytes.
    @deal.ensure(editor_contracts.EDITOR_CONTENTS_PREDICATES['p_01'],
                 message='document snapshot is immutable bytes')
    # A forward or empty range is required for the native reader.
    @deal.pre(editor_contracts.CONTENTS_PRE[6],
              message='read range is forward or empty')
    # The upper bound does not exceed the native document.
    @deal.pre(editor_contracts.CONTENTS_PRE[5],
              message='read end is within native document')
    # The lower bound is nonnegative.
    @deal.pre(editor_contracts.CONTENTS_PRE[4],
              message='read start is nonnegative')
    # The end is an actual integer byte offset.
    @deal.pre(editor_contracts.CONTENTS_PRE[3],
              message='read end is an integer')
    # The start is an actual integer byte offset.
    @deal.pre(editor_contracts.CONTENTS_PRE[2],
              message='read start is an integer')
    # Explicit ranges contain exactly two endpoints.
    @deal.pre(editor_contracts.CONTENTS_PRE[1],
              message='read range has two endpoints')
    # None means the whole document; otherwise require a tuple.
    @deal.pre(editor_contracts.CONTENTS_PRE[0],
              message='read range is a tuple or None')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Ask Scintilla for exactly the requested bytes, including embedded NULs.
    def contents(self, span: Range | None = None) -> bytes:
        """Read a half-open native byte span or the whole document."""
        size = self.length()
        start, end = (0, size) if span is None else span
        # Guard buffer allocation even if Deal is disabled.
        if not 0 <= start <= end <= size:
            raise ValueError("Read range exceeds the document")
        if start == end:
            return b""
        # The native overload accepts a writable bytearray and appends one
        # terminator; the Qt5 stub lists only bytes for this argument.
        read = cast(
            Callable[[int, int, int, bytearray], int], self.SendScintilla
        )
        data = bytearray(end - start + 1)
        if read(S.SCI_GETTEXTRANGE, start, end, data) != end - start:
            raise RuntimeError("Incomplete native byte read")
        # Strip exactly the synthetic terminator, not genuine document NULs.
        return bytes(memoryview(data)[:-1])

    # Native range starts reflect anchor and caret.
    @deal.ensure(inv.RAW[0],
                 message='native range starts reflect anchor and caret')
    # Native range ends reflect anchor and caret.
    @deal.ensure(inv.RAW[1],
                 message='native range ends reflect anchor and caret')
    # Main range contains native current position.
    @deal.ensure(inv.RAW[2],
                 message='main range contains native current position')
    # Multiple native selections remain enabled.
    @deal.ensure(inv.STATE[2],
                 message='multiple native selections remain enabled')
    # Virtual space cannot create phantom offsets.
    @deal.ensure(inv.STATE[4],
                 message='virtual space cannot create phantom offsets')
    # Main selection index identifies a caret.
    @deal.ensure(inv.STATE[11],
                 message='main selection index identifies a caret')
    # Current position is inside byte document.
    @deal.ensure(inv.STATE[13],
                 message='current position is inside byte document')
    # Anchor is inside byte document.
    @deal.ensure(inv.STATE[14], message='anchor is inside byte document')
    # Document retains at least one logical line.
    @deal.ensure(inv.STATE[12],
                 message='document retains at least one logical line')
    # Native selection endpoints are ordered and inside the document.
    @deal.ensure(
        editor_contracts.EDITOR_RAW_RANGES_PREDICATES["p_03"],
        message=(
            "native selection endpoints are ordered and inside the document"
        ),
    )
    # Snapshot has one pair per native selection.
    @deal.ensure(editor_contracts.EDITOR_RAW_RANGES_PREDICATES['p_02'],
                 message='snapshot has one pair per native selection')
    # Native selection snapshot includes at least one caret.
    @deal.ensure(
        editor_contracts.EDITOR_RAW_RANGES_PREDICATES["p_01"],
        message="native selection snapshot includes at least one caret",
    )
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Read the engine's original selection direction and offsets before
    # canonicalizing.
    def raw_ranges(self) -> list[Range]:
        """Snapshot native selections and carets before merging."""
        send = self.SendScintilla
        return [
            (
                send(S.SCI_GETSELECTIONNSTART, i),
                send(S.SCI_GETSELECTIONNEND, i),
            )
            for i in range(send(S.SCI_GETSELECTIONS))
        ]

    # Every merged lower endpoint has a native source.
    @deal.ensure(inv.CANONICAL[6],
                 message="canonical starts have native evidence")
    # Every merged upper endpoint has a native source.
    @deal.ensure(inv.CANONICAL[7],
                 message="canonical ends have native evidence")
    # The union cannot increase the number of nonempty selections.
    @deal.ensure(inv.CANONICAL[8],
                 message="union cannot create extra components")
    # Canonical union covers every native selected interval.
    @deal.ensure(
        inv.CANONICAL[0],
        message="canonical union covers every native selected interval",
    )
    # Canonical union cannot fabricate selected bytes.
    @deal.ensure(inv.CANONICAL[1],
                 message='canonical union cannot fabricate selected bytes')
    # Canonical selection snapshot matches native empty flag.
    @deal.ensure(
        inv.CANONICAL[2],
        message="canonical selection snapshot matches native empty flag",
    )
    # Canonical ranges never overlap or touch.
    @deal.ensure(editor_contracts.EDITOR_RANGES_PREDICATES['p_03'],
                 message='canonical ranges never overlap or touch')
    # Canonical ranges omit empty carets.
    @deal.ensure(editor_contracts.EDITOR_RANGES_PREDICATES['p_02'],
                 message='canonical ranges omit empty carets')
    # Canonical selection endpoints are inside the document.
    @deal.ensure(
        editor_contracts.EDITOR_RANGES_PREDICATES["p_01"],
        message="canonical selection endpoints are inside the document",
    )
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Every output offset is an exact integer.
    @deal.ensure(inv.CANONICAL[5],
                 message="canonical offsets are exact integers")
    # The snapshot consists of native endpoint tuples.
    @deal.ensure(inv.CANONICAL[4], message="canonical components are pairs")
    # The public API returns a materialized mutable list.
    @deal.ensure(inv.CANONICAL[3], message="canonical result is a list")
    # Derive the canonical selected byte union for clipboard and range
    # operations.
    def ranges(self) -> list[Range]:
        """Return the canonical nonempty selection union."""
        return merge_ranges(self.raw_ranges())

    # UTF-8 byte coordinate mode.
    @deal.ensure(inv.STATE[0], message='UTF-8 byte coordinate mode')
    # Multiple native selections remain enabled.
    @deal.ensure(inv.STATE[2],
                 message='multiple native selections remain enabled')
    # Virtual space cannot create phantom offsets.
    @deal.ensure(inv.STATE[4],
                 message='virtual space cannot create phantom offsets')
    # Main selection index identifies a caret.
    @deal.ensure(inv.STATE[11],
                 message='main selection index identifies a caret')
    # Current position is inside byte document.
    @deal.ensure(inv.STATE[13],
                 message='current position is inside byte document')
    # Anchor is inside byte document.
    @deal.ensure(inv.STATE[14], message='anchor is inside byte document')
    # Selection anchors stay inside document.
    @deal.ensure(inv.STATE[20],
                 message='selection anchors stay inside document')
    # Selection carets stay inside document.
    @deal.ensure(inv.STATE[21],
                 message='selection carets stay inside document')
    # Selection reset disables movement extension.
    @deal.ensure(inv.STATE[24],
                 message='selection reset disables movement extension')
    # Native selection mode is stream.
    @deal.ensure(editor_contracts.EDITOR_SET_RANGES_PREDICATES['p_04'],
                 message='native selection mode is stream')
    # Native stream selection retains at least one caret.
    @deal.ensure(editor_contracts.EDITOR_SET_RANGES_PREDICATES['p_03'],
                 message='native stream selection retains at least one caret')
    # Selection endpoints are valid document byte positions.
    @deal.pre(editor_contracts.EDITOR_SET_RANGES_PREDICATES['p_02'],
              message='selection endpoints are valid document byte positions')
    # Native selection input is a reusable sequence.
    @deal.pre(editor_contracts.EDITOR_SET_RANGES_PREDICATES['p_01'],
              message='native selection input is a reusable sequence')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Translate application half-open range pairs back into native selections.
    def set_ranges(self, ranges: Sequence[Range]) -> None:
        """Replace the widget selection set with the supplied byte ranges."""
        send = self.SendScintilla
        # On Scintilla 5.x, SETSELECTIONMODE toggles move-extends even
        # when the existing mode is already stream. Turn that latch off.
        if send(S.SCI_GETSELECTIONMODE) != S.SC_SEL_STREAM:
            _ = send(S.SCI_SETSELECTIONMODE, S.SC_SEL_STREAM)
        if send(S.SCI_GETMOVEEXTENDSSELECTION):
            _ = send(S.SCI_SETSELECTIONMODE, S.SC_SEL_STREAM)
        if not ranges:
            _ = send(S.SCI_SETEMPTYSELECTION, 0)
            return
        start, end = ranges[0]
        _ = send(S.SCI_SETSELECTION, end, start)
        for start, end in ranges[1:]:
            _ = send(S.SCI_ADDSELECTION, end, start)

    # Replacement collapses the main selection.
    @deal.ensure(inv.REPLACE[0],
                 message='replacement collapses the main selection')
    # Replacement discards secondary selections.
    @deal.ensure(inv.REPLACE[1],
                 message='replacement discards secondary selections')
    # Replacement caret follows the inserted bytes.
    @deal.ensure(inv.REPLACE[2],
                 message='replacement caret follows the inserted bytes')
    # Inserted first byte matches replacement.
    @deal.ensure(inv.REPLACE[3],
                 message='inserted first byte matches replacement')
    # Inserted last byte matches replacement.
    @deal.ensure(inv.REPLACE[4],
                 message='inserted last byte matches replacement')
    # UTF-8 byte coordinate mode.
    @deal.ensure(inv.STATE[0], message='UTF-8 byte coordinate mode')
    # Undo collection remains disabled.
    @deal.ensure(inv.STATE[7], message='undo collection remains disabled')
    # Main selection index identifies a caret.
    @deal.ensure(inv.STATE[11],
                 message='main selection index identifies a caret')
    # Replacement leaves at least one native caret.
    @deal.ensure(editor_contracts.EDITOR_REPLACE_PREDICATES['p_05'],
                 message='replacement leaves at least one native caret')
    # Replacement data is explicit bytes.
    @deal.pre(editor_contracts.EDITOR_REPLACE_PREDICATES['p_04'],
              message='replacement data is explicit bytes')
    # Right-to-left edits require disjoint ascending ranges.
    @deal.pre(editor_contracts.EDITOR_REPLACE_PREDICATES['p_03'],
              message='right-to-left edits require disjoint ascending ranges')
    # Replacement ranges have ordered valid byte endpoints.
    @deal.pre(editor_contracts.EDITOR_REPLACE_PREDICATES['p_02'],
              message='replacement ranges have ordered valid byte endpoints')
    # Replacement input is a reusable sequence.
    @deal.pre(editor_contracts.EDITOR_REPLACE_PREDICATES['p_01'],
              message='replacement input is a reusable sequence')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Remove disjoint ranges from right to left and insert once at the earliest
    # range.
    def replace_ranges(self, ranges: Sequence[Range], data: bytes) -> None:
        """Remove the selected ranges and insert once at the first start."""
        send = self.SendScintilla
        pos = ranges[0][0] if ranges else send(S.SCI_GETCURRENTPOS)
        for start, end in reversed(ranges):
            _ = send(S.SCI_DELETERANGE, start, end - start)
        if data:
            # Explicit byte length also preserves embedded NUL characters.
            _ = send(S.SCI_SETTARGETRANGE, pos, pos)
            _ = send(S.SCI_REPLACETARGET, len(data), data)
        self.set_ranges([(pos + len(data), pos + len(data))])
        _ = send(S.SCI_CHOOSECARETX)
        _ = send(S.SCI_SCROLLCARET)

    # UTF-8 byte coordinate mode.
    @deal.ensure(inv.STATE[0], message='UTF-8 byte coordinate mode')
    # LF is the native insertion newline.
    @deal.ensure(inv.STATE[1], message='LF is the native insertion newline')
    # Multiple native selections remain enabled.
    @deal.ensure(inv.STATE[2],
                 message='multiple native selections remain enabled')
    # Virtual space cannot create phantom offsets.
    @deal.ensure(inv.STATE[4],
                 message='virtual space cannot create phantom offsets')
    # Undo collection remains disabled.
    @deal.ensure(inv.STATE[7], message='undo collection remains disabled')
    # No stored undo action is available.
    @deal.ensure(inv.STATE[8], message='no stored undo action is available')
    # No stored redo action is available.
    @deal.ensure(inv.STATE[9], message='no stored redo action is available')
    # Native selection set contains a caret.
    @deal.ensure(inv.STATE[10],
                 message='native selection set contains a caret')
    # Main selection index identifies a caret.
    @deal.ensure(inv.STATE[11],
                 message='main selection index identifies a caret')
    # Current position is inside byte document.
    @deal.ensure(inv.STATE[13],
                 message='current position is inside byte document')
    # Anchor is inside byte document.
    @deal.ensure(inv.STATE[14], message='anchor is inside byte document')
    # Selection anchors stay inside document.
    @deal.ensure(inv.STATE[20],
                 message='selection anchors stay inside document')
    # Selection carets stay inside document.
    @deal.ensure(inv.STATE[21],
                 message='selection carets stay inside document')
    # Explicit Boolean command outcome.
    @deal.ensure(native.OUTCOME_POST['p_01'],
                 message='explicit Boolean command outcome')
    # Deletion direction is a Boolean flag.
    @deal.pre(editor_contracts.EDITOR_DELETE_PREDICATES['p_01'],
              message='deletion direction is a Boolean flag')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Use native Unicode position movement without deleting unrelated
    # selections.
    def delete_character(self, backwards: bool) -> bool:
        """Delete one Unicode character next to the main caret, preserving
        selections.
        """
        send = self.SendScintilla
        pos = send(S.SCI_GETCURRENTPOS)
        length = self.length()
        if backwards:
            start, end = send(S.SCI_POSITIONBEFORE, pos), pos
        else:
            start, end = pos, send(S.SCI_POSITIONAFTER, pos)
        if 0 <= start < end <= length:
            # SCI_DELETERANGE removes only these bytes and lets Scintilla
            # adjust all existing selection anchors, carets and the main index.
            _ = send(S.SCI_DELETERANGE, start, end - start)
            _ = send(S.SCI_CHOOSECARETX)
            _ = send(S.SCI_SCROLLCARET)
            return True
        return False

    # UTF-8 byte coordinate mode.
    @deal.ensure(inv.STATE[0], message='UTF-8 byte coordinate mode')
    # LF is the native insertion newline.
    @deal.ensure(inv.STATE[1], message='LF is the native insertion newline')
    # Multiple native selections remain enabled.
    @deal.ensure(inv.STATE[2],
                 message='multiple native selections remain enabled')
    # Additional carets participate in typing.
    @deal.ensure(inv.STATE[3],
                 message='additional carets participate in typing')
    # Virtual space cannot create phantom offsets.
    @deal.ensure(inv.STATE[4],
                 message='virtual space cannot create phantom offsets')
    # Undo collection remains disabled.
    @deal.ensure(inv.STATE[7], message='undo collection remains disabled')
    # Native selection set contains a caret.
    @deal.ensure(inv.STATE[10],
                 message='native selection set contains a caret')
    # Main selection index identifies a caret.
    @deal.ensure(inv.STATE[11],
                 message='main selection index identifies a caret')
    # Document retains at least one logical line.
    @deal.ensure(inv.STATE[12],
                 message='document retains at least one logical line')
    # Current position is inside byte document.
    @deal.ensure(inv.STATE[13],
                 message='current position is inside byte document')
    # Anchor is inside byte document.
    @deal.ensure(inv.STATE[14], message='anchor is inside byte document')
    # Selection anchors stay inside document.
    @deal.ensure(inv.STATE[20],
                 message='selection anchors stay inside document')
    # Selection carets stay inside document.
    @deal.ensure(inv.STATE[21],
                 message='selection carets stay inside document')
    # Typing text contains no unpaired surrogate code point.
    @deal.pre(editor_contracts.EDITOR_TYPE_PREDICATES['p_02'],
              message='typing text contains no unpaired surrogate code point')
    # Typing receives Unicode text.
    @deal.pre(editor_contracts.EDITOR_TYPE_PREDICATES['p_01'],
              message='typing receives Unicode text')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Plan every resulting caret and verify native byte counts before restoring
    # them.
    def type_text(self, text: str) -> None:
        """Insert UTF-8 directly at each selection or caret, including non-BMP
        text.
        """
        data = text.encode("utf-8")
        send = self.SendScintilla
        # The shared union also keeps standalone carets for ordinary typing.
        # Plan the final positions before editing: right-to-left replacement
        # preserves the original byte coordinates until each edit is applied.
        ranges = union_ranges(self.raw_ranges(), True)
        plan = typing_carets(ranges, len(data), self.length())
        for start, end in reversed(ranges):
            _ = send(S.SCI_SETTARGETRANGE, start, end)
            inserted = send(S.SCI_REPLACETARGET, len(data), data)
            if inserted != len(data):
                # Do not continue a partially failed native edit or restore
                # carets based on a document that may not exist.
                logging.getLogger("scratchpad").warning(
                    "Scintilla inserted %s bytes; expected %s",
                    inserted,
                    len(data),
                )
                return
        actual_length = self.length()
        if actual_length != plan.final_length:
            # Native selections remain in place. Undo is intentionally off,
            # so this check cannot roll back a partially completed edit.
            logging.getLogger("scratchpad").warning(
                "Scratchpad typing length %s differs from planned %s",
                actual_length,
                plan.final_length,
            )
            return
        self.set_ranges(plan.carets)
        _ = send(S.SCI_CHOOSECARETX)
        _ = send(S.SCI_SCROLLCARET)

    # UTF-8 byte coordinate mode.
    @deal.ensure(inv.STATE[0], message='UTF-8 byte coordinate mode')
    # Multiple native selections remain enabled.
    @deal.ensure(inv.STATE[2],
                 message='multiple native selections remain enabled')
    # Virtual space cannot create phantom offsets.
    @deal.ensure(inv.STATE[4],
                 message='virtual space cannot create phantom offsets')
    # Undo collection remains disabled.
    @deal.ensure(inv.STATE[7], message='undo collection remains disabled')
    # No stored undo action is available.
    @deal.ensure(inv.STATE[8], message='no stored undo action is available')
    # No stored redo action is available.
    @deal.ensure(inv.STATE[9], message='no stored redo action is available')
    # Native selection set contains a caret.
    @deal.ensure(inv.STATE[10],
                 message='native selection set contains a caret')
    # Main selection index identifies a caret.
    @deal.ensure(inv.STATE[11],
                 message='main selection index identifies a caret')
    # Current position is inside byte document.
    @deal.ensure(inv.STATE[13],
                 message='current position is inside byte document')
    # Anchor is inside byte document.
    @deal.ensure(inv.STATE[14], message='anchor is inside byte document')
    # Selection anchors stay inside document.
    @deal.ensure(inv.STATE[20],
                 message='selection anchors stay inside document')
    # Selection carets stay inside document.
    @deal.ensure(inv.STATE[21],
                 message='selection carets stay inside document')
    # Selection extension is an explicit Boolean.
    @deal.pre(editor_contracts.EDITOR_MOVE_PREDICATES['p_02'],
              message='selection extension is an explicit Boolean')
    # Cursor command is a supported native navigation key.
    @deal.pre(editor_contracts.EDITOR_MOVE_PREDICATES['p_01'],
              message='cursor command is a supported native navigation key')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Map the requested arrow or navigation key to the existing native
    # operation.
    def move_cursor(self, key: int, extend: bool = False) -> None:
        """Delegate movement, wrapping and Unicode to Scintilla."""
        _ = self.SendScintilla(NAVIGATION[key][extend])

    @override
    # Shortcut override is consumed.
    @deal.ensure(inv.FILTER[0], message='shortcut override is consumed')
    # Shortcut override is accepted.
    @deal.ensure(inv.FILTER[1], message='shortcut override is accepted')
    # Context menu event is accepted.
    @deal.ensure(inv.FILTER[2], message='context menu event is accepted')
    # Routed key event is accepted.
    @deal.ensure(inv.FILTER[3], message='routed key event is accepted')
    # Middle button events cannot reach native paste.
    @deal.ensure(inv.FILTER[4],
                 message='middle button events cannot reach native paste')
    # Middle button events are accepted.
    @deal.ensure(inv.FILTER[5], message='middle button events are accepted')
    # Drag delivery is intercepted.
    @deal.ensure(inv.FILTER[6], message='drag delivery is intercepted')
    # Drag delivery is explicitly ignored.
    @deal.ensure(inv.FILTER[7], message='drag delivery is explicitly ignored')
    # Ordinary mouse movement is not swallowed.
    @deal.ensure(inv.FILTER[8],
                 message='ordinary mouse movement is not swallowed')
    # Key press callbacks cannot fall through to native binding.
    @deal.ensure(
        editor_contracts.EDITOR_FILTER_PREDICATES["p_06"],
        message="key press callbacks cannot fall through to native binding",
    )
    # Context menus cannot fall through to native editing.
    @deal.ensure(editor_contracts.EDITOR_FILTER_PREDICATES['p_05'],
                 message='context menus cannot fall through to native editing')
    # Absent events are not consumed.
    @deal.ensure(editor_contracts.EDITOR_FILTER_PREDICATES['p_04'],
                 message='absent events are not consumed')
    # Qt event filter returns a Boolean decision.
    @deal.ensure(editor_contracts.EDITOR_FILTER_PREDICATES['p_03'],
                 message='Qt event filter returns a Boolean decision')
    # Delivered event is a Qt event or absent.
    @deal.pre(editor_contracts.EDITOR_FILTER_PREDICATES['p_02'],
              message='delivered event is a Qt event or absent')
    # Watched object is a Qt object or absent.
    @deal.pre(editor_contracts.EDITOR_FILTER_PREDICATES['p_01'],
              message='watched object is a Qt object or absent')
    # Prevent restricted events from falling through to built-in Scintilla
    # behavior.
    def eventFilter(
        self, a0: QtCore.QObject | None, a1: QtCore.QEvent | None
    ) -> bool:
        """Intercept only restricted events before native widget processing."""
        if a1 is None:
            return False
        kind = a1.type()
        if kind == Event.ShortcutOverride:
            a1.accept()
        elif kind == Event.KeyPress and isinstance(a1, QtGui.QKeyEvent):
            # Intercept Tab before QWidget uses it for focus traversal.
            self._route_key_event(a1)
        elif kind == Event.ContextMenu or (
            kind
            in (
                Event.MouseButtonPress,
                Event.MouseButtonRelease,
                Event.MouseButtonDblClick,
            )
            and isinstance(a1, QtGui.QMouseEvent)
            and a1.button() == Qt.MouseButton.MiddleButton
        ):
            # Never expose hidden editing actions or X11 PRIMARY paste.
            a1.accept()
        elif kind in (Event.DragEnter, Event.DragMove, Event.Drop):
            a1.ignore()
        else:
            return super().eventFilter(a0, a1)
        return True

    # UTF-8 byte coordinate mode.
    @deal.ensure(inv.STATE[0], message='UTF-8 byte coordinate mode')
    # LF is the native insertion newline.
    @deal.ensure(inv.STATE[1], message='LF is the native insertion newline')
    # Multiple native selections remain enabled.
    @deal.ensure(inv.STATE[2],
                 message='multiple native selections remain enabled')
    # Additional carets participate in typing.
    @deal.ensure(inv.STATE[3],
                 message='additional carets participate in typing')
    # Virtual space cannot create phantom offsets.
    @deal.ensure(inv.STATE[4],
                 message='virtual space cannot create phantom offsets')
    # Undo collection remains disabled.
    @deal.ensure(inv.STATE[7], message='undo collection remains disabled')
    # Native selection set contains a caret.
    @deal.ensure(inv.STATE[10],
                 message='native selection set contains a caret')
    # Main selection index identifies a caret.
    @deal.ensure(inv.STATE[11],
                 message='main selection index identifies a caret')
    # Current position is inside byte document.
    @deal.ensure(inv.STATE[13],
                 message='current position is inside byte document')
    # Anchor is inside byte document.
    @deal.ensure(inv.STATE[14], message='anchor is inside byte document')
    # Selection anchors stay inside document.
    @deal.ensure(inv.STATE[20],
                 message='selection anchors stay inside document')
    # Selection carets stay inside document.
    @deal.ensure(inv.STATE[21],
                 message='selection carets stay inside document')
    # Routed key event is accepted even when ignored.
    @deal.ensure(editor_contracts.EDITOR_KEY_PREDICATES['p_02'],
                 message='routed key event is accepted even when ignored')
    # Keyboard routing receives a native key event.
    @deal.pre(editor_contracts.EDITOR_KEY_PREDICATES['p_01'],
              message='keyboard routing receives a native key event')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Classify physical and logical keys before the editor executes one allowed
    # route.
    def _route_key_event(self, event: QtGui.QKeyEvent) -> None:
        """Dispatch allowed input, including physical keypad identity."""
        # A queued key delivered to a previous tab must not type there
        # or invoke a shortcut on whichever tab is now current.
        if self._tab_container is not None and (
            sip.isdeleted(self._tab_container)
            or self._tab_container.currentWidget() is not self
        ):
            event.accept()
            return
        # Record physical keypad identity before normalizing modifier flags.
        # XKB native codes are meaningful only on Linux XCB/Wayland;
        # Windows exposes distinct virtual-key values for keypad digits.
        key, raw_mods = event.key(), event.modifiers()
        platform = QtGui.QGuiApplication.platformName().lower()
        xkb = platform == "xcb" or platform.startswith("wayland")
        keypad_navigation = is_keypad_navigation(
            key,
            raw_mods,
            event.nativeVirtualKey(),
            event.nativeScanCode(),
            xkb,
        ) or (
            platform == "windows"
            and event.nativeVirtualKey() in WINDOWS_KEYPAD_ARROW_VIRTUAL_KEYS
        )
        mods = cast(ModifierFlags, raw_mods & ~Mod.KeypadModifier)
        decision = route_key(
            KeyEvent(
                key=key,
                modifiers=mods,
                enabled=self.shortcuts_enabled,
                repeat=event.isAutoRepeat(),
                value=event.text(),
                keypad_navigation=keypad_navigation,
            )
        )
        if decision[0] == "action":
            _ = self.dispatch(decision[1])
        elif decision[0] == "native":
            _ = self.SendScintilla(decision[1])
        elif decision[0] == "text":
            # Older QScintilla may crash on a Qt key event containing a
            # surrogate pair. Use the native byte-oriented replacement API.
            self.type_text(decision[1])
        event.accept()
