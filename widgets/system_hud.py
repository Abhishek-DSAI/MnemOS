"""
System Monitoring HUD widget (CPU, RAM, Uptime).
Powered by psutil with sleek real-time meters.
"""

import time
import psutil
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QFrame,
    QGridLayout,
)


class SystemHUDWidget(QWidget):
    """Real-time system telemetry widget."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.boot_time = psutil.boot_time()
        self._init_ui()

        # Update timer (1-second tick)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start(1000)
        self.update_stats()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        # CPU Card
        self.cpu_card = QFrame()
        self.cpu_card.setObjectName("HUDCard")
        cpu_layout = QVBoxLayout(self.cpu_card)
        cpu_layout.setContentsMargins(10, 8, 10, 8)
        cpu_layout.setSpacing(6)

        cpu_header = QHBoxLayout()
        self.cpu_title = QLabel("⚡ CPU USAGE")
        self.cpu_title.setStyleSheet("font-weight: 700; font-size: 11px; letter-spacing: 0.5px;")
        self.cpu_value = QLabel("0%")
        self.cpu_value.setStyleSheet("font-weight: 700; font-size: 13px;")
        cpu_header.addWidget(self.cpu_title)
        cpu_header.addStretch()
        cpu_header.addWidget(self.cpu_value)
        cpu_layout.addLayout(cpu_header)

        self.cpu_bar = QProgressBar()
        self.cpu_bar.setRange(0, 100)
        self.cpu_bar.setValue(0)
        self.cpu_bar.setTextVisible(False)
        cpu_layout.addWidget(self.cpu_bar)

        self.cpu_detail = QLabel("Cores: - | Clock: - GHz")
        self.cpu_detail.setStyleSheet("font-size: 10px; color: #94a3b8;")
        cpu_layout.addWidget(self.cpu_detail)

        layout.addWidget(self.cpu_card)

        # RAM Card
        self.ram_card = QFrame()
        self.ram_card.setObjectName("HUDCard")
        ram_layout = QVBoxLayout(self.ram_card)
        ram_layout.setContentsMargins(10, 8, 10, 8)
        ram_layout.setSpacing(6)

        ram_header = QHBoxLayout()
        self.ram_title = QLabel("💾 MEMORY (RAM)")
        self.ram_title.setStyleSheet("font-weight: 700; font-size: 11px; letter-spacing: 0.5px;")
        self.ram_value = QLabel("0%")
        self.ram_value.setStyleSheet("font-weight: 700; font-size: 13px;")
        ram_header.addWidget(self.ram_title)
        ram_header.addStretch()
        ram_header.addWidget(self.ram_value)
        ram_layout.addLayout(ram_header)

        self.ram_bar = QProgressBar()
        self.ram_bar.setRange(0, 100)
        self.ram_bar.setValue(0)
        self.ram_bar.setTextVisible(False)
        ram_layout.addWidget(self.ram_bar)

        self.ram_detail = QLabel("Used: 0.0 GB / 0.0 GB")
        self.ram_detail.setStyleSheet("font-size: 10px; color: #94a3b8;")
        ram_layout.addWidget(self.ram_detail)

        layout.addWidget(self.ram_card)

        # System Meta Card (Uptime & Cores)
        self.meta_card = QFrame()
        self.meta_card.setObjectName("HUDCard")
        meta_grid = QGridLayout(self.meta_card)
        meta_grid.setContentsMargins(10, 6, 10, 6)
        meta_grid.setSpacing(6)

        meta_grid.addWidget(QLabel("UPTIME:"), 0, 0)
        self.uptime_label = QLabel("0h 0m")
        self.uptime_label.setStyleSheet("font-weight: 600; font-size: 11px;")
        meta_grid.addWidget(self.uptime_label, 0, 1)

        meta_grid.addWidget(QLabel("PROCESSES:"), 1, 0)
        self.proc_count = QLabel("0")
        self.proc_count.setStyleSheet("font-weight: 600; font-size: 11px;")
        meta_grid.addWidget(self.proc_count, 1, 1)

        layout.addWidget(self.meta_card)
        layout.addStretch()

    def update_stats(self):
        """Fetches latest system statistics smoothly."""
        try:
            # CPU
            cpu_pct = psutil.cpu_percent(interval=None)
            self.cpu_value.setText(f"{cpu_pct:.1f}%")
            self.cpu_bar.setValue(int(cpu_pct))

            freq = psutil.cpu_freq()
            freq_str = f"{freq.current / 1000:.2f} GHz" if freq else "N/A"
            core_count = psutil.cpu_count(logical=True)
            self.cpu_detail.setText(f"Threads: {core_count} | Clock: {freq_str}")

            # Dynamic bar coloring based on load
            self._apply_bar_color(self.cpu_bar, cpu_pct)

            # RAM
            mem = psutil.virtual_memory()
            ram_pct = mem.percent
            self.ram_value.setText(f"{ram_pct:.1f}%")
            self.ram_bar.setValue(int(ram_pct))
            used_gb = mem.used / (1024**3)
            total_gb = mem.total / (1024**3)
            self.ram_detail.setText(f"Used: {used_gb:.1f} GB / {total_gb:.1f} GB")
            self._apply_bar_color(self.ram_bar, ram_pct)

            # Uptime
            uptime_secs = int(time.time() - self.boot_time)
            hours, remainder = divmod(uptime_secs, 3600)
            minutes, _ = divmod(remainder, 60)
            self.uptime_label.setText(f"{hours}h {minutes}m")

            # Process count
            self.proc_count.setText(str(len(psutil.pids())))

        except Exception:
            pass

    def _apply_bar_color(self, bar: QProgressBar, pct: float):
        """Color changes dynamically if resource usage is very high."""
        if pct >= 85:
            color = "#ef4444"  # Red
        elif pct >= 70:
            color = "#f59e0b"  # Amber
        else:
            color = ""  # Default theme color

        if color:
            bar.setStyleSheet(f"QProgressBar::chunk {{ background-color: {color}; border-radius: 4px; }}")
        else:
            bar.setStyleSheet("")
