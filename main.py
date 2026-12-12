"""
Main entry point for Hovering HUD Overlay with Screen-Sharing Stealth Protection.
"""

import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

from overlay_window import HUDOverlayWindow
from tray_icon import HUDTrayIcon, create_default_tray_pixmap
from hotkey_manager import (
    GlobalHotkeyThread,
    HOTKEY_TOGGLE_CLICKTHROUGH,
    HOTKEY_TOGGLE_STEALTH,
    HOTKEY_TOGGLE_VISIBILITY,
    HOTKEY_TOGGLE_TIMER,
    HOTKEY_SCREENSHOT,
    HOTKEY_VIEW_RESPONSE,
    HOTKEY_SCROLL_UP,
    HOTKEY_SCROLL_DOWN,
)


def main():
    # Enable high-DPI awareness
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"

    app = QApplication(sys.argv)
    app.setApplicationName("Hovering HUD Overlay")
    app.setQuitOnLastWindowClosed(False)  # Allows minimizing to tray

    app_icon = QIcon(create_default_tray_pixmap())
    app.setWindowIcon(app_icon)

    # 1. Overlay Window
    overlay = HUDOverlayWindow()

    # Center window initially near top-right screen area
    screen = app.primaryScreen().geometry()
    target_x = screen.width() - overlay.width() - 40
    target_y = 60
    overlay.move(target_x, target_y)
    overlay.show()

    # 2. Tray Icon
    tray = HUDTrayIcon()
    tray.show()

    # Wire Overlay Status -> Tray
    def on_status_changed(is_clickthrough: bool, is_stealth: bool):
        tray.update_status(is_clickthrough, is_stealth)

    overlay.status_changed.connect(on_status_changed)
    tray.update_status(overlay.is_clickthrough, overlay.is_stealth)

    # Wire Tray Actions -> Overlay
    tray.toggle_visibility_requested.connect(overlay.toggle_visibility)
    tray.typing_requested.connect(overlay.focus_for_typing)
    tray.toggle_clickthrough_requested.connect(overlay.toggle_clickthrough)
    tray.toggle_stealth_requested.connect(overlay.toggle_stealth_mode)
    tray.theme_changed_requested.connect(overlay.apply_theme)

    def reset_position():
        scr = app.primaryScreen().geometry()
        overlay.move(scr.width() - overlay.width() - 40, 60)
        overlay.show_no_activate()

    tray.reset_position_requested.connect(reset_position)

    # 3. Global Hotkeys Thread
    hotkeys = GlobalHotkeyThread()

    def on_hotkey(hk_id: int):
        if hk_id == HOTKEY_TOGGLE_CLICKTHROUGH:
            overlay.toggle_clickthrough()
            state = "Locked (Clicks pass through)" if overlay.is_clickthrough else "Unlocked (Interactive)"
            tray.showMessage("HUD Click-Through", f"HUD is now {state}.", tray.icon(), 2000)

        elif hk_id == HOTKEY_TOGGLE_STEALTH:
            overlay.enforce_stealth()
            tray.showMessage("Screen-Share Stealth", "Stealth mode is PERMANENTLY LOCKED ON.\nYour friend and screen share cannot see this window.", tray.icon(), 2500)

        elif hk_id == HOTKEY_TOGGLE_VISIBILITY:
            overlay.toggle_visibility()

        elif hk_id == HOTKEY_TOGGLE_TIMER:
            overlay.widget_timer.toggle_timer()

        elif hk_id == HOTKEY_SCREENSHOT:
            overlay.show_no_activate()
            overlay.switch_tab(0)  # make AI tab active so response lands there
            overlay.capture_screen_and_ask()
            tray.showMessage(
                "📸 Screenshot Sent",
                "Gemini is analyzing your screen…",
                tray.icon(),
                2000,
            )

        elif hk_id == HOTKEY_VIEW_RESPONSE:
            overlay.jump_to_response_viewer()
            tray.showMessage(
                "📖 Response Viewer",
                "Switched to Answer tab.",
                tray.icon(),
                1500,
            )

        elif hk_id == HOTKEY_SCROLL_UP:
            overlay.widget_response.scroll_up(140)

        elif hk_id == HOTKEY_SCROLL_DOWN:
            overlay.widget_response.scroll_down(140)

    hotkeys.hotkey_triggered.connect(on_hotkey)
    hotkeys.start()

    # Clean Exit
    def exit_application():
        hotkeys.stop()
        tray.hide()
        app.quit()

    tray.exit_requested.connect(exit_application)
    app.aboutToQuit.connect(hotkeys.stop)

    # Show initial welcome balloon tip
    tray.showMessage(
        "Hovering HUD Ready (Stealth Locked ON)",
        "The overlay is active and 100% invisible to screen share!\n"
        "Alt+Q  — 📸 Snap screen & ask Gemini\n"
        "Alt+W  — 📖 Jump to Answer tab\n"
        "Alt+E  — 🔒 Toggle Click-Through Lock\n"
        "Alt+A  — 👁️ Toggle Show / Hide Overlay",
        tray.icon(),
        4000,
    )

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
