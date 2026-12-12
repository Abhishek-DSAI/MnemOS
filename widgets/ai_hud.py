"""
Stealth AI Assistant (ChatGPT) HUD Widget.
Provides real-time AI assistance, code solving, and clipboard context invisibly.
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTextEdit,
    QLineEdit,
    QPushButton,
    QLabel,
    QFrame,
    QComboBox,
    QScrollArea,
    QApplication,
)

from ai_client import (
    AIWorkerThread,
    load_ai_config,
    save_ai_config,
    DEFAULT_PROVIDERS,
)


class AIHUDWidget(QWidget):
    """Interactive stealth AI assistant panel."""

    response_updated = pyqtSignal(str)
    request_screenshot = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.history = []
        self.last_ai_answer = ""
        self.worker = None

        self._init_ui()
        self._load_settings()

    def _init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(6, 6, 6, 6)
        self.main_layout.setSpacing(6)

        # 1. Top Quick Action Bar
        top_bar = QHBoxLayout()
        title = QLabel("🤖 STEALTH AI ASSISTANT")
        title.setStyleSheet("font-weight: 700; font-size: 11px; letter-spacing: 0.5px;")
        top_bar.addWidget(title)

        # Key Pool Status Badge
        self.badge_keys = QLabel("🔑 Key 1/2")
        self.badge_keys.setStyleSheet(
            "background-color: rgba(14, 165, 233, 0.18); color: #38bdf8; "
            "border: 1px solid rgba(56, 189, 248, 0.4); border-radius: 8px; "
            "font-size: 10px; font-weight: 600; padding: 1px 6px;"
        )
        self.badge_keys.setToolTip("Auto-Switching Key Pool: Switches automatically on rate limit/quota")
        top_bar.addWidget(self.badge_keys)

        top_bar.addStretch()

        self.btn_copy = QPushButton("📋 Copy Ans")
        self.btn_copy.setProperty("class", "IconButton")
        self.btn_copy.setToolTip("Copy last AI answer to clipboard")
        self.btn_copy.clicked.connect(self._copy_last_answer)

        self.btn_clear = QPushButton("🗑️ Clear")
        self.btn_clear.setProperty("class", "IconButton")
        self.btn_clear.setToolTip("Clear conversation history")
        self.btn_clear.clicked.connect(self._clear_chat)

        self.btn_settings_toggle = QPushButton("⚙️ Setup")
        self.btn_settings_toggle.setProperty("class", "IconButton")
        self.btn_settings_toggle.setToolTip("Configure API Keys & Auto-Switch Pool")
        self.btn_settings_toggle.clicked.connect(self._toggle_settings)

        top_bar.addWidget(self.btn_copy)
        top_bar.addWidget(self.btn_clear)
        top_bar.addWidget(self.btn_settings_toggle)
        self.main_layout.addLayout(top_bar)

        # 2. Settings Drawer (Collapsible)
        self.settings_card = QFrame()
        self.settings_card.setObjectName("HUDCard")
        self.settings_card.setVisible(False)
        set_layout = QVBoxLayout(self.settings_card)
        set_layout.setContentsMargins(8, 8, 8, 8)
        set_layout.setSpacing(6)

        # Provider Selector
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Provider:"))
        self.combo_provider = QComboBox()
        self.combo_provider.addItems(list(DEFAULT_PROVIDERS.keys()))
        self.combo_provider.currentTextChanged.connect(self._on_provider_changed)
        row1.addWidget(self.combo_provider)
        set_layout.addLayout(row1)

        # Model Selector
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Model:"))
        self.combo_model = QComboBox()
        self.combo_model.setEditable(True)
        row2.addWidget(self.combo_model)
        set_layout.addLayout(row2)

        # API Keys Pool (Multi-key support)
        set_layout.addWidget(QLabel("API Keys Pool (Separate multiple keys with commas):"))
        self.input_keys = QTextEdit()
        self.input_keys.setMaximumHeight(55)
        self.input_keys.setPlaceholderText("Paste 1 or more keys separated by commas for automatic failover...")
        set_layout.addWidget(self.input_keys)

        # Base URL
        row4 = QHBoxLayout()
        row4.addWidget(QLabel("Base URL:"))
        self.input_base_url = QLineEdit()
        row4.addWidget(self.input_base_url)
        set_layout.addLayout(row4)

        # Save Button
        btn_save = QPushButton("💾 Save AI Settings")
        btn_save.setProperty("class", "ActionBtn")
        btn_save.clicked.connect(self._save_settings)
        set_layout.addWidget(btn_save)

        self.main_layout.addWidget(self.settings_card)

        # 3. Chat Display Area
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setStyleSheet(
            "font-size: 12px; line-height: 1.4; background-color: rgba(0, 0, 0, 0.4);"
        )
        self.chat_display.setPlaceholderText(
            "Welcome to Stealth AI Assistant!\n\n"
            "• Ask anything or click '📋 From Clipboard' to solve copied code/text.\n"
            "• Click '⚙️ Setup' above to enter your OpenAI or Groq API key.\n"
            "• Invisible to friends and screen share!"
        )
        self.main_layout.addWidget(self.chat_display, 1)

        # 4. Quick Presets Toolbar
        quick_layout = QHBoxLayout()
        quick_layout.setSpacing(4)

        self.btn_snap = QPushButton("📸 Snap Screen")
        self.btn_snap.setProperty("class", "ActionBtn")
        self.btn_snap.setToolTip("Capture screen and ask Gemini to solve what is shown (Alt+Q)")
        self.btn_snap.clicked.connect(lambda: self.request_screenshot.emit(""))

        self.btn_clipboard = QPushButton("📋 Clipboard")
        self.btn_clipboard.setProperty("class", "ActionBtn")
        self.btn_clipboard.setToolTip("Ask AI to solve or explain text/code in clipboard")
        self.btn_clipboard.clicked.connect(self._prompt_from_clipboard)

        self.btn_solve = QPushButton("⚡ Solve")
        self.btn_solve.setProperty("class", "ActionBtn")
        self.btn_solve.clicked.connect(lambda: self._quick_prompt("Directly solve this concisely:\n"))

        self.btn_explain = QPushButton("💡 Explain")
        self.btn_explain.setProperty("class", "ActionBtn")
        self.btn_explain.clicked.connect(lambda: self._quick_prompt("Explain how this works clearly:\n"))

        quick_layout.addWidget(self.btn_snap)
        quick_layout.addWidget(self.btn_clipboard)
        quick_layout.addWidget(self.btn_solve)
        quick_layout.addWidget(self.btn_explain)
        self.main_layout.addLayout(quick_layout)

        # 5. Input Bar
        input_layout = QHBoxLayout()
        self.input_prompt = QLineEdit()
        self.input_prompt.setPlaceholderText("Ask Gemini or type /snap to solve screen... (Press Enter)")
        self.input_prompt.returnPressed.connect(self.send_prompt)
        input_layout.addWidget(self.input_prompt, 1)

        self.btn_send = QPushButton("▶ SEND")
        self.btn_send.setProperty("class", "PrimaryActionBtn")
        self.btn_send.clicked.connect(self.send_prompt)
        input_layout.addWidget(self.btn_send)

        self.main_layout.addLayout(input_layout)

    def _toggle_settings(self):
        self.settings_card.setVisible(not self.settings_card.isVisible())

    def _on_provider_changed(self, provider: str):
        meta = DEFAULT_PROVIDERS.get(provider, {})
        self.input_base_url.setText(meta.get("base_url", ""))
        self.combo_model.clear()
        self.combo_model.addItems(meta.get("models", []))
        self.combo_model.setEditText(meta.get("default_model", ""))
        hint = meta.get("key_hint", "Enter API Keys (comma-separated)")
        self.input_keys.setPlaceholderText(hint)

    def _load_settings(self):
        cfg = load_ai_config()
        prov = cfg.get("provider", "Google Gemini (Auto-Failover)")
        self.combo_provider.setCurrentText(prov)
        self._on_provider_changed(self.combo_provider.currentText())
        self.combo_model.setEditText(cfg.get("model", "gemini-3.8-flash"))

        keys = cfg.get("api_keys", [])
        if not keys and cfg.get("api_key"):
            keys = [cfg["api_key"]]
        self.input_keys.setPlainText(",\n".join(keys))
        self.input_base_url.setText(cfg.get("base_url", "https://generativelanguage.googleapis.com/v1beta"))

        total_keys = len(keys)
        active_idx = cfg.get("active_key_index", 0)
        self._update_badge_keys(active_idx + 1 if total_keys else 0, total_keys)

    def _update_badge_keys(self, active_num: int, total_keys: int):
        if total_keys > 1:
            self.badge_keys.setText(f"🔑 Key {active_num}/{total_keys} (Auto-Switch)")
            self.badge_keys.setVisible(True)
        elif total_keys == 1:
            self.badge_keys.setText("🔑 Key 1/1")
            self.badge_keys.setVisible(True)
        else:
            self.badge_keys.setVisible(False)

    def _save_settings(self):
        # Parse multiple keys separated by commas, newlines, or whitespace
        raw_keys = self.input_keys.toPlainText().replace("\n", ",").split(",")
        clean_keys = [k.strip() for k in raw_keys if k.strip()]

        cfg = {
            "provider": self.combo_provider.currentText(),
            "model": self.combo_model.currentText(),
            "api_keys": clean_keys,
            "active_key_index": 0,
            "auto_switch": True,
            "base_url": self.input_base_url.text().strip(),
        }
        save_ai_config(cfg)
        self.settings_card.setVisible(False)
        self._update_badge_keys(1 if clean_keys else 0, len(clean_keys))
        self._append_system_msg(
            f"✅ Settings saved! {len(clean_keys)} API keys configured in pool with Auto-Switching."
        )

    def _prompt_from_clipboard(self):
        """Pulls current clipboard text and prompts AI."""
        cb_text = QApplication.clipboard().text().strip()
        if not cb_text:
            self._append_system_msg("⚠️ Clipboard is empty! Copy some text or code first.")
            return

        prompt = f"Analyze and solve or explain the following:\n\n{cb_text}"
        self._send_query(prompt)

    def _quick_prompt(self, prefix: str):
        curr = self.input_prompt.text().strip()
        if curr:
            self.input_prompt.setText(f"{prefix}{curr}")
        else:
            self.input_prompt.setText(prefix)
        self.input_prompt.setFocus()

    def send_prompt(self):
        text = self.input_prompt.text().strip()
        if not text:
            return
        self.input_prompt.clear()

        # Handle slash commands for screenshot
        if text.lower() in ["/snap", "/screenshot"]:
            self.request_screenshot.emit("")
            return
        elif text.lower().startswith("/snap ") or text.lower().startswith("/screenshot "):
            parts = text.split(" ", 1)
            custom_q = parts[1] if len(parts) > 1 else ""
            self.request_screenshot.emit(custom_q)
            return

        self._send_query(text)

    def prompt_with_screenshot(self, image_b64: str, custom_prompt: str = None):
        """Sends a multimodal vision query to Gemini analyzing the screen capture."""
        prompt = custom_prompt or (
            "Analyze this screen capture carefully. Solve the problem or question shown on screen concisely, "
            "and provide the direct answer, necessary code, or explanation."
        )
        self._append_user_msg(f"📸 [Screen Capture Sent] {prompt}")

        # Set UI loading state
        self.btn_send.setEnabled(False)
        self.btn_send.setText("🤖 Analyzing Screen...")
        self.input_prompt.setEnabled(False)

        # Launch background worker thread with image
        self.worker = AIWorkerThread(prompt=prompt, history=self.history, image_base64=image_b64)
        self.worker.response_received.connect(self._on_ai_response)
        self.worker.error_occurred.connect(self._on_ai_error)
        self.worker.key_switched.connect(self._on_key_switched)
        self.worker.start()

    def _send_query(self, prompt: str):
        self._append_user_msg(prompt)

        # Set UI loading state
        self.btn_send.setEnabled(False)
        self.btn_send.setText("🤖 Thinking...")
        self.input_prompt.setEnabled(False)

        # Launch background worker thread
        self.worker = AIWorkerThread(prompt=prompt, history=self.history)
        self.worker.response_received.connect(self._on_ai_response)
        self.worker.error_occurred.connect(self._on_ai_error)
        self.worker.key_switched.connect(self._on_key_switched)
        self.worker.start()

    def _on_key_switched(self, new_key_num: int, total_keys: int, reason: str):
        self._update_badge_keys(new_key_num, total_keys)
        self._append_system_msg(
            f"⚡ {reason}. Automatically switched to Backup Key #{new_key_num} of {total_keys}!"
        )

    def _on_ai_response(self, answer: str):
        self.last_ai_answer = answer
        self.history.append({"role": "assistant", "content": answer})
        self._append_ai_msg(answer)
        self.response_updated.emit(answer)
        self._restore_ui_state()

    def _on_ai_error(self, err: str):
        self._append_system_msg(f"❌ {err}")
        self._restore_ui_state()

    def _restore_ui_state(self):
        self.btn_send.setEnabled(True)
        self.btn_send.setText("▶ SEND")
        self.input_prompt.setEnabled(True)
        self.input_prompt.setFocus()

    def _append_user_msg(self, msg: str):
        self.history.append({"role": "user", "content": msg})
        html = (
            f"<div style='margin-bottom: 8px;'>"
            f"<span style='color: #00f0ff; font-weight: bold;'>You:</span> "
            f"<span style='color: #f8fafc;'>{self._escape_html(msg)}</span>"
            f"</div>"
        )
        self.chat_display.append(html)
        self._scroll_bottom()

    def _append_ai_msg(self, msg: str):
        # Format code blocks or clean formatting
        import html
        escaped = html.escape(msg).replace("\n", "<br>")
        provider_name = self.combo_provider.currentText()
        label = "Gemini" if "Gemini" in provider_name else "AI"
        card_html = (
            f"<div style='margin-bottom: 12px; padding: 6px; background-color: rgba(255,255,255,0.06); border-radius: 6px;'>"
            f"<span style='color: #10b981; font-weight: bold;'>🤖 {label}:</span><br>"
            f"<span style='color: #f1f5f9; font-size: 12px;'>{escaped}</span>"
            f"</div>"
        )
        self.chat_display.append(card_html)
        self._scroll_bottom()

    def _append_system_msg(self, msg: str):
        escaped = self._escape_html(msg).replace("\n", "<br>")
        html = f"<div style='color: #fbbf24; font-size: 11px; margin-bottom: 8px;'>{escaped}</div>"
        self.chat_display.append(html)
        self._scroll_bottom()

    def _copy_last_answer(self):
        if self.last_ai_answer:
            QApplication.clipboard().setText(self.last_ai_answer)
            self._append_system_msg("📋 Last answer copied to clipboard!")
        else:
            self._append_system_msg("No answer to copy yet.")

    def _clear_chat(self):
        self.history.clear()
        self.last_ai_answer = ""
        self.chat_display.clear()

    def _scroll_bottom(self):
        sb = self.chat_display.verticalScrollBar()
        sb.setValue(sb.maximum())

    @staticmethod
    def _escape_html(text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )
