# -*- coding: utf-8 -*-
"""界面配色与样式表（经典 Windows 浅色桌面风格，朴素、无装饰）。"""

BG = "#f0f0f0"
BG_PANEL = "#f0f0f0"
BG_ELEV = "#e9e9e9"
BG_INPUT = "#ffffff"
BORDER = "#b5b5b5"
TEXT = "#1a1a1a"
MUTED = "#666666"
ACCENT = "#0078d7"
ACCENT_HOVER = "#1a86dc"
ACCENT_PRESSED = "#006cbd"
GREEN = "#107c10"
YELLOW = "#9a6700"
RED = "#c42b1c"
CYAN = "#005a9e"
PURPLE = "#6b3fa0"

STYLESHEET = f"""
* {{
    font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei UI", "Segoe UI", "SimSun", sans-serif;
    font-size: 12px;
    color: {TEXT};
}}
QWidget#root, QDialog#settingsDialog {{ background: {BG}; }}
QDialog#settingsDialog QStackedWidget, QDialog#settingsDialog QStackedWidget > QWidget {{ background: {BG}; }}
QFrame#card {{ background: {BG}; border: 1px solid #c9c9c9; }}
QFrame#toolbar {{ background: {BG}; border-bottom: 1px solid #d0d0d0; }}
QLabel#appTitle {{ font-size: 15px; font-weight: bold; }}
QLabel#appSubtitle {{ color: {MUTED}; }}
QLabel#sectionTitle {{ font-size: 13px; font-weight: bold; }}
QLabel#fieldLabel {{ color: #333333; }}
QLabel#fieldValue {{ color: {TEXT}; }}
QLabel#hint {{ color: {MUTED}; }}
QLabel#badge {{ color: #333333; background: #e9e9e9; border: 1px solid #c4c4c4; padding: 1px 6px; }}
QLabel#sliderValue {{ font-size: 14px; font-weight: bold; color: {CYAN}; }}

QMenuBar {{ background: {BG}; border-bottom: 1px solid #d0d0d0; padding: 1px 2px; }}
QMenuBar::item {{ padding: 4px 10px; background: transparent; }}
QMenuBar::item:selected {{ background: #cce8ff; border: 1px solid #9cc8ea; padding: 3px 9px; }}
QMenu {{ background: #ffffff; border: 1px solid #999999; padding: 2px 0; }}
QMenu::item {{ padding: 6px 28px 6px 22px; }}
QMenu::item:selected {{ background: #cce8ff; color: #000000; }}
QMenu::item:disabled {{ color: #9a9a9a; }}
QMenu::separator {{ height: 1px; background: #d0d0d0; margin: 4px 6px; }}

QPushButton {{
    background: #e9e9e9;
    border: 1px solid #adadad;
    padding: 5px 12px;
    min-height: 18px;
}}
QPushButton:hover {{ background: #e5f1fb; border-color: #0078d7; }}
QPushButton:pressed {{ background: #cce4f7; border-color: #005499; }}
QPushButton:disabled {{ background: #f0f0f0; color: #9a9a9a; border-color: #cccccc; }}
QPushButton#primary {{
    background: #0078d7;
    color: #ffffff;
    border: 1px solid #006cbd;
    font-weight: bold;
    padding: 5px 16px;
}}
QPushButton#primary:hover {{ background: #1a86dc; }}
QPushButton#primary:pressed {{ background: #006cbd; }}
QPushButton#primary:disabled {{ background: #b9d5ea; border-color: #a5c6de; color: #f5f5f5; }}
QPushButton#danger {{ color: #b02020; }}
QPushButton#ghost {{ background: transparent; border: 1px solid transparent; color: #333333; padding: 4px 8px; }}
QPushButton#ghost:hover {{ background: #e5f1fb; border-color: #a0c8e8; }}

QToolButton {{
    background: #e9e9e9;
    border: 1px solid #adadad;
    padding: 5px 8px;
}}
QToolButton:hover {{ background: #e5f1fb; border-color: #0078d7; }}
QToolButton::menu-indicator {{ subcontrol-position: right center; right: 4px; }}

QLineEdit, QPlainTextEdit, QTextEdit, QTextBrowser, QSpinBox, QComboBox {{
    background: #ffffff;
    border: 1px solid #adadad;
    padding: 3px 5px;
    border-radius: 0;
    selection-background-color: #0078d7;
    selection-color: #ffffff;
}}
QLineEdit:focus, QPlainTextEdit:focus, QTextBrowser:focus, QSpinBox:focus, QComboBox:focus {{ border-color: #0078d7; }}
QLineEdit:read-only {{ background: #fafafa; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox QAbstractItemView {{
    background: #ffffff;
    border: 1px solid #999999;
    selection-background-color: #cce8ff;
    selection-color: #000000;
    outline: none;
}}

QCheckBox {{ spacing: 6px; }}
QTableWidget {{
    background: #ffffff;
    alternate-background-color: #f7f9fc;
    border: 1px solid #adadad;
    gridline-color: #e6e6e6;
    selection-background-color: #cce8ff;
    selection-color: #000000;
    outline: none;
}}
QTableWidget::item {{ padding: 2px 5px; }}
QHeaderView::section {{
    background: #f0f0f0;
    color: #222222;
    border: none;
    border-right: 1px solid #d2d2d2;
    border-bottom: 1px solid #adadad;
    padding: 4px 6px;
    font-weight: normal;
}}
QTableCornerButton::section {{ background: #f0f0f0; border: none; border-bottom: 1px solid #adadad; }}

QListWidget {{ background: #ffffff; border: 1px solid #adadad; outline: none; }}
QListWidget::item {{ padding: 6px 8px; }}
QListWidget::item:selected {{ background: #cce8ff; color: #000000; }}

QProgressBar {{
    background: #ffffff;
    border: 1px solid #adadad;
    height: 14px;
    text-align: center;
    font-size: 11px;
}}
QProgressBar::chunk {{ background: #06b025; }}

QScrollBar:vertical {{ background: #f0f0f0; width: 15px; border-left: 1px solid #e0e0e0; }}
QScrollBar::handle:vertical {{ background: #cdcdcd; min-height: 24px; margin: 2px; }}
QScrollBar::handle:vertical:hover {{ background: #a6a6a6; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar:horizontal {{ background: #f0f0f0; height: 15px; border-top: 1px solid #e0e0e0; }}
QScrollBar::handle:horizontal {{ background: #cdcdcd; min-width: 24px; margin: 2px; }}
QSplitter::handle {{ background: #dcdcdc; }}
QToolTip {{ background: #ffffff; color: #1a1a1a; border: 1px solid #999999; padding: 3px 5px; }}
QMessageBox {{ background: #f0f0f0; }}
QScrollArea {{ background: #f0f0f0; }}
"""