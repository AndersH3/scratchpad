# Native memory-only Scintilla editor, clipboard and palette conversion.

"""Native Qt/Scintilla editing and clipboard boundaries."""

import logging
from collections.abc import Callable, Sequence
from typing import cast

import scratchpad_contracts as deal
import scratchpad_editor_contracts as editor_contracts
import scratchpad_editor_invariants as inv
import scratchpad_native_contracts as native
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

# Win32 VK_NUMPAD2/4/6/8 identify physical arrow-position digit keys
# even when the Windows Qt backend omits KeypadModifier.
WINDOWS_KEYPAD_ARROW_VIRTUAL_KEYS = frozenset((0x62, 0x64, 0x66, 0x68))


# High COLORREF byte is the blue channel.
@deal.ensure(native.PALETTE_COLOR_PREDICATES['p_06'],
             message='high COLORREF byte is the blue channel')
# Middle COLORREF byte is the green channel.
@deal.ensure(native.PALETTE_COLOR_PREDICATES['p_05'],
             message='middle COLORREF byte is the green channel')
# Low COLORREF byte is the red channel.
@deal.ensure(native.PALETTE_COLOR_PREDICATES['p_04'],
             message='low COLORREF byte is the red channel')
# COLORREF fits its unsigned 24-bit representation.
@deal.ensure(native.PALETTE_COLOR_PREDICATES['p_03'],
             message='COLORREF fits its unsigned 24-bit representation')
# Color lookup requires a Qt palette role.
@deal.pre(native.PALETTE_COLOR_PREDICATES['p_02'],
          message='color lookup requires a Qt palette role')
# Palette conversion requires a Qt palette.
@deal.pre(native.PALETTE_COLOR_PREDICATES['p_01'],
          message='palette conversion requires a Qt palette')
# Convert Qt RGB channels to the byte order used by Scintilla COLORREF.
def palette_color(
    palette: QtGui.QPalette, which: QtGui.QPalette.ColorRole
) -> int:
    """Encode a palette role with red in the low byte."""
    rgb = palette.color(which)
    return rgb.red() | rgb.green() << 8 | rgb.blue() << 16


class Clipboard:
    """Plain UTF-8 text; reads refuse a clipboard containing only non-text
    data.
    """

    # Constructed clipboard belongs to the Qt application thread.
    @deal.ensure(
        native.CLIPBOARD_INIT_PREDICATES["p_03"],
        message="constructed clipboard belongs to the Qt application thread",
    )
    # Constructed clipboard handle is live.
    @deal.ensure(native.CLIPBOARD_INIT_PREDICATES['p_02'],
                 message='constructed clipboard handle is live')
    # Constructor acquires a native QClipboard.
    @deal.ensure(native.CLIPBOARD_INIT_PREDICATES['p_01'],
                 message='constructor acquires a native QClipboard')
    # Construction must occur on the application's owning thread.
    @deal.pre(native.APP_PRE['p_02'],
              message='construction runs on the Qt application thread')
    # Require the QApplication before constructing native objects.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Acquire the application's existing clipboard after Qt initialization.
    def __init__(self) -> None:
        qt = QtWidgets.QApplication.clipboard()
        if qt is None:
            raise RuntimeError("Qt application clipboard is unavailable")
        self.qt: QtGui.QClipboard = qt

    # Textual clipboard data is valid UTF-8.
    @deal.ensure(native.CLIPBOARD_READ_PREDICATES['p_02'],
                 message='textual clipboard data is valid UTF-8')
    # Clipboard read returns bytes or the nontext sentinel.
    @deal.ensure(
        native.CLIPBOARD_READ_PREDICATES["p_01"],
        message="clipboard read returns bytes or the nontext sentinel",
    )
    # Access clipboard state only on its Qt owner thread.
    @deal.pre(native.CLIPBOARD_PRE['p_02'],
              message='clipboard access runs on its owner thread')
    # Reject a deleted clipboard handle before native methods.
    @deal.pre(native.CLIPBOARD_PRE['p_01'],
              message='clipboard handle is still alive')
    # The clipboard belongs to a live QApplication.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Inspect MIME formats before asking Qt to encode its current text.
    def read(self) -> bytes | None:
        """Read UTF-8 text or distinguish non-text clipboard data."""
        mime = self.qt.mimeData()
        if mime is None or not mime.formats():
            return b""  # an empty clipboard can participate in a swap
        if not mime.hasText():
            return None
        return mime.text().encode("utf-8")

    # Explicit Boolean command outcome.
    @deal.ensure(native.OUTCOME_POST['p_01'],
                 message='explicit Boolean command outcome')
    # Clipboard payload can be decoded without loss.
    @deal.pre(native.CLIPBOARD_WRITE_PREDICATES['p_02'],
              message='clipboard payload can be decoded without loss')
    # Clipboard write uses a byte payload.
    @deal.pre(native.CLIPBOARD_WRITE_PREDICATES['p_01'],
              message='clipboard write uses a byte payload')
    # Access clipboard state only on its Qt owner thread.
    @deal.pre(native.CLIPBOARD_PRE['p_02'],
              message='clipboard access runs on its owner thread')
    # Reject a deleted clipboard handle before native methods.
    @deal.pre(native.CLIPBOARD_PRE['p_01'],
              message='clipboard handle is still alive')
    # The clipboard belongs to a live QApplication.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Use a read-back check because Qt's setter has no success result.
    def write(self, data: bytes) -> bool:
        """Write plain text and verify the result before destructive edits."""
        self.qt.setText(data.decode("utf-8"))
        # QClipboard.setText has no success return. Read back before edits
        # that remove text. This is not a cross-process atomic transaction.
        received = self.read()
        if received == data:
            return True
        # Windows transports multiline text using CRLF. Accept only that
        # newline representation difference, never trimmed or missing text.
        return (
            QtGui.QGuiApplication.platformName().lower() == "windows"
            and received is not None
            and received.replace(b"\r\n", b"\n")
            == data.replace(b"\r\n", b"\n")
        )


