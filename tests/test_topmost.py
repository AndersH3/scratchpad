# Native Qt stacking hint and checkable toolbar button regressions.
"""Exercise the window topmost control without relying on a compositor."""

import deal
from deal.introspection import Ensure

from scratchpad import Qt, S
from scratchpad_qt import NO_FOCUS, STAY_ON_TOP
from tests.test_contract_scope import runtime_callable
from tests.test_contracts import introspection_api, validate_result
from tests.widget_fixture import MOUSE_CLICK, WidgetTestCase


class TopmostTests(WidgetTestCase):
    """Verify window flags, visibility, focus, tabs and clipboard state."""

    # A fresh window is not pinned and has a mouse-only toggle.
    def test_topmost_initial_button_policy(self) -> None:
        """The flag and unchecked button agree before any interaction."""
        button = self.window.buttons["always_on_top"]
        self.assertFalse(bool(self.window.windowFlags() & STAY_ON_TOP))
        self.assertTrue(button.isCheckable())
        self.assertFalse(button.isChecked())
        self.assertEqual(button.text(), "Always on Top: Off")
        self.assertEqual(button.accessibleName(), "Toggle always on top")
        self.assertTrue(button.isEnabled())
        self.assertEqual(button.focusPolicy(), NO_FOCUS)
        self.assertTrue(button.shortcut().isEmpty())
        self.assertFalse(button.autoRepeat())

    # Mouse changes the existing window's native flag in both shortcut modes.
    def test_topmost_click_preserves_live_editors(self) -> None:
        """Both flag transitions retain the active page and native data."""
        self.document(b"first", [(1, 3)])
        first = self.editor
        self.assertTrue(self.action("zoom_in"))
        self.assertTrue(self.action("create_tab"))
        self.document(b"second", [(2, 4)])
        second = self.editor
        self.clipboard.data = b"untouched"
        flags = self.window.windowFlags()
        geometry = self.window.geometry()
        button = self.window.buttons["always_on_top"]
        for pinned in (True, False):
            with self.subTest(pinned=pinned):
                self.window.set_shortcuts_enabled(pinned)
                MOUSE_CLICK(button, Qt.MouseButton.LeftButton)
                self.app.processEvents()
                self.assertEqual(
                    bool(self.window.windowFlags() & STAY_ON_TOP), pinned
                )
                self.assertEqual(
                    self.window.windowFlags() & ~STAY_ON_TOP,
                    flags & ~STAY_ON_TOP,
                )
                handle = self.window.windowHandle()
                if handle is None:
                    self.fail("Expected an existing native window")
                self.assertEqual(bool(handle.flags() & STAY_ON_TOP), pinned)
                self.assertEqual(button.isChecked(), pinned)
                expected = "On" if pinned else "Off"
                self.assertEqual(button.text(), f"Always on Top: {expected}")
                self.assertTrue(self.window.isVisible())
                self.assertEqual(self.window.geometry(), geometry)
                self.assertIs(self.editor, second)
                self.assertIs(self.window.tabs.widget(0), first)
                self.assertEqual(first.contents(), b"first")
                self.assertEqual(first.raw_ranges(), [(1, 3)])
                self.assertEqual(first.SendScintilla(S.SCI_GETZOOM), 1)
                self.assertEqual(second.contents(), b"second")
                self.assertEqual(second.raw_ranges(), [(2, 4)])
                # Offscreen Qt cannot reactivate a recreated platform
                # window; verify its remembered editor focus in either case.
                self.assertIs(self.window.focusWidget(), second)
                if self.window.isActiveWindow():
                    self.assertTrue(second.hasFocus())
                self.assertEqual(self.clipboard.data, b"untouched")
                self.assertEqual(self.window.tabs.count(), 2)

    # Direct commands must not unexpectedly display a previously hidden window.
    def test_topmost_direct_toggle_preserves_hidden_window(self) -> None:
        """Programmatic toggles also synchronize the checkable button."""
        self.window.hide()
        for pinned in (True, False):
            self.assertTrue(self.action("always_on_top"))
            self.assertFalse(self.window.isVisible())
            self.assertEqual(
                bool(self.window.windowFlags() & STAY_ON_TOP), pinned
            )
            self.assertEqual(
                self.window.buttons["always_on_top"].isChecked(), pinned
            )

    # A flag change must not silently restore a maximized window.
    def test_topmost_preserves_maximized_state(self) -> None:
        """Retain the requested native maximized state on both transitions."""
        self.window.showMaximized()
        self.app.processEvents()
        self.assertTrue(self.window.isMaximized())
        for pinned in (True, False):
            self.assertTrue(self.action("always_on_top"))
            self.app.processEvents()
            self.assertTrue(self.window.isMaximized())
            self.assertEqual(
                bool(self.window.windowFlags() & STAY_ON_TOP), pinned
            )

    # Independently challenge the new flag, label and accessibility evidence.
    def test_topmost_contract_rejects_inconsistent_button(self) -> None:
        """False native control state must fail the corresponding predicate."""
        method = runtime_callable(
            "scratchpad_window.Scratchpad._toggle_always_on_top"
        )
        checks = {
            item.message: item
            for item in introspection_api.get_contracts(method)
            if isinstance(item, Ensure)
        }
        self.assertTrue(self.action("always_on_top"))
        button = self.window.buttons["always_on_top"]
        args = (self.window,)
        checked = checks["topmost check state matches native flag"]
        validate_result(checked, args, True)
        button.setChecked(False)
        with self.assertRaises(deal.PostContractError):
            validate_result(checked, args, True)
        button.setChecked(True)

        label = checks["topmost label matches native flag"]
        validate_result(label, args, True)
        button.setText("Always on Top: Off")
        with self.assertRaises(deal.PostContractError):
            validate_result(label, args, True)
        button.setText("Always on Top: On")

        name = checks["topmost accessibility name remains stable"]
        validate_result(name, args, True)
        button.setAccessibleName("Other")
        with self.assertRaises(deal.PostContractError):
            validate_result(name, args, True)
        button.setAccessibleName("Toggle always on top")
