"""
Sleek glassmorphism and cyberpunk styling themes for the Hovering HUD Overlay.
"""

THEMES = {
    "cyan": {
        "name": "Cyberpunk Cyan",
        "primary": "#00f0ff",
        "primary_glow": "rgba(0, 240, 255, 0.35)",
        "secondary": "#0ea5e9",
        "bg_glass": "rgba(10, 15, 29, 0.82)",
        "card_bg": "rgba(15, 23, 42, 0.70)",
        "card_border": "rgba(0, 240, 255, 0.25)",
        "text_main": "#f8fafc",
        "text_dim": "#94a3b8",
        "accent_alert": "#ef4444",
        "accent_success": "#10b981",
        "accent_warning": "#f59e0b",
    },
    "matrix": {
        "name": "Matrix Green",
        "primary": "#00ff66",
        "primary_glow": "rgba(0, 255, 102, 0.35)",
        "secondary": "#059669",
        "bg_glass": "rgba(6, 20, 12, 0.85)",
        "card_bg": "rgba(10, 30, 18, 0.70)",
        "card_border": "rgba(0, 255, 102, 0.25)",
        "text_main": "#ecfdf5",
        "text_dim": "#6ee7b7",
        "accent_alert": "#ef4444",
        "accent_success": "#00ff66",
        "accent_warning": "#eab308",
    },
    "synthwave": {
        "name": "Synthwave Violet",
        "primary": "#d946ef",
        "primary_glow": "rgba(217, 70, 239, 0.35)",
        "secondary": "#a855f7",
        "bg_glass": "rgba(18, 10, 28, 0.85)",
        "card_bg": "rgba(28, 15, 45, 0.70)",
        "card_border": "rgba(217, 70, 239, 0.25)",
        "text_main": "#faf5ff",
        "text_dim": "#c084fc",
        "accent_alert": "#f43f5e",
        "accent_success": "#22c55e",
        "accent_warning": "#f59e0b",
    },
    "stealth_dark": {
        "name": "Minimal Dark Glass",
        "primary": "#38bdf8",
        "primary_glow": "rgba(56, 189, 248, 0.25)",
        "secondary": "#64748b",
        "bg_glass": "rgba(15, 23, 42, 0.88)",
        "card_bg": "rgba(30, 41, 59, 0.75)",
        "card_border": "rgba(148, 163, 184, 0.20)",
        "text_main": "#f1f5f9",
        "text_dim": "#94a3b8",
        "accent_alert": "#ef4444",
        "accent_success": "#10b981",
        "accent_warning": "#f59e0b",
    },
}


