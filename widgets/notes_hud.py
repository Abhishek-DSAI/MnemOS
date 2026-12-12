"""
Stealth Notes / Teleprompter HUD widget.
Enables private floating notes that are 100% invisible during screen shares.
"""

import os
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTextEdit,
    QPushButton,
    QLabel,
    QFrame,
)

CACHE_FILE = os.path.join(os.path.dirname(__file__), "notes_cache.txt")


class NotesHUDWidget(QWidget):
    """Floating teleprompter / cheat-sheet widget."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.font_size = 12
        self._init_ui()
        self._load_cached_notes()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        card = QFrame()
        card.setObjectName("HUDCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(8, 8, 8, 8)
        card_layout.setSpacing(6)

        # Toolbar
        bar = QHBoxLayout()
        title = QLabel("📝 PRIVATE NOTES")
        title.setStyleSheet("font-weight: 700; font-size: 11px;")
        bar.addWidget(title)
        bar.addStretch()

        self.btn_font_down = QPushButton("A-")
        self.btn_font_down.setProperty("class", "IconButton")
        self.btn_font_down.setFixedWidth(28)
        self.btn_font_down.clicked.connect(self._decrease_font)

        self.btn_font_up = QPushButton("A+")
        self.btn_font_up.setProperty("class", "IconButton")
        self.btn_font_up.setFixedWidth(28)
        self.btn_font_up.clicked.connect(self._increase_font)

        self.btn_clear = QPushButton("🗑️")
        self.btn_clear.setProperty("class", "IconButton")
        self.btn_clear.setFixedWidth(28)
        self.btn_clear.clicked.connect(self._clear_notes)

        bar.addWidget(self.btn_font_down)
        bar.addWidget(self.btn_font_up)
        bar.addWidget(self.btn_clear)
        card_layout.addLayout(bar)

        # Editor
        self.editor = QTextEdit()
        self.editor.setPlaceholderText("Type or paste private notes, presentation talking points, or cheat-sheet items here...\n\n(Only you see this; hidden from screen share!)")
        self.editor.textChanged.connect(self._auto_save)
        card_layout.addWidget(self.editor)

        layout.addWidget(card)

    def _increase_font(self):
        if self.font_size < 24:
            self.font_size += 2
            self._apply_font_size()

    def _decrease_font(self):
        if self.font_size > 8:
            self.font_size -= 2
            self._apply_font_size()

    def _apply_font_size(self):
        font = self.editor.font()
        font.setPointSize(self.font_size)
        self.editor.setFont(font)

    def _clear_notes(self):
        self.editor.clear()
        self._auto_save()

    def _auto_save(self):
        try:
            with open(CACHE_FILE, "w", encoding="utf-8") as f:
                f.write(self.editor.toPlainText())
        except Exception:
            pass

    def _load_cached_notes(self):
        if os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, "r", encoding="utf-8") as f:
                    content = f.read()
                    self.editor.setPlainText(content)
            except Exception:
                pass