class Editor(S):
    """A raw Scintilla widget; no high-level editor or file commands."""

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
    # Active-page predicate is callable or absent.
    @deal.pre(native.EDITOR_INIT_PREDICATES['p_02'],
              message='active-page predicate is callable or absent')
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
        is_active: Callable[[], bool] | None = None,
    ) -> None:
        super().__init__()
        self.dispatch: Callable[[str], bool] = dispatch
        # Standalone editors retain their original behavior. Tabbed editors
        # receive a predicate querying Qt's current page, not a second
        # independently maintained selection index.
        self._is_active: Callable[[], bool] | None = is_active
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
        _ = send(
            S.SCI_STYLESETFORE,
            S.STYLE_DEFAULT,
            palette_color(palette, role.Text),
        )
        _ = send(
            S.SCI_STYLESETBACK,
            S.STYLE_DEFAULT,
            palette_color(palette, role.Base),
        )
        _ = send(S.SCI_STYLECLEARALL)
        _ = send(
            S.SCI_SETSELFORE, 1, palette_color(palette, role.HighlightedText)
        )
        _ = send(S.SCI_SETSELBACK, 1, palette_color(palette, role.Highlight))
        _ = send(
            S.SCI_SETADDITIONALSELFORE,
            palette_color(palette, role.HighlightedText),
        )
        _ = send(
            S.SCI_SETADDITIONALSELBACK, palette_color(palette, role.Highlight)
        )
        _ = send(S.SCI_SETCARETFORE, palette_color(palette, role.Text))
        _ = send(
            S.SCI_SETADDITIONALCARETFORE, palette_color(palette, role.Text)
        )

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
    # Length covers the final line end.
    @deal.ensure(inv.LENGTH[6], message='length covers the final line end')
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

    # First byte matches the native document.
    @deal.ensure(inv.BYTES[0],
                 message='first byte matches the native document')
    # Last byte matches the native document.
    @deal.ensure(inv.BYTES[1], message='last byte matches the native document')
    # Document snapshot includes each native line ending.
    @deal.ensure(inv.BYTES[2],
                 message='document snapshot includes each native line ending')
    # Snapshot preserves the complete native byte length.
    @deal.ensure(editor_contracts.EDITOR_CONTENTS_PREDICATES['p_02'],
                 message='snapshot preserves the complete native byte length')
    # Document snapshot is immutable bytes.
    @deal.ensure(editor_contracts.EDITOR_CONTENTS_PREDICATES['p_01'],
                 message='document snapshot is immutable bytes')
    # Prevent accesses from the wrong Qt thread.
    @deal.pre(native.WIDGET_PRE['p_02'],
              message='native widget belongs to the calling Qt thread')
    # Reject a destroyed SIP wrapper before other native method calls.
    @deal.pre(native.WIDGET_PRE['p_01'],
              message='native widget is still alive')
    # Native widget calls require a GUI application.
    @deal.pre(native.APP_PRE['p_01'], message='Qt application exists')
    # Copy through a native buffer so embedded NULs are not treated as
    # terminators.
    def contents(self) -> bytes:
        """Read the complete native byte document, including embedded NULs."""
        # Use a writable buffer and byte lengths rather than QString indices.
        size = self.length()
        data = bytearray(size + 1)
        _ = self.SendScintilla(S.SCI_GETTEXT, size + 1, sip.voidptr(data))
        return bytes(data[:size])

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
        if self._is_active is not None and not self._is_active():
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