def get_stylesheet(theme_key: str = "cyan") -> str:
    """Generates the Qt CSS stylesheet for the requested theme."""
    t = THEMES.get(theme_key, THEMES["cyan"])

    return f"""
    /* Main Window Shell */
    #HUDContainer {{
        background-color: {t['bg_glass']};
        border: 1px solid {t['card_border']};
        border-radius: 14px;
    }}

    /* Click-Through Locked Shell (Minimalist frame) */
    #HUDContainerLocked {{
        background-color: {t['bg_glass']};
        border: 1px solid {t['primary_glow']};
        border-radius: 12px;
    }}

    /* Header Bar */
    #HeaderBar {{
        background-color: transparent;
        border-bottom: 1px solid {t['card_border']};
        padding: 4px 8px;
    }}

    QLabel {{
        color: {t['text_main']};
        font-family: 'Segoe UI', 'SF Pro Display', -apple-system, sans-serif;
    }}

    /* Title Label */
    #TitleLabel {{
        font-size: 13px;
        font-weight: 700;
        color: {t['primary']};
        letter-spacing: 0.5px;
    }}

    /* Stealth Status Pill */
    #StealthBadgeActive {{
        background-color: rgba(16, 185, 129, 0.2);
        color: #34d399;
        border: 1px solid #059669;
        border-radius: 10px;
        font-size: 11px;
        font-weight: 600;
        padding: 2px 8px;
    }}

    #StealthBadgeInactive {{
        background-color: rgba(239, 68, 68, 0.15);
        color: #f87171;
        border: 1px solid #dc2626;
        border-radius: 10px;
        font-size: 11px;
        font-weight: 600;
        padding: 2px 8px;
    }}

    /* Navigation Bar */
    #NavTabBar {{
        background-color: transparent;
        border-bottom: 1px solid {t['card_border']};
    }}

    QPushButton.NavTab {{
        background-color: transparent;
        color: {t['text_dim']};
        border: none;
        border-bottom: 2px solid transparent;
        font-size: 12px;
        font-weight: 600;
        padding: 6px 12px;
    }}

    QPushButton.NavTab:hover {{
        color: {t['text_main']};
        background-color: rgba(255, 255, 255, 0.05);
    }}

    QPushButton.NavTab[active="true"] {{
        color: {t['primary']};
        border-bottom: 2px solid {t['primary']};
    }}

    /* Action Buttons */
    QPushButton.ActionBtn {{
        background-color: {t['card_bg']};
        color: {t['text_main']};
        border: 1px solid {t['card_border']};
        border-radius: 6px;
        padding: 4px 10px;
        font-size: 11px;
        font-weight: 600;
    }}

    QPushButton.ActionBtn:hover {{
        background-color: {t['primary_glow']};
        border-color: {t['primary']};
        color: #ffffff;
    }}

    QPushButton.PrimaryActionBtn {{
        background-color: {t['primary']};
        color: #0b0f19;
        border: none;
        border-radius: 6px;
        padding: 5px 12px;
        font-size: 12px;
        font-weight: 700;
    }}

    QPushButton.PrimaryActionBtn:hover {{
        background-color: #ffffff;
    }}

    QPushButton.IconButton {{
        background-color: transparent;
        color: {t['text_dim']};
        border: 1px solid transparent;
        border-radius: 5px;
        padding: 3px;
        font-size: 12px;
    }}

    QPushButton.IconButton:hover {{
        background-color: rgba(255, 255, 255, 0.1);
        color: {t['text_main']};
    }}

    /* Cards / Sub-containers */
    .QFrame#HUDCard {{
        background-color: {t['card_bg']};
        border: 1px solid {t['card_border']};
        border-radius: 8px;
        padding: 8px;
    }}

    /* Sliders */
    QSlider::groove:horizontal {{
        border: none;
        height: 4px;
        background: rgba(255, 255, 255, 0.15);
        border-radius: 2px;
    }}

    QSlider::sub-page:horizontal {{
        background: {t['primary']};
        border-radius: 2px;
    }}

    QSlider::handle:horizontal {{
        background: #ffffff;
        border: 2px solid {t['primary']};
        width: 12px;
        height: 12px;
        margin: -4px 0;
        border-radius: 6px;
    }}

    /* Progress Bars */
    QProgressBar {{
        border: 1px solid {t['card_border']};
        border-radius: 5px;
        text-align: center;
        background-color: rgba(0, 0, 0, 0.3);
        color: {t['text_main']};
        font-size: 10px;
        font-weight: 600;
        height: 14px;
    }}

    QProgressBar::chunk {{
        background-color: {t['primary']};
        border-radius: 4px;
    }}

    /* Text Edit / Inputs */
    QTextEdit, QLineEdit {{
        background-color: rgba(0, 0, 0, 0.35);
        color: {t['text_main']};
        border: 1px solid {t['card_border']};
        border-radius: 6px;
        padding: 6px;
        font-family: 'Consolas', 'Courier New', monospace;
        font-size: 12px;
        selection-background-color: {t['primary']};
    }}

    QTextEdit:focus, QLineEdit:focus {{
        border: 1px solid {t['primary']};
    }}

    /* Combo Boxes */
    QComboBox {{
        background-color: {t['card_bg']};
        color: {t['text_main']};
        border: 1px solid {t['card_border']};
        border-radius: 6px;
        padding: 4px 8px;
        font-size: 11px;
    }}

    QComboBox::drop-down {{
        border: none;
    }}

    QComboBox QAbstractItemView {{
        background-color: {t['bg_glass']};
        color: {t['text_main']};
        border: 1px solid {t['card_border']};
        selection-background-color: {t['primary']};
        selection-color: #0b0f19;
    }}

    /* Scrollbars */
    QScrollBar:vertical {{
        background: transparent;
        width: 6px;
        margin: 0px;
    }}

    QScrollBar::handle:vertical {{
        background: rgba(255, 255, 255, 0.2);
        min-height: 20px;
        border-radius: 3px;
    }}

    QScrollBar::handle:vertical:hover {{
        background: {t['primary']};
    }}

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    """
