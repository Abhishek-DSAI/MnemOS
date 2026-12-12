"""
Windows Global Hotkey Manager using native Win32 RegisterHotKey API.
Runs in a dedicated QThread so hotkeys work globally without stealing focus or lagging.
"""

import ctypes
from ctypes import wintypes
import logging
from PyQt6.QtCore import QThread, pyqtSignal

logger = logging.getLogger(__name__)

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# Modifiers
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

# Message types
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

# Hotkey IDs
HOTKEY_SCREENSHOT = 101           # Alt + Q (Snap screen & ask Gemini)
HOTKEY_VIEW_RESPONSE = 102        # Alt + W (Jump to dedicated Response Viewer)
HOTKEY_TOGGLE_CLICKTHROUGH = 103  # Alt + E (Toggle Click-Through Lock)
HOTKEY_TOGGLE_VISIBILITY = 104    # Alt + A (Toggle Show / Hide Overlay)
HOTKEY_TOGGLE_TIMER = 105         # Alt + T (Toggle Timer)
HOTKEY_TOGGLE_STEALTH = 106       # Alt + S (Stealth Status Check)
HOTKEY_SCROLL_UP = 107            # Alt + Up Arrow (Scroll Answer Up without focus)
HOTKEY_SCROLL_DOWN = 108          # Alt + Down Arrow (Scroll Answer Down without focus)


class GlobalHotkeyThread(QThread):
    """Background worker that listens for Win32 global hotkeys."""

    hotkey_triggered = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False
        self.thread_id = None
        self.registered_ids = []

    def run(self):
        self._running = True
        self.thread_id = kernel32.GetCurrentThreadId()

        VK_UP = 0x26
        VK_DOWN = 0x28

        # Register natural single-modifier hotkeys (Alt + Key)
        hotkeys_to_register = [
            (HOTKEY_SCREENSHOT, MOD_ALT | MOD_NOREPEAT, ord('Q')),          # Alt + Q
            (HOTKEY_VIEW_RESPONSE, MOD_ALT | MOD_NOREPEAT, ord('W')),       # Alt + W
            (HOTKEY_TOGGLE_CLICKTHROUGH, MOD_ALT | MOD_NOREPEAT, ord('E')), # Alt + E
            (HOTKEY_TOGGLE_VISIBILITY, MOD_ALT | MOD_NOREPEAT, ord('A')),   # Alt + A
            (HOTKEY_TOGGLE_TIMER, MOD_ALT | MOD_NOREPEAT, ord('T')),        # Alt + T
            (HOTKEY_TOGGLE_STEALTH, MOD_ALT | MOD_NOREPEAT, ord('S')),      # Alt + S
            (HOTKEY_SCROLL_UP, MOD_ALT, VK_UP),                             # Alt + Up Arrow
            (HOTKEY_SCROLL_DOWN, MOD_ALT, VK_DOWN),                         # Alt + Down Arrow
        ]

        for hk_id, mod, vk in hotkeys_to_register:
            success = user32.RegisterHotKey(None, hk_id, mod, vk)
            if success:
                self.registered_ids.append(hk_id)
            else:
                logger.warning(f"Failed to register global hotkey ID {hk_id} (VK: {vk})")

        msg = wintypes.MSG()
        while self._running:
            # Blocks waiting for a message for this thread
            res = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if res <= 0:  # WM_QUIT or error
                break

            if msg.message == WM_HOTKEY:
                hk_id = msg.wParam
                self.hotkey_triggered.emit(hk_id)

            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

        # Cleanup registrations
        for hk_id in self.registered_ids:
            user32.UnregisterHotKey(None, hk_id)
        self.registered_ids.clear()

    def stop(self):
        """Stops the message pump cleanly."""
        self._running = False
        if self.thread_id:
            user32.PostThreadMessageW(self.thread_id, WM_QUIT, 0, 0)
        self.wait(1500)
