"""Modern Black, White & Neon Blue QSS theme with safe dynamic palette support."""
from __future__ import annotations

COLORS: dict[str, str] = {
    "bg_root": "#060910",
    "bg_sidebar": "#0A0F1A",
    "bg_card": "#0E1525",
    "bg_card_hover": "#131D33",
    "bg_input": "#090D16",
    "border": "#19263F",
    "border_neon": "#00B8FF",
    "neon": "#00C8FF",
    "neon_hover": "#33D6FF",
    "neon_dim": "#0077AA",
    "text_primary": "#EAF2FF",
    "text_secondary": "#8EA3C3",
    "text_muted": "#5A6E8C",
    "success": "#00E6A0",
    "danger": "#FF4D6D",
    "danger_bg": "#2A1019",
    "warning": "#FFB84D",
}

ALLOWED_PALETTE_KEYS = set(COLORS.keys())


def build_qss(palette: dict[str, str] | None = None) -> str:
    """Generate the ZMAX Pets stylesheet from a validated color palette."""
    c = dict(COLORS)
    if palette:
        for k, v in palette.items():
            if k in ALLOWED_PALETTE_KEYS and isinstance(v, str) and v.startswith("#"):
                c[k] = v

    return f"""
* {{
    font-family: "Segoe UI", "Tahoma", "Arial", sans-serif;
    color: {c["text_primary"]};
    outline: none;
}}

QMainWindow, QWidget#RootWidget {{
    background-color: {c["bg_root"]};
}}

QWidget#Sidebar {{
    background-color: {c["bg_sidebar"]};
    border-left: 1px solid {c["border"]};
    border-right: 1px solid {c["border"]};
}}

QLabel#BrandTitle {{
    font-size: 19px;
    font-weight: 800;
    color: {c["neon"]};
    letter-spacing: 0.5px;
}}

QLabel#BrandSub {{
    font-size: 11px;
    color: {c["text_secondary"]};
}}

QLabel#PageTitle {{
    font-size: 24px;
    font-weight: 700;
    color: {c["text_primary"]};
}}

QLabel#PageSubtitle {{
    font-size: 13px;
    color: {c["text_secondary"]};
}}

QLabel#SectionTitle {{
    font-size: 15px;
    font-weight: 700;
    color: {c["text_primary"]};
}}

QLabel#MutedLabel {{
    font-size: 12px;
    color: {c["text_secondary"]};
}}

QLabel#SavedBadge {{
    font-size: 12px;
    font-weight: 600;
    color: {c["success"]};
    background-color: rgba(0, 230, 160, 0.12);
    border: 1px solid rgba(0, 230, 160, 0.35);
    border-radius: 10px;
    padding: 4px 10px;
}}

QLabel#HeroBadge {{
    font-size: 11px;
    font-weight: 700;
    color: {c["neon"]};
    background-color: rgba(0, 200, 255, 0.12);
    border: 1px solid {c["border_neon"]};
    border-radius: 10px;
    padding: 3px 10px;
}}

QLabel#HeroTitle {{
    font-size: 28px;
    font-weight: 800;
    color: #FFFFFF;
}}

QLabel#HeroSubtitle {{
    font-size: 13px;
    color: #C2D4EE;
}}

QLabel#StatValue {{
    font-size: 26px;
    font-weight: 800;
    color: {c["neon"]};
}}

QLabel#StatLabel {{
    font-size: 12px;
    color: {c["text_secondary"]};
}}

QFrame#Card {{
    background-color: {c["bg_card"]};
    border: 1px solid {c["border"]};
    border-radius: 14px;
}}

QFrame#HeroCard {{
    background-color: {c["bg_card"]};
    border: 1px solid {c["border_neon"]};
    border-radius: 16px;
}}

QFrame#StatCard {{
    background-color: {c["bg_card"]};
    border: 1px solid {c["border"]};
    border-radius: 12px;
}}

QFrame#StatCard:hover {{
    border: 1px solid {c["border_neon"]};
    background-color: {c["bg_card_hover"]};
}}

QFrame#CharCard {{
    background-color: {c["bg_card"]};
    border: 1px solid {c["border"]};
    border-radius: 12px;
}}

QFrame#CharCard:hover {{
    border: 1px solid {c["neon"]};
    background-color: {c["bg_card_hover"]};
}}

QFrame#CharCard[active="true"] {{
    border: 1.5px solid {c["neon"]};
    background-color: {c["bg_card_hover"]};
}}

QPushButton#NavBtn {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 10px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 600;
    color: {c["text_secondary"]};
}}

QPushButton#NavBtn:hover {{
    background-color: {c["bg_card_hover"]};
    color: {c["text_primary"]};
}}

QPushButton#NavBtn:checked {{
    background-color: rgba(0, 200, 255, 0.14);
    border: 1px solid {c["border_neon"]};
    color: {c["neon"]};
}}

QPushButton#PrimaryBtn {{
    background-color: {c["neon"]};
    color: #03101C;
    border: 1px solid {c["neon"]};
    border-radius: 10px;
    padding: 8px 18px;
    font-size: 13px;
    font-weight: 700;
}}

QPushButton#PrimaryBtn:hover {{
    background-color: {c["neon_hover"]};
    border: 1px solid {c["neon_hover"]};
}}

QPushButton#PrimaryBtn:pressed {{
    background-color: {c["neon_dim"]};
    border: 1px solid {c["neon_dim"]};
}}

QPushButton#PrimaryBtn:disabled {{
    background-color: #1A2B45;
    border: 1px solid #243958;
    color: {c["text_muted"]};
}}

QPushButton#SecondaryBtn {{
    background-color: {c["bg_card_hover"]};
    color: {c["text_primary"]};
    border: 1px solid {c["border"]};
    border-radius: 10px;
    padding: 8px 15px;
    font-size: 13px;
    font-weight: 600;
}}

QPushButton#SecondaryBtn:hover {{
    border: 1px solid {c["neon"]};
    background-color: {c["bg_card_hover"]};
}}

QPushButton#DangerBtn {{
    background-color: {c["danger_bg"]};
    color: {c["danger"]};
    border: 1px solid {c["danger"]};
    border-radius: 10px;
    padding: 8px 15px;
    font-size: 13px;
    font-weight: 700;
}}

QPushButton#DangerBtn:hover {{
    background-color: #3D1422;
    border: 1px solid {c["danger"]};
}}

QPushButton#FilterBtn {{
    background-color: {c["bg_card"]};
    color: {c["text_secondary"]};
    border: 1px solid {c["border"]};
    border-radius: 16px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#FilterBtn:hover {{
    color: {c["text_primary"]};
    border: 1px solid {c["border_neon"]};
}}

QPushButton#FilterBtn:checked {{
    background-color: rgba(0, 200, 255, 0.16);
    color: {c["neon"]};
    border: 1px solid {c["neon"]};
}}

QPushButton#LangBtn {{
    background-color: {c["bg_card"]};
    color: {c["neon"]};
    border: 1px solid {c["border_neon"]};
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 700;
}}

QPushButton#LangBtn:hover {{
    background-color: rgba(0, 200, 255, 0.16);
}}

QPushButton#CardToggleBtn {{
    background-color: {c["bg_card_hover"]};
    color: {c["text_primary"]};
    border: 1px solid {c["border"]};
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#CardToggleBtn:hover {{
    border: 1px solid {c["neon"]};
}}

QPushButton#CardToggleBtn[active="true"] {{
    background-color: rgba(0, 200, 255, 0.18);
    color: {c["neon"]};
    border: 1px solid {c["neon"]};
}}

QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QKeySequenceEdit, QSpinBox, QDoubleSpinBox {{
    background-color: {c["bg_input"]};
    border: 1px solid {c["border"]};
    border-radius: 9px;
    padding: 7px 10px;
    font-size: 13px;
    color: {c["text_primary"]};
    selection-background-color: {c["neon_dim"]};
}}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QKeySequenceEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 1px solid {c["neon"]};
}}

QComboBox::drop-down {{
    border: none;
    width: 24px;
}}

QComboBox QAbstractItemView {{
    background-color: {c["bg_card"]};
    border: 1px solid {c["border"]};
    selection-background-color: rgba(0, 200, 255, 0.25);
    color: {c["text_primary"]};
}}

QSlider::groove:horizontal {{
    border: none;
    height: 6px;
    background: {c["border"]};
    border-radius: 3px;
}}

QSlider::sub-page:horizontal {{
    background: {c["neon"]};
    border-radius: 3px;
}}

QSlider::handle:horizontal {{
    background: #FFFFFF;
    border: 2px solid {c["neon"]};
    width: 16px;
    height: 16px;
    margin: -6px 0;
    border-radius: 9px;
}}

QSlider::handle:horizontal:hover {{
    background: {c["neon_hover"]};
}}

QCheckBox {{
    font-size: 13px;
    spacing: 8px;
}}

QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid {c["border"]};
    background-color: {c["bg_input"]};
}}

QCheckBox::indicator:checked {{
    background-color: {c["neon"]};
    border: 1px solid {c["neon"]};
}}

QScrollArea {{
    background-color: transparent;
    border: none;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px;
}}

QScrollBar::handle:vertical {{
    background: #1F3152;
    border-radius: 4px;
    min-height: 28px;
}}

QScrollBar::handle:vertical:hover {{
    background: {c["neon_dim"]};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 8px;
}}

QScrollBar::handle:horizontal {{
    background: #1F3152;
    border-radius: 4px;
}}

QToolTip {{
    background-color: {c["bg_card"]};
    color: {c["text_primary"]};
    border: 1px solid {c["neon"]};
    padding: 5px 8px;
    border-radius: 6px;
}}

QMessageBox {{
    background-color: {c["bg_card"]};
}}
"""


QSS = build_qss(COLORS)
