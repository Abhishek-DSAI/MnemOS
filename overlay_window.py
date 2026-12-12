"""
Main Frameless HUD Overlay Window.
Integrates stealth screen-share invisibility, click-through mode, and widget tabs.
"""

from PyQt6.QtCore import QEvent, Qt, QPoint, pyqtSignal, QSize
from PyQt6.QtGui import QMouseEvent, QCursor
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QSlider,
    QSizeGrip,
    QFrame,
    QApplication,
)

import os

import win32_stealth
import styles
from widgets.system_hud import SystemHUDWidget
from widgets.timer_hud import TimerHUDWidget
from widgets.notes_hud import NotesHUDWidget
from widgets.crosshair_hud import CrosshairHUDWidget
from widgets.ai_hud import AIHUDWidget
from widgets.response_viewer import ResponseViewerWidget


class HUDOverlayWindow(QMainWindow):
    """Always-on-top transparent hovering window."""

    status_changed = pyqtSignal(bool, bool)  # is_clickthrough, is_stealth

    def __init__(self):
        super().__init__()
        self.is_clickthrough = False
        self.is_stealth = True  # Permanently locked ON
        self.current_theme = "cyan"
        self._drag_pos = QPoint()
        self._is_dragging = False

        self._init_window_flags()
        QApplication.instance().installEventFilter(self)
        self._init_ui()
        self.apply_theme(self.current_theme)

        # Background watchdog timer to guarantee stealth affinity is never dropped
        from PyQt6.QtCore import QTimer
        self.stealth_guard_timer = QTimer(self)
        self.stealth_guard_timer.setInterval(3000)
        self.stealth_guard_timer.timeout.connect(self.enforce_stealth)
        self.stealth_guard_timer.start()

    def _init_window_flags(self):
        """Sets up frameless, transparent, focus-proof, always-on-top window behavior."""
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
            | Qt.WindowType.Tool  # Kept as Tool to avoid taskbar pollution
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(390, 520)
        self.setMinimumSize(280, 240)

    def eventFilter(self, watched, event):
        # Dropdowns and text context menus get their own native window.
        if (
            event.type() == QEvent.Type.Show
            and isinstance(watched, QWidget)
            and watched.windowType() == Qt.WindowType.Popup
        ):
            owner = watched.parentWidget()
            while owner is not None and owner is not self:
                owner = owner.parentWidget()
            if owner is self:
                handle = watched.windowHandle()
                if handle is not None:
                    handle.setFlag(Qt.WindowType.WindowDoesNotAcceptFocus)
        return super().eventFilter(watched, event)

    def enforce_stealth(self):
        """Re-applies Windows display affinity."""
        hwnd = int(self.winId())
        if hwnd:
            win32_stealth.set_stealth_mode(hwnd, True)

    def showEvent(self, event):
        """Apply display affinity once the window has an HWND."""
        super().showEvent(event)
        self.enforce_stealth()
        self.status_changed.emit(self.is_clickthrough, True)

    def changeEvent(self, event):
        """Reapply display affinity if the window state changes."""
        super().changeEvent(event)
        self.enforce_stealth()


    def _init_ui(self):
        # Central Container with rounded glass style
        self.container = QWidget()
        self.container.setObjectName("HUDContainer")
        self.setCentralWidget(self.container)

        self.root_layout = QVBoxLayout(self.container)
        self.root_layout.setContentsMargins(6, 6, 6, 6)
        self.root_layout.setSpacing(4)

        # 1. Header Bar
        self.header_bar = QWidget()
        self.header_bar.setObjectName("HeaderBar")
        header_layout = QHBoxLayout(self.header_bar)
        header_layout.setContentsMargins(4, 2, 4, 2)
        header_layout.setSpacing(6)

        self.title_label = QLabel("✨ HUD OVERLAY")
        self.title_label.setObjectName("TitleLabel")
        self.title_label.setToolTip("To type in the HUD, right-click its tray icon and choose Type in HUD.")
        header_layout.addWidget(self.title_label)

        # Stealth Mode Permanent Indicator Badge
        self.btn_stealth = QPushButton("🛡️ STEALTH LOCKED")
        self.btn_stealth.setObjectName("StealthBadgeActive")
        self.btn_stealth.setToolTip("Stealth Mode is PERMANENTLY ON: 100% invisible to screen sharing and capture")
        self.btn_stealth.clicked.connect(self.enforce_stealth)
        header_layout.addWidget(self.btn_stealth)

        header_layout.addStretch()

        # Click-Through Lock Button
        self.btn_lock = QPushButton("🔒 LOCK")
        self.btn_lock.setProperty("class", "ActionBtn")
        self.btn_lock.setToolTip("Enable Click-Through Mode (Alt+E)")
        self.btn_lock.clicked.connect(self.toggle_clickthrough)
        header_layout.addWidget(self.btn_lock)

        # Minimize to Tray Button
        self.btn_min = QPushButton("─")
        self.btn_min.setProperty("class", "IconButton")
        self.btn_min.setFixedSize(22, 22)
        self.btn_min.setToolTip("Minimize to System Tray (Alt+A)")
        self.btn_min.clicked.connect(self.hide)
        header_layout.addWidget(self.btn_min)

        # Close Button
        self.btn_close = QPushButton("✕")
        self.btn_close.setProperty("class", "IconButton")
        self.btn_close.setFixedSize(22, 22)
        self.btn_close.setToolTip("Exit Application")
        self.btn_close.clicked.connect(QApplication.instance().quit)
        header_layout.addWidget(self.btn_close)

        self.root_layout.addWidget(self.header_bar)

        # 2. Navigation Tabs
        self.nav_bar = QWidget()
        self.nav_bar.setObjectName("NavTabBar")
        nav_layout = QHBoxLayout(self.nav_bar)
        nav_layout.setContentsMargins(4, 0, 4, 0)
        nav_layout.setSpacing(2)

        self.tabs = []
        tab_defs = [
            ("🤖 AI", 0),
            ("📖 Answer", 1),
            ("⚡ Stats", 2),
            ("⏱️ Timer", 3),
            ("📝 Notes", 4),
            ("🎯 Reticle", 5),
            ("⚙️ Setup", 6),
        ]
        for label, idx in tab_defs:
            btn = QPushButton(label)
            btn.setProperty("class", "NavTab")
            btn.setProperty("active", "true" if idx == 0 else "false")
            btn.clicked.connect(lambda checked, i=idx: self.switch_tab(i))
            nav_layout.addWidget(btn)
            self.tabs.append(btn)

        self.root_layout.addWidget(self.nav_bar)

        # 3. Stacked Content Area
        self.stack = QStackedWidget()

        self.widget_ai = AIHUDWidget()
        self.widget_response = ResponseViewerWidget()
        self.widget_system = SystemHUDWidget()
        self.widget_timer = TimerHUDWidget()
        self.widget_notes = NotesHUDWidget()
        self.widget_crosshair = CrosshairHUDWidget()
        self.widget_settings = self._create_settings_widget()

        self.stack.addWidget(self.widget_ai)
        self.stack.addWidget(self.widget_response)
        self.stack.addWidget(self.widget_system)
        self.stack.addWidget(self.widget_timer)
        self.stack.addWidget(self.widget_notes)
        self.stack.addWidget(self.widget_crosshair)
        self.stack.addWidget(self.widget_settings)

        # Wire AI response to the second Response Viewer widget
        self.widget_ai.response_updated.connect(self.widget_response.set_response)
        self.widget_ai.request_screenshot.connect(self.capture_screen_and_ask)

        self.root_layout.addWidget(self.stack, 1)

        # 4. Bottom Footer (Opacity & Size Grip)
        self.footer_bar = QWidget()
        footer_layout = QHBoxLayout(self.footer_bar)
        footer_layout.setContentsMargins(6, 2, 2, 2)
        footer_layout.setSpacing(6)

        footer_layout.addWidget(QLabel("Opacity:"))
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(20, 100)
        self.opacity_slider.setValue(92)
        self.opacity_slider.setFixedWidth(100)
        self.opacity_slider.valueChanged.connect(self._on_opacity_changed)
        footer_layout.addWidget(self.opacity_slider)

        footer_layout.addStretch()

        # Resizing grip at bottom-right
        self.size_grip = QSizeGrip(self)
        self.size_grip.setFixedSize(16, 16)
        footer_layout.addWidget(self.size_grip)

        self.root_layout.addWidget(self.footer_bar)

        self.setWindowOpacity(0.92)

    def _create_settings_widget(self) -> QWidget:
        """Settings tab for theme selection and hotkey guide."""
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        card = QFrame()
        card.setObjectName("HUDCard")
        c_layout = QVBoxLayout(card)
        c_layout.setSpacing(8)

        lbl_theme = QLabel("🎨 HUD THEME")
        lbl_theme.setStyleSheet("font-weight: 700; font-size: 11px;")
        c_layout.addWidget(lbl_theme)

        btn_row = QHBoxLayout()
        for name, key in [
            ("Cyan", "cyan"),
            ("Green", "matrix"),
            ("Violet", "synthwave"),
            ("Dark", "stealth_dark"),
        ]:
            b = QPushButton(name)
            b.setProperty("class", "ActionBtn")
            b.clicked.connect(lambda checked, k=key: self.apply_theme(k))
            btn_row.addWidget(b)
        c_layout.addLayout(btn_row)

        c_layout.addSpacing(6)

        lbl_hk = QLabel("⌨️ GLOBAL SHORTCUTS")
        lbl_hk.setStyleSheet("font-weight: 700; font-size: 11px;")
        c_layout.addWidget(lbl_hk)

        hk_info = (
            "<b>Alt + Q</b> : 📸 Snap Screen &amp; Ask Gemini<br>"
            "<b>Alt + W</b> : 📖 Jump to Answer Viewer<br>"
            "<b>Alt + ↑ / ↓</b> : 📜 Scroll Answer Up / Down<br>"
            "<b>Alt + E</b> : 🔒 Toggle Click-Through Lock<br>"
            "<b>Alt + A</b> : 👁️ Toggle Show / Hide Overlay<br>"
            "<b>Alt + T</b> : ⏱️ Start / Pause Timer<br>"
            "<b>Alt + S</b> : 🛡️ Re-enforce Stealth Mode"
        )
        hk_lbl = QLabel(hk_info)
        hk_lbl.setStyleSheet("font-size: 11px; line-height: 1.4; color: #cbd5e1;")
        c_layout.addWidget(hk_lbl)

        layout.addWidget(card)
        layout.addStretch()
        return w

    def switch_tab(self, index: int):
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.tabs):
            btn.setProperty("active", "true" if i == index else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _on_opacity_changed(self, value: int):
        self.setWindowOpacity(value / 100.0)

    def apply_theme(self, theme_key: str):
        self.current_theme = theme_key
        self.setStyleSheet(styles.get_stylesheet(theme_key))

    # --- Stealth & Click-Through Logic ---

    def toggle_stealth_mode(self):
        """Stealth mode is permanently enabled to ensure invisibility in screen sharing."""
        self.is_stealth = True
        self.enforce_stealth()
        self.btn_stealth.setText("🛡️ STEALTH LOCKED")
        self.btn_stealth.setObjectName("StealthBadgeActive")
        self.status_changed.emit(self.is_clickthrough, True)

    def toggle_clickthrough(self):
        """Toggles between Interactive edit mode and Click-Through HUD mode."""
        self.is_clickthrough = not self.is_clickthrough
        hwnd = int(self.winId())
        win32_stealth.set_click_through(hwnd, self.is_clickthrough)

        if self.is_clickthrough:
            # HUD is now locked. Hide control buttons to maintain clean HUD view
            self.container.setObjectName("HUDContainerLocked")
            self.nav_bar.setVisible(False)
            self.footer_bar.setVisible(False)
            self.btn_lock.setVisible(False)
            self.btn_min.setVisible(False)
            self.btn_close.setVisible(False)
            self.title_label.setText("🔒 HUD LOCKED (Ctrl+Alt+H to unlock)")
        else:
            # HUD unlocked. Restore full interactivity
            self.container.setObjectName("HUDContainer")
            self.nav_bar.setVisible(True)
            self.footer_bar.setVisible(True)
            self.btn_lock.setVisible(True)
            self.btn_min.setVisible(True)
            self.btn_close.setVisible(True)
            self.title_label.setText("✨ HUD OVERLAY")

        self.container.style().unpolish(self.container)
        self.container.style().polish(self.container)
        self.status_changed.emit(self.is_clickthrough, self.is_stealth)

    def toggle_visibility(self):
        """Shows or hides the overlay window without stealing focus."""
        if self.isVisible():
            self.hide()
        else:
            self.show_no_activate()

    # --- Mouse Drag Support for Frameless Window ---

    def mousePressEvent(self, event: QMouseEvent):
        if self.is_clickthrough:
            return
        if event.button() == Qt.MouseButton.LeftButton:
            # Allow drag from header bar or outer edges
            self._is_dragging = True
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.is_clickthrough:
            return
        if self._is_dragging and event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self._is_dragging = False

    def show_no_activate(self):
        """Use Qt's non-activating show path so visibility and hotkeys stay in sync."""
        self.show()

    def focus_for_typing(self):
        """Give the HUD keyboard input only when requested from the tray."""
        if self.is_clickthrough:
            self.toggle_clickthrough()
        self.show()
        win32_stealth.focus_for_typing(int(self.winId()))

    def jump_to_response_viewer(self):
        """Switches immediately to the dedicated Answer Viewer tab without taking focus."""
        self.switch_tab(1)
        self.show_no_activate()

    def capture_screen_and_ask(self, custom_prompt: str = None):
        """
        Captures the primary monitor cleanly (without the overlay due to WDA_EXCLUDEFROMCAPTURE)
        and sends the screenshot to Gemini for multimodal vision solving.
        """
        try:
            screen = QApplication.primaryScreen()
            if not screen:
                return

            pixmap = screen.grabWindow(0)

            # Save screenshot locally
            snap_dir = os.path.join(os.path.dirname(__file__), "screenshots")
            os.makedirs(snap_dir, exist_ok=True)
            snap_path = os.path.join(snap_dir, "latest_snap.jpg")
            pixmap.save(snap_path, "JPG", quality=85)

            # Convert to base64 buffer
            from PyQt6.QtCore import QByteArray, QBuffer, QIODevice
            byte_array = QByteArray()
            buffer = QBuffer(byte_array)
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            pixmap.save(buffer, "JPG", quality=80)
            buffer.close()
            image_b64 = byte_array.toBase64().data().decode("utf-8")

            # Send to AI widget
            self.widget_ai.prompt_with_screenshot(image_b64, custom_prompt)

        except Exception as e:
            print(f"Error capturing screen: {e}")

