"""
System Tray Icon and context menu for Hovering HUD Overlay.
Provides quick controls when in click-through mode or when window is hidden.
"""

from PyQt6.QtCore import pyqtSignal, QObject
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu


def create_default_tray_pixmap(color_hex: str = "#00f0ff") -> QPixmap:
    """Generates a high-DPI cyberpunk icon for the system tray."""
    pm = QPixmap(32, 32)
    pm.fill(QColor(0, 0, 0, 0))  # Transparent background

    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Outer neon ring
    painter.setPen(QColor(color_hex))
    painter.setBrush(QColor(15, 23, 42, 220))
    painter.drawRoundedRect(2, 2, 28, 28, 6, 6)

    # Inner HUD dot / reticle
    painter.setBrush(QColor(color_hex))
    painter.drawEllipse(12, 12, 8, 8)
    painter.end()
    return pm


class HUDTrayIcon(QSystemTrayIcon):
    """System tray controller."""

    toggle_visibility_requested = pyqtSignal()
    typing_requested = pyqtSignal()
    toggle_clickthrough_requested = pyqtSignal()
    toggle_stealth_requested = pyqtSignal()
    reset_position_requested = pyqtSignal()
    exit_requested = pyqtSignal()
    theme_changed_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setIcon(QIcon(create_default_tray_pixmap()))
        self.setToolTip("Hovering HUD Overlay (Stealth Active)")
        self._init_menu()
        self.activated.connect(self._on_activated)

    def _init_menu(self):
        menu = QMenu()

        self.action_show = menu.addAction("👁️ Toggle Show / Hide (Ctrl+Alt+V)")
        self.action_show.triggered.connect(self.toggle_visibility_requested.emit)

        action_type = menu.addAction("Type in HUD")
        action_type.triggered.connect(self.typing_requested.emit)

        menu.addSeparator()

        self.action_lock = menu.addAction("🔒 Toggle Click-Through (Ctrl+Alt+H)")
        self.action_lock.triggered.connect(self.toggle_clickthrough_requested.emit)

        self.action_stealth = menu.addAction("🛡️ Stealth: Permanently Locked ON")
        self.action_stealth.setToolTip("Always invisible in screen share, OBS, and screenshots")
        self.action_stealth.triggered.connect(self.toggle_stealth_requested.emit)

        menu.addSeparator()

        # Themes Submenu
        theme_menu = menu.addMenu("🎨 Themes")
        themes = [
            ("Cyberpunk Cyan", "cyan"),
            ("Matrix Green", "matrix"),
            ("Synthwave Violet", "synthwave"),
            ("Minimal Dark Glass", "stealth_dark"),
        ]
        for name, key in themes:
            action = theme_menu.addAction(name)
            action.triggered.connect(lambda checked, k=key: self.theme_changed_requested.emit(k))

        menu.addSeparator()

        action_reset = menu.addAction("🔄 Reset Window Position")
        action_reset.triggered.connect(self.reset_position_requested.emit)

        menu.addSeparator()

        action_quit = menu.addAction("❌ Exit Application")
        action_quit.triggered.connect(self.exit_requested.emit)

        self.setContextMenu(menu)

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_visibility_requested.emit()

    def update_status(self, is_clickthrough: bool, is_stealth: bool):
        """Updates menu item labels and tooltips based on current state."""
        lock_text = "🔓 Unlock Window (Disable Click-Through)" if is_clickthrough else "🔒 Lock HUD (Enable Click-Through)"
        self.action_lock.setText(f"{lock_text} (Ctrl+Alt+H)")

        self.action_stealth.setText("🛡️ Stealth: Permanently Locked ON")
        tip = f"Hovering HUD | Click-Through: {'ON' if is_clickthrough else 'OFF'} | Stealth: ALWAYS ON"
        self.setToolTip(tip)
