"""
Presentation & Gaming Timer / Stopwatch HUD widget.
Ideal for tracking speech duration, presentation timing, or speedruns privately.
"""

from PyQt6.QtCore import QTimer, Qt, QTime
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QSpinBox,
)


class TimerHUDWidget(QWidget):
    """Floating HUD stopwatch and presentation timer."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_running = False
        self.elapsed_ms = 0
        self.mode = "stopwatch"  # "stopwatch" or "countdown"
        self.countdown_target_ms = 15 * 60 * 1000  # Default 15 mins

        self._init_ui()

        self.tick_timer = QTimer(self)
        self.tick_timer.setInterval(100)  # 100ms precision
        self.tick_timer.timeout.connect(self._on_tick)

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        card = QFrame()
        card.setObjectName("HUDCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(12, 12, 12, 12)
        card_layout.setSpacing(10)

        # Mode selection
        mode_layout = QHBoxLayout()
        self.btn_stopwatch = QPushButton("⏱️ STOPWATCH")
        self.btn_stopwatch.setProperty("class", "ActionBtn")
        self.btn_stopwatch.clicked.connect(lambda: self.set_mode("stopwatch"))

        self.btn_countdown = QPushButton("⏳ COUNTDOWN")
        self.btn_countdown.setProperty("class", "ActionBtn")
        self.btn_countdown.clicked.connect(lambda: self.set_mode("countdown"))

        mode_layout.addWidget(self.btn_stopwatch)
        mode_layout.addWidget(self.btn_countdown)
        card_layout.addLayout(mode_layout)

        # Large Digital Display
        self.display_label = QLabel("00:00:00.0")
        self.display_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.display_label.setStyleSheet(
            "font-family: 'Consolas', 'Courier New', monospace; "
            "font-size: 28px; font-weight: 800; letter-spacing: 2px;"
        )
        card_layout.addWidget(self.display_label)

        # Countdown configuration (hidden in stopwatch mode)
        self.countdown_setup = QHBoxLayout()
        self.countdown_setup.addWidget(QLabel("Mins:"))
        self.spin_minutes = QSpinBox()
        self.spin_minutes.setRange(1, 180)
        self.spin_minutes.setValue(15)
        self.spin_minutes.valueChanged.connect(self._on_target_changed)
        self.countdown_setup.addWidget(self.spin_minutes)
        self.countdown_setup.addStretch()
        card_layout.addLayout(self.countdown_setup)

        # Controls (Start / Pause, Reset)
        btn_layout = QHBoxLayout()
        self.btn_toggle = QPushButton("▶ START")
        self.btn_toggle.setProperty("class", "PrimaryActionBtn")
        self.btn_toggle.clicked.connect(self.toggle_timer)

        self.btn_reset = QPushButton("↺ RESET")
        self.btn_reset.setProperty("class", "ActionBtn")
        self.btn_reset.clicked.connect(self.reset_timer)

        btn_layout.addWidget(self.btn_toggle)
        btn_layout.addWidget(self.btn_reset)
        card_layout.addLayout(btn_layout)

        layout.addWidget(card)
        layout.addStretch()

        self.set_mode("stopwatch")

    def set_mode(self, mode: str):
        self.mode = mode
        if self.is_running:
            self.toggle_timer()

        is_cd = mode == "countdown"
        for i in range(self.countdown_setup.count()):
            w = self.countdown_setup.itemAt(i).widget()
            if w:
                w.setVisible(is_cd)

        self.reset_timer()

    def _on_target_changed(self, val: int):
        self.countdown_target_ms = val * 60 * 1000
        if not self.is_running and self.mode == "countdown":
            self.reset_timer()

    def toggle_timer(self):
        self.is_running = not self.is_running
        if self.is_running:
            self.tick_timer.start()
            self.btn_toggle.setText("⏸ PAUSE")
        else:
            self.tick_timer.stop()
            self.btn_toggle.setText("▶ RESUME")

    def reset_timer(self):
        if self.is_running:
            self.toggle_timer()
        self.elapsed_ms = 0
        self.btn_toggle.setText("▶ START")
        self._update_display()

    def _on_tick(self):
        self.elapsed_ms += 100
        self._update_display()

    def _update_display(self):
        if self.mode == "stopwatch":
            total_ms = self.elapsed_ms
        else:
            remaining_ms = max(0, self.countdown_target_ms - self.elapsed_ms)
            total_ms = remaining_ms
            if remaining_ms == 0 and self.is_running:
                self.toggle_timer()
                self.display_label.setStyleSheet("font-family: monospace; font-size: 28px; font-weight: 800; color: #ef4444;")

        total_secs = total_ms // 1000
        hours = total_secs // 3600
        mins = (total_secs % 3600) // 60
        secs = total_secs % 60
        tenths = (total_ms % 1000) // 100

        text = f"{hours:02d}:{mins:02d}:{secs:02d}.{tenths:01d}"
        self.display_label.setText(text)
