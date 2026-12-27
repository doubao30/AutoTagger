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

# ====================================================================== 移动端（Android）样式
MOBILE_STYLESHEET = """
* {
    font-family: "Noto Sans CJK SC", "Noto Sans SC", "Source Han Sans CN", "Droid Sans Fallback", "Roboto", sans-serif;
    font-size: 16px;
    color: #172a3f;
}
QMainWindow#mainWindow, QDialog { background: #f3f6fb; }
QWidget#mobileRoot { background: #f3f6fb; }
QFrame#mobileTopBar {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1f5f9e, stop:1 #2f7fc4);
    border: none;
}
QLabel#mobileAppTitle { font-size: 20px; font-weight: 800; color: #ffffff; }
QLabel#mobileAppSub { font-size: 12px; color: #d6e9fb; }
QPushButton#mobileTopButton {
    background: rgba(255,255,255,0.16);
    border: 1px solid rgba(255,255,255,0.35);
    border-radius: 16px;
    color: #ffffff;
    padding: 8px 16px;
    min-height: 30px;
    font-size: 14px;
    font-weight: 600;
}
QPushButton#mobileTopButton:pressed { background: rgba(255,255,255,0.30); }

QScrollArea#mobileChips { background: #ffffff; border: none; border-bottom: 1px solid #e3e9f1; }
QWidget#mobileChipsInner { background: #ffffff; }
QPushButton#chip {
    background: #eff5fc;
    border: 1px solid #d8e5f4;
    border-radius: 18px;
    color: #1b4c7e;
    padding: 8px 14px;
    min-height: 34px;
    font-size: 14px;
    font-weight: 600;
}
QPushButton#chip:pressed { background: #d7e8fa; border-color: #2f6fb3; }
QPushButton#chip:disabled { background: #f4f6f9; color: #a7b2bf; border-color: #e7ecf2; }

QLabel#panelTitle { font-size: 17px; font-weight: 700; color: #173b61; }
QLabel#muted { color: #5d6d7e; font-size: 14px; }
QLabel#coverBox {
    background: #ffffff;
    border: 1px solid #d6e0ec;
    border-radius: 14px;
    color: #8a97a6;
    font-size: 14px;
}
QFrame#leftPanel { background: #f3f6fb; border: none; }
QFrame#mobilePanelCard {
    background: #ffffff;
    border: 1px solid #e1e8f1;
    border-radius: 16px;
}
QGraphicsView, QScrollArea { background: transparent; }
QLineEdit, QPlainTextEdit, QTextEdit, QTextBrowser, QSpinBox, QComboBox {
    background: #ffffff;
    border: 1px solid #d3deec;
    border-radius: 10px;
    padding: 9px 11px;
    min-height: 26px;
    font-size: 16px;
    selection-background-color: #2f6fb3;
    selection-color: #ffffff;
}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QTextBrowser:focus, QSpinBox:focus, QComboBox:focus {
    border: 2px solid #2f6fb3;
}
QLineEdit:disabled { background: #f4f7fb; color: #9aa8b7; border-color: #e4eaf2; }
QComboBox::drop-down { border: none; width: 28px; }
QComboBox QAbstractItemView {
    background: #ffffff;
    border: 1px solid #cfdbea;
    selection-background-color: #dcebfb;
    selection-color: #122b45;
    outline: none;
    font-size: 16px;
}

QPushButton {
    background: #ffffff;
    border: 1px solid #d2ddeb;
    border-radius: 12px;
    padding: 10px 16px;
    min-height: 30px;
    font-size: 15px;
    font-weight: 500;
}
QPushButton:hover { background: #f0f6fd; border-color: #7faad6; }
QPushButton:pressed { background: #dcebfa; border-color: #2f6fb3; }
QPushButton:disabled { background: #f0f3f7; color: #9ba8b7; border-color: #e3e9f1; }
QPushButton#primary {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2566a8, stop:1 #2f7fc4);
    color: #ffffff;
    border: 1px solid #1e5a96;
    font-weight: 700;
}
QPushButton#primary:pressed { background: #1f5b99; }
QPushButton#primary:disabled { background: #b7cee3; border-color: #aac4dc; color: #f3f8fc; }
QPushButton#danger { color: #c42b1c; }
QPushButton#ghost { background: transparent; border: 1px solid transparent; }

QToolButton { background: #ffffff; border: 1px solid #d2ddeb; border-radius: 10px; padding: 8px; }

QCheckBox { spacing: 10px; font-size: 15px; }
QCheckBox::indicator { width: 22px; height: 22px; }

QTableWidget {
    background: #ffffff;
    alternate-background-color: #f8fbff;
    border: none;
    gridline-color: #edf2f8;
    selection-background-color: #dcebfa;
    selection-color: #102a44;
    outline: none;
    font-size: 16px;
}
QTableWidget::item { padding: 10px 9px; }
QHeaderView::section {
    background: #edf4fc;
    color: #35526e;
    border: none;
    border-bottom: 1px solid #d7e3f0;
    padding: 10px 9px;
    font-size: 13px;
    font-weight: 700;
}
QTableCornerButton::section { background: #edf4fc; border: none; }

QListWidget {
    background: #ffffff;
    border: 1px solid #dfe7f1;
    border-radius: 12px;
    outline: none;
    font-size: 16px;
}
QListWidget::item { padding: 14px 12px; border-bottom: 1px solid #eef2f7; }
QListWidget::item:selected { background: #dcebfa; color: #10416f; }

QFrame#mobileBottomNav {
    background: #ffffff;
    border-top: 1px solid #dfe6ef;
}
QPushButton#navBtn {
    background: transparent;
    border: none;
    border-radius: 12px;
    color: #607286;
    padding: 6px 4px;
    min-height: 28px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#navBtn:checked { color: #1d63a8; background: #e6f1fc; }
QPushButton#navBtn:pressed { background: #dcebfa; }

QGroupBox {
    background: #ffffff;
    border: 1px solid #dce5ef;
    border-radius: 14px;
    margin-top: 16px;
    padding: 18px 12px 12px 12px;
    font-weight: 700;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 6px;
    color: #1f4973;
}
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: #c3cfdd; border-radius: 4px; min-height: 28px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar:horizontal { background: transparent; height: 6px; margin: 0 2px; }
QScrollBar::handle:horizontal { background: #c3cfdd; border-radius: 3px; min-width: 28px; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QSplitter::handle { background: #dfe6ef; }

QProgressBar {
    background: #e6edf5;
    border: none;
    border-radius: 5px;
    min-height: 10px;
    max-height: 10px;
    text-align: center;
    font-size: 10px;
}
QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #25a05c, stop:1 #46bd76); border-radius: 5px; }
QStatusBar { background: #ffffff; border-top: 1px solid #e3e9f1; color: #4f6072; font-size: 12px; }
QStatusBar::item { border: none; }
QToolTip { background: #1f3348; color: #ffffff; border: none; padding: 6px 8px; font-size: 13px; }
QMessageBox { background: #ffffff; }
QMessageBox QLabel { font-size: 15px; }
QDialog#mobileSheetDialog, QDialog#mobileFileDialog { background: #f3f6fb; }
QLabel#mobilePageTitle { font-size: 20px; font-weight: 800; color: #153a5f; }
QLabel#mobileSectionTitle { font-size: 13px; font-weight: 700; color: #56718d; padding: 12px 4px 4px 4px; }
QLabel#mobileHint { color: #637588; font-size: 13px; }
QFrame#mobileCard {
    background: #ffffff;
    border: 1px solid #e0e8f1;
    border-radius: 16px;
}
QPushButton#sheetAction {
    text-align: left;
    padding: 10px 12px;
    min-height: 34px;
    font-size: 14px;
}
QPushButton#sheetAction:checked { background: #dcebfa; border-color: #2f6fb3; color: #11406f; font-weight: 700; }
"""
