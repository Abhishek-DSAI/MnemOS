"""
Automated unit verification test for Hovering HUD Overlay.
"""

import sys
import os
import ctypes
from ctypes import wintypes
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QLineEdit

# Ensure current dir is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import win32_stealth
import styles
from widgets.system_hud import SystemHUDWidget
from widgets.timer_hud import TimerHUDWidget
from widgets.notes_hud import NotesHUDWidget
from widgets.crosshair_hud import CrosshairHUDWidget
from overlay_window import HUDOverlayWindow
from hotkey_manager import GlobalHotkeyThread


def verify_overlay_focus(app, overlay, background):
    user32 = ctypes.windll.user32
    background_focus = int(background.winId())
    user32.GetFocus.restype = wintypes.HWND
    assert user32.GetFocus() == background_focus

    def check_mouse_activation(widget):
        hwnd = int(widget.winId())
        style = user32.GetWindowLongW(wintypes.HWND(hwnd), win32_stealth.GWL_EXSTYLE)
        assert style & win32_stealth.WS_EX_NOACTIVATE
        # Ask Windows how a left click on the client area would be handled.
        result = user32.SendMessageW(
            wintypes.HWND(hwnd), win32_stealth.WM_MOUSEACTIVATE,
            wintypes.WPARAM(hwnd), wintypes.LPARAM((0x0201 << 16) | 1),
        )
        assert result == win32_stealth.MA_NOACTIVATE, widget.metaObject().className()

    check_mouse_activation(overlay)
    QTest.mouseClick(overlay.tabs[3], Qt.MouseButton.LeftButton)
    assert overlay.stack.currentWidget() is overlay.widget_timer
    QTest.mouseClick(overlay.widget_timer.btn_toggle, Qt.MouseButton.LeftButton)
    assert overlay.widget_timer.is_running
    assert user32.GetFocus() == background_focus
    QTest.keyClicks(app.focusWidget(), "still typing")
    assert background.text() == "still typing"
    overlay.widget_timer.reset_timer()

    for locked in (True, False):
        overlay.toggle_clickthrough()
        overlay.enforce_stealth()
        assert win32_stealth.is_click_through(int(overlay.winId())) == locked
        check_mouse_activation(overlay)

    overlay.toggle_visibility()
    assert not overlay.isVisible()
    overlay.jump_to_response_viewer()
    assert overlay.isVisible()
    check_mouse_activation(overlay)

    overlay.switch_tab(5)
    combo = overlay.widget_crosshair.combo_type
    combo.showPopup()
    popup = combo.view().window()
    assert QTest.qWaitForWindowExposed(popup)
    check_mouse_activation(popup)
    assert user32.GetFocus() == background_focus
    view = combo.view()
    item = combo.model().index(1, combo.modelColumn())
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=view.visualRect(item).center())
    assert combo.currentIndex() == 1
    assert user32.GetFocus() == background_focus

    overlay.switch_tab(0)
    prompt = overlay.widget_ai.input_prompt
    menu = prompt.createStandardContextMenu()
    menu.popup(prompt.mapToGlobal(prompt.rect().center()))
    assert QTest.qWaitForWindowExposed(menu)
    check_mouse_activation(menu)
    menu.close()
    QTest.mouseClick(prompt, Qt.MouseButton.LeftButton)
    assert user32.GetFocus() == background_focus

    overlay.focus_for_typing()
    app.processEvents()
    assert user32.GetFocus() == int(overlay.winId())
    QTest.mouseClick(prompt, Qt.MouseButton.LeftButton)
    assert app.focusWidget() is prompt
    QTest.keyClicks(app.focusWidget(), "test")
    assert prompt.text() == "test"
    background.activateWindow()
    app.processEvents()
    QTest.mouseClick(overlay.tabs[0], Qt.MouseButton.LeftButton)
    assert user32.GetFocus() == background_focus


def run_tests():
    print("=== STARTING HUD OVERLAY VERIFICATION ===")

    # 1. Give a separate window keyboard focus before showing the HUD.
    app = QApplication.instance() or QApplication(["test"])
    background = QLineEdit()
    background.show()
    background.activateWindow()
    app.processEvents()

    # 2. Test HUDOverlayWindow creation
    sys.stdout.reconfigure(encoding='utf-8')
    print("Testing HUDOverlayWindow initialization...")
    overlay = HUDOverlayWindow()
    overlay.show()
    app.processEvents()

    hwnd = int(overlay.winId())
    assert hwnd != 0, "Window HWND must not be 0!"
    print(f"[OK] Window initialized successfully with HWND: {hwnd}")

    # 3. Test Permanent Stealth Mode
    print("Testing Permanent Stealth Mode (SetWindowDisplayAffinity)...")
    overlay.enforce_stealth()
    is_stealth = win32_stealth.is_stealth_mode(hwnd)
    assert is_stealth, "Stealth mode must be permanently active!"
    assert overlay.is_stealth is True, "overlay.is_stealth must be True!"
    print(f"[OK] Stealth mode permanently locked: affinity confirmed True ({is_stealth})")

    # 4. Test Click-Through Toggle
    print("Testing Click-Through toggle (WS_EX_TRANSPARENT)...")
    res_ct_on = win32_stealth.set_click_through(hwnd, True)
    assert res_ct_on, "Enabling click-through must succeed!"
    assert win32_stealth.is_click_through(hwnd), "Click-through state must be True!"
    print("[OK] Click-through enabled successfully.")

    res_ct_off = win32_stealth.set_click_through(hwnd, False)
    assert res_ct_off, "Disabling click-through must succeed!"
    assert not win32_stealth.is_click_through(hwnd), "Click-through state must be False!"
    print("[OK] Click-through disabled successfully.")

    verify_overlay_focus(app, overlay, background)
    print("[OK] Overlay controls and visibility changes preserve keyboard focus.")

    # 5. Test Widgets
    print("Testing HUD Widgets...")
    assert overlay.widget_ai is not None, "widget_ai must be initialized!"
    assert overlay.widget_system is not None
    assert overlay.widget_timer is not None
    assert overlay.widget_notes is not None
    assert overlay.widget_crosshair is not None
    print("[OK] All 5 modular HUD widgets (including AI Assistant) initialized properly.")

    # Test AI Client Config
    from ai_client import load_ai_config, save_ai_config
    cfg = load_ai_config()
    assert "provider" in cfg and "model" in cfg
    print(f"[OK] AI configuration loaded cleanly: provider={cfg.get('provider')}, model={cfg.get('model')}")

    # 6. Test Theme application
    for theme_name in ["cyan", "matrix", "synthwave", "stealth_dark"]:
        overlay.apply_theme(theme_name)
    print("[OK] All 4 HUD themes applied cleanly without CSS errors.")

    # 7. Test Hotkey thread lifecycle
    print("Testing Global Hotkey Worker lifecycle...")
    hotkeys = GlobalHotkeyThread()
    hotkeys.start()
    app.processEvents()
    hotkeys.stop()
    print("[OK] Hotkey manager started and stopped cleanly.")

    overlay.close()
    background.close()
    print("=== ALL VERIFICATION TESTS PASSED SUCCESSFULLY! ===")


if __name__ == "__main__":
    run_tests()
