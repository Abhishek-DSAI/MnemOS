"""
Win32 helper for Stealth Screen-Sharing Invisibility and Click-Through Overlay.

Provides:
- Invisibility in screen sharing/capture (Discord, Zoom, Teams, OBS, Snipping Tool)
  via SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE).
- Mouse click-through via SetWindowLongPtrW(hwnd, GWL_EXSTYLE, WS_EX_TRANSPARENT).
"""

import ctypes
from ctypes import wintypes
import logging

logger = logging.getLogger(__name__)

user32 = ctypes.windll.user32

# Win32 Constants
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_NOACTIVATE = 0x08000000  # Window never activates or steals focus on click

# Mouse activation constants
WM_MOUSEACTIVATE = 0x0021
MA_NOACTIVATE = 3

# Display Affinity constants for screen recording/sharing protection
WDA_NONE = 0x00000000
WDA_MONITOR = 0x00000001
WDA_EXCLUDEFROMCAPTURE = 0x00000011  # Windows 10 2004+ / Windows 11

# Configure 64-bit safe Win32 function signatures
if hasattr(user32, "SetWindowLongPtrW"):
    _SetWindowLongPtr = user32.SetWindowLongPtrW
    _SetWindowLongPtr.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    _SetWindowLongPtr.restype = ctypes.c_ssize_t
else:
    _SetWindowLongPtr = user32.SetWindowLongW
    _SetWindowLongPtr.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    _SetWindowLongPtr.restype = ctypes.c_long

if hasattr(user32, "GetWindowLongPtrW"):
    _GetWindowLongPtr = user32.GetWindowLongPtrW
    _GetWindowLongPtr.argtypes = [wintypes.HWND, ctypes.c_int]
    _GetWindowLongPtr.restype = ctypes.c_ssize_t
else:
    _GetWindowLongPtr = user32.GetWindowLongW
    _GetWindowLongPtr.argtypes = [wintypes.HWND, ctypes.c_int]
    _GetWindowLongPtr.restype = ctypes.c_long

if hasattr(user32, "SetWindowDisplayAffinity"):
    _SetWindowDisplayAffinity = user32.SetWindowDisplayAffinity
    _SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
    _SetWindowDisplayAffinity.restype = wintypes.BOOL
else:
    _SetWindowDisplayAffinity = None

if hasattr(user32, "GetWindowDisplayAffinity"):
    _GetWindowDisplayAffinity = user32.GetWindowDisplayAffinity
    _GetWindowDisplayAffinity.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _GetWindowDisplayAffinity.restype = wintypes.BOOL
else:
    _GetWindowDisplayAffinity = None


def set_stealth_mode(hwnd: int, enable: bool = True) -> bool:
    """
    Toggles invisibility in screen capture / screen sharing.
    When enabled, the window is visible ONLY to the local monitor.
    Screenshots, Discord screen share, OBS, Teams, Zoom will see completely through it.
    """
    if not _SetWindowDisplayAffinity:
        logger.warning("SetWindowDisplayAffinity not supported on this Windows version.")
        return False

    affinity = WDA_EXCLUDEFROMCAPTURE if enable else WDA_NONE
    result = _SetWindowDisplayAffinity(hwnd, affinity)
    if not result:
        err = ctypes.GetLastError()
        logger.error(f"Failed to set window display affinity (Error {err})")
        return False
    return True


def is_stealth_mode(hwnd: int) -> bool:
    """Checks whether the window currently has stealth affinity enabled."""
    if not _GetWindowDisplayAffinity:
        return False
    affinity = wintypes.DWORD(0)
    res = _GetWindowDisplayAffinity(hwnd, ctypes.byref(affinity))
    if not res:
        return False
    return affinity.value == WDA_EXCLUDEFROMCAPTURE


def set_click_through(hwnd: int, enable: bool = True) -> bool:
    """
    Toggles mouse click-through for the given window HWND.
    When enabled, all mouse clicks, scrolls, and cursor events pass straight through
    to whatever application/game is behind the window.
    """
    try:
        ex_style = _GetWindowLongPtr(hwnd, GWL_EXSTYLE)
        if enable:
            new_style = ex_style | WS_EX_TRANSPARENT | WS_EX_LAYERED
        else:
            new_style = (ex_style & ~WS_EX_TRANSPARENT) | WS_EX_LAYERED

        _SetWindowLongPtr(hwnd, GWL_EXSTYLE, new_style)
        return True
    except Exception as e:
        logger.error(f"Error toggling click-through: {e}")
        return False


def is_click_through(hwnd: int) -> bool:
    """Returns True if the window currently has WS_EX_TRANSPARENT set."""
    try:
        ex_style = _GetWindowLongPtr(hwnd, GWL_EXSTYLE)
        return bool(ex_style & WS_EX_TRANSPARENT)
    except Exception:
        return False


def focus_for_typing(hwnd: int):
    """Explicitly focus the HUD while retaining its non-activating mouse behavior."""
    handle = wintypes.HWND(hwnd)
    if user32.SetForegroundWindow(handle):
        user32.SetFocus(handle)

