# Native zoom evidence and view-only transaction contracts.
"""Specify native Scintilla zoom changes without copying document text."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import TypedDict, cast

import scratchpad_contracts as deal
import scratchpad_native_contracts as native
from scratchpad_qt import S

# Native SCI_ZOOMIN/SCI_ZOOMOUT stop at these Scintilla zoom offsets.
MIN_ZOOM = -10
MAX_ZOOM = 20


@dataclass(frozen=True)
class ZoomDocumentState:
    """Native document identity and editing policy before a zoom step."""

    pointer: int
    length: int
    modified: int
    code_page: int
    read_only: int
    undo_collection: int


@dataclass(frozen=True)
class ZoomViewState:
    """Native selection orientation and unzoomed font before a step."""

    selections: tuple[tuple[int, int], ...]
    main_selection: int
    selection_mode: int
    base_size: int


@dataclass(frozen=True)
class ZoomReceipt:
    """Transient native evidence for the before/after display offset."""

    before: int
    after: int
    document: ZoomDocumentState
    view: ZoomViewState


class _ZoomWidgetArgs(TypedDict):
    """Only the native widget is needed to verify its initial offset."""

    self: S


class _ZoomInput(TypedDict):
    """Short Deal argument namespace for zoom direction."""

    editor: S
    increase: bool
    reset: bool


class _ZoomArgs(_ZoomInput):
    """Before/after evidence for change_zoom."""

    result: ZoomReceipt


# A new widget starts at the system font's unzoomed point size.
default_zoom: Callable[[_ZoomWidgetArgs], bool] = (
    # Read native zoom, not the application's intended default.
    lambda _: _["self"].SendScintilla(S.SCI_GETZOOM) == 0
)

zoom_pre: Callable[[_ZoomInput], bool] = (
    # Do not treat arbitrary truthy values as an increase command.
    lambda _: isinstance(cast(object, _["increase"]), bool)
)

zoom_reset_pre: Callable[[_ZoomInput], bool] = (
    # Reset mode is an explicit Boolean, independent of direction.
    lambda _: isinstance(cast(object, _["reset"]), bool)
)

zoom_reset_post: Callable[[_ZoomArgs], bool] = (
    # A reset must return the actual default offset.
    lambda _: not _["reset"] or _["result"].after == 0
)

ZOOM_POST: tuple[Callable[[_ZoomArgs], bool], ...] = (
    # Read back the offset rather than reporting an intended size.
    lambda _: _["result"].after == _["editor"].SendScintilla(S.SCI_GETZOOM),
    # One native step in the requested direction; no step at its bound.
    lambda _: _["reset"] or _["result"].after == (
        _["result"].before
        + int(_["result"].before < MAX_ZOOM)
        if _["increase"] else _["result"].before
        - int(_["result"].before > MIN_ZOOM)
    ),
    # Zooming must not replace the native document.
    lambda _: (
        _["result"].document.pointer
        == _["editor"].SendScintilla(S.SCI_GETDOCPOINTER)
    ),
    # A viewport command cannot change the document's byte length.
    lambda _: (
        _["result"].document.length
        == _["editor"].SendScintilla(S.SCI_GETLENGTH)
    ),
    # Display changes neither make nor clear an unsaved modification.
    lambda _: (
        _["result"].document.modified
        == _["editor"].SendScintilla(S.SCI_GETMODIFY)
    ),
    # Zoom is independent of the byte encoding used to edit text.
    lambda _: (
        _["result"].document.code_page
        == _["editor"].SendScintilla(S.SCI_GETCODEPAGE)
    ),
    # Zoom does not affect whether the native document is editable.
    lambda _: (
        _["result"].document.read_only
        == _["editor"].SendScintilla(S.SCI_GETREADONLY)
    ),
    # Zoom does not start recording discarded text in undo history.
    lambda _: (
        _["result"].document.undo_collection
        == _["editor"].SendScintilla(S.SCI_GETUNDOCOLLECTION)
    ),
    # Preserve every oriented anchor/caret pair, including empty selections.
    lambda _: _["result"].view.selections == tuple(
        (
            _["editor"].SendScintilla(S.SCI_GETSELECTIONNANCHOR, index),
            _["editor"].SendScintilla(S.SCI_GETSELECTIONNCARET, index),
        )
        for index in range(_["editor"].SendScintilla(S.SCI_GETSELECTIONS))
    ),
    # Preserve which native selection is the main selection.
    lambda _: (
        _["result"].view.main_selection
        == _["editor"].SendScintilla(S.SCI_GETMAINSELECTION)
    ),
    # Do not convert stream or rectangular native selection modes.
    lambda _: (
        _["result"].view.selection_mode
        == _["editor"].SendScintilla(S.SCI_GETSELECTIONMODE)
    ),
    # A view offset must not rewrite the unzoomed system font style.
    lambda _: (
        _["result"].view.base_size
        == _["editor"].SendScintilla(S.SCI_STYLEGETSIZE, S.STYLE_DEFAULT)
    ),
)


# Observe the actual native zoom, not the requested value.
@deal.ensure(ZOOM_POST[0], message="zoom offset read back")
# Native limits and one-point direction govern the result.
@deal.ensure(ZOOM_POST[1], message="zoom moves one step or stops")
# The original document remains attached to the view.
@deal.ensure(ZOOM_POST[2], message="zoom retains document identity")
# Changing size does not change the count of text bytes.
@deal.ensure(ZOOM_POST[3], message="zoom preserves byte length")
# Keep native save-point state unchanged by visual operations.
@deal.ensure(ZOOM_POST[4], message="zoom preserves modified state")
# Do not change how the document interprets bytes.
@deal.ensure(ZOOM_POST[5], message="zoom preserves encoding")
# Zoom does not change native write permission.
@deal.ensure(ZOOM_POST[6], message="zoom preserves read-only state")
# No undo history starts or stops collecting.
@deal.ensure(ZOOM_POST[7], message="zoom preserves undo policy")
# Preserve even backward and disconnected selections.
@deal.ensure(ZOOM_POST[8], message="zoom preserves oriented ranges")
# Keep the user's main caret distinct from additional carets.
@deal.ensure(ZOOM_POST[9], message="zoom preserves main selection")
# Selection mode does not change due to text size.
@deal.ensure(ZOOM_POST[10], message="zoom preserves selection mode")
# Native zoom is relative to the unchanged base font.
@deal.ensure(ZOOM_POST[11], message="zoom preserves base font size")
# Reset must return the default native offset.
@deal.ensure(zoom_reset_post, message="zoom reset returns zero")
# Reset mode is explicitly Boolean.
@deal.pre(zoom_reset_pre, message="zoom reset mode is Boolean")
# A Boolean specifies the direction explicitly.
@deal.pre(zoom_pre, message="zoom direction is Boolean")
# Prevent accesses from the wrong Qt thread.
@deal.pre(native.ORIGIN_PRE[1],
          message='native widget belongs to the calling Qt thread')
# Reject a destroyed SIP wrapper before other native method calls.
@deal.pre(native.ORIGIN_PRE[0],
          message='native widget is still alive')
# Native widget calls require a GUI application.
@deal.pre(native.APP_PRE[0], message='Qt application exists')
# Delegate visual resizing entirely to Scintilla's view commands.
def change_zoom(
    editor: S, increase: bool, reset: bool = False,
) -> ZoomReceipt:
    """Move one native zoom step or reset; retain view-only evidence."""
    send = editor.SendScintilla
    previous = send(S.SCI_GETZOOM)
    document = ZoomDocumentState(
        send(S.SCI_GETDOCPOINTER),
        send(S.SCI_GETLENGTH),
        send(S.SCI_GETMODIFY),
        send(S.SCI_GETCODEPAGE),
        send(S.SCI_GETREADONLY),
        send(S.SCI_GETUNDOCOLLECTION),
    )
    view = ZoomViewState(
        tuple(
            (
                send(S.SCI_GETSELECTIONNANCHOR, index),
                send(S.SCI_GETSELECTIONNCARET, index),
            )
            for index in range(send(S.SCI_GETSELECTIONS))
        ),
        send(S.SCI_GETMAINSELECTION),
        send(S.SCI_GETSELECTIONMODE),
        send(S.SCI_STYLEGETSIZE, S.STYLE_DEFAULT),
    )
    if reset:
        _ = send(S.SCI_SETZOOM, 0)
    else:
        _ = send(S.SCI_ZOOMIN if increase else S.SCI_ZOOMOUT)
    return ZoomReceipt(previous, send(S.SCI_GETZOOM), document, view)
