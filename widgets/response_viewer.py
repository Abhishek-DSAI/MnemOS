"""
Dedicated Response Viewer / Teleprompter HUD Widget.
Provides a second, distraction-free view for Gemini's answers with customizable typography.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTextEdit,
    QPushButton,
    QLabel,
    QFrame,
    QApplication,
)


class ResponseViewerWidget(QWidget):
    """Clean teleprompter view showing only Gemini's latest response."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.font_size = 14
        self.latest_raw_text = ""
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        card = QFrame()
        card.setObjectName("HUDCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(10, 8, 10, 8)
        card_layout.setSpacing(8)

        # Header toolbar
        header = QHBoxLayout()
        title = QLabel("📖 GEMINI RESPONSE VIEWER")
        title.setStyleSheet("font-weight: 700; font-size: 11px; letter-spacing: 0.5px; color: #38bdf8;")
        header.addWidget(title)

        header.addStretch()

        self.btn_font_down = QPushButton("A-")
        self.btn_font_down.setProperty("class", "IconButton")
        self.btn_font_down.setFixedWidth(28)
        self.btn_font_down.setToolTip("Decrease Font Size")
        self.btn_font_down.clicked.connect(self._decrease_font)

        self.btn_font_up = QPushButton("A+")
        self.btn_font_up.setProperty("class", "IconButton")
        self.btn_font_up.setFixedWidth(28)
        self.btn_font_up.setToolTip("Increase Font Size")
        self.btn_font_up.clicked.connect(self._increase_font)

        self.btn_copy = QPushButton("📋 Copy Response")
        self.btn_copy.setProperty("class", "ActionBtn")
        self.btn_copy.setToolTip("Copy full response to clipboard")
        self.btn_copy.clicked.connect(self._copy_response)

        header.addWidget(self.btn_font_down)
        header.addWidget(self.btn_font_up)
        header.addWidget(self.btn_copy)
        card_layout.addLayout(header)

        # Main response text area
        self.display = QTextEdit()
        self.display.setReadOnly(True)
        self.display.setStyleSheet(
            "background-color: rgba(0, 0, 0, 0.45); "
            "color: #f8fafc; line-height: 1.5; padding: 10px;"
        )
        self.display.setPlaceholderText(
            "Gemini's latest response will appear here in clean teleprompter mode.\n\n"
            "• Ask a question in 🤖 AI or press Ctrl+Alt+P to snap a screenshot.\n"
            "• Use A+ / A- to scale text size.\n"
            "• Completely private and invisible to screen sharing!"
        )
        self._apply_font_size()
        card_layout.addWidget(self.display, 1)

        # Footer meta info
        footer = QHBoxLayout()
        self.meta_label = QLabel("Waiting for queries... | Model: gemini-3.5-flash")
        self.meta_label.setStyleSheet("font-size: 10px; color: #94a3b8;")
        footer.addWidget(self.meta_label)
        footer.addStretch()

        self.lbl_shortcut = QLabel("Quick View: Ctrl+Alt+R")
        self.lbl_shortcut.setStyleSheet("font-size: 10px; color: #38bdf8; font-weight: 600;")
        footer.addWidget(self.lbl_shortcut)
        card_layout.addLayout(footer)

        layout.addWidget(card)

    def set_response(self, text: str, model_name: str = "gemini-3.5-flash"):
        """Updates the teleprompter with a new response."""
        self.latest_raw_text = text
        word_count = len(text.split())

        # Format code blocks and text cleanly
        escaped = (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br>")
        )
        html = (
            f"<div style='font-family: -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif;'>"
            f"{escaped}"
            f"</div>"
        )
        self.display.setHtml(html)

        self.meta_label.setText(f"Words: {word_count} | Characters: {len(text)} | Model: {model_name}")

    def _increase_font(self):
        if self.font_size < 28:
            self.font_size += 2
            self._apply_font_size()

    def _decrease_font(self):
        if self.font_size > 10:
            self.font_size -= 2
            self._apply_font_size()

    def _apply_font_size(self):
        font = self.display.font()
        font.setPointSize(self.font_size)
        self.display.setFont(font)

    def _copy_response(self):
        if self.latest_raw_text:
            QApplication.clipboard().setText(self.latest_raw_text)
            orig = self.btn_copy.text()
            self.btn_copy.setText("✓ Copied!")
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(1500, lambda: self.btn_copy.setText(orig))

    def scroll_up(self, steps: int = 120):
        """Scrolls the answer text up smoothly."""
        bar = self.display.verticalScrollBar()
        bar.setValue(bar.value() - steps)

    def scroll_down(self, steps: int = 120):
        """Scrolls the answer text down smoothly."""
        bar = self.display.verticalScrollBar()
        bar.setValue(bar.value() + steps)
