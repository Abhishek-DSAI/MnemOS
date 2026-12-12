"""
Gaming & Precision Reticle HUD widget.
Renders an on-screen crosshair or dot overlay.
"""

from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QPainter, QColor, QPen
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QComboBox,
    QSlider,
)


class ReticleCanvas(QWidget):
    """Draws the selected reticle centered in the widget."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.reticle_style = "cross"  # "dot", "cross", "circle"
        self.reticle_color = QColor(0, 240, 255)
        self.reticle_size = 20
        self.reticle_thickness = 2
        self.setMinimumHeight(120)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        center = self.rect().center()
        pen = QPen(self.reticle_color, self.reticle_thickness)
        painter.setPen(pen)

        r = self.reticle_size // 2

        if self.reticle_style == "dot":
            painter.setBrush(self.reticle_color)
            painter.drawEllipse(center, max(2, self.reticle_thickness * 2), max(2, self.reticle_thickness * 2))

        elif self.reticle_style == "cross":
            painter.drawLine(center.x() - r, center.y(), center.x() + r, center.y())
            painter.drawLine(center.x(), center.y() - r, center.x(), center.y() + r)

        elif self.reticle_style == "circle":
            painter.drawEllipse(center, r, r)
            painter.drawLine(center.x() - 4, center.y(), center.x() + 4, center.y())
            painter.drawLine(center.x(), center.y() - 4, center.x(), center.y() + 4)


class CrosshairHUDWidget(QWidget):
    """Configuration panel and canvas for the screen crosshair."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        card = QFrame()
        card.setObjectName("HUDCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(10, 10, 10, 10)
        card_layout.setSpacing(10)

        title = QLabel("🎯 SCREEN RETICLE / CROSSHAIR")
        title.setStyleSheet("font-weight: 700; font-size: 11px;")
        card_layout.addWidget(title)

        # Reticle preview canvas
        self.canvas = ReticleCanvas()
        card_layout.addWidget(self.canvas)

        # Style selector
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Type:"))
        self.combo_type = QComboBox()
        self.combo_type.addItems(["Cross", "Dot", "Circle + Cross"])
        self.combo_type.currentIndexChanged.connect(self._on_type_changed)
        row1.addWidget(self.combo_type)

        row1.addWidget(QLabel("Color:"))
        self.combo_color = QComboBox()
        self.combo_color.addItems(["Cyan", "Neon Green", "Red", "Yellow", "White"])
        self.combo_color.currentIndexChanged.connect(self._on_color_changed)
        row1.addWidget(self.combo_color)
        card_layout.addLayout(row1)

        # Size slider
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Size:"))
        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setRange(8, 50)
        self.size_slider.setValue(22)
        self.size_slider.valueChanged.connect(self._on_size_changed)
        row2.addWidget(self.size_slider)
        card_layout.addLayout(row2)

        layout.addWidget(card)
        layout.addStretch()

    def _on_type_changed(self, idx: int):
        styles = ["cross", "dot", "circle"]
        self.canvas.reticle_style = styles[idx]
        self.canvas.update()

    def _on_color_changed(self, idx: int):
        colors = [
            QColor(0, 240, 255),
            QColor(0, 255, 102),
            QColor(239, 68, 68),
            QColor(250, 204, 21),
            QColor(255, 255, 255),
        ]
        self.canvas.reticle_color = colors[idx]
        self.canvas.update()

    def _on_size_changed(self, val: int):
        self.canvas.reticle_size = val
        self.canvas.update()
