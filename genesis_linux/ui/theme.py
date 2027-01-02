"""Colors and styles for every page."""

from PyQt6.QtGui import QColor, QPalette

from genesis_linux.core.check import FAIL, INFO, OK, WARN

INK = "#0e1116"
PANEL = "#161b22"
RAISED = "#1f2630"
LINE = "#2c3541"
TEXT = "#e7eaee"
MUTED = "#98a3b1"
ACCENT = "#7cb7e8"

STATUS_COLOR = {OK: "#7fc48c", WARN: "#e3b04b", FAIL: "#ec7f76", INFO: MUTED}
STATUS_MARK = {OK: "\u2713", WARN: "!", FAIL: "\u2715", INFO: "i"}
STATUS_WORD = {OK: "fine", WARN: "needs a look", FAIL: "has to be fixed", INFO: "for your information"}

STYLE = f"""
* {{ color: {TEXT}; font-size: 14px; }}
QMainWindow, QDialog, QWidget#page, QScrollArea, QWidget#scrolled {{ background: {INK}; border: none; }}
QWidget#side {{ background: {PANEL}; border-right: 1px solid {LINE}; }}
QLabel {{ background: transparent; }}
QLabel#appname {{ font-size: 15px; font-weight: 600; }}
QLabel#muted, QLabel#lead {{ color: {MUTED}; }}
QLabel#title {{ font-size: 24px; font-weight: 600; }}
QLabel#heading {{ font-size: 15px; font-weight: 600; }}
QLabel#problem {{ color: {STATUS_COLOR[FAIL]}; }}
QPushButton {{ background: {RAISED}; border: 1px solid {LINE}; border-radius: 6px; padding: 7px 14px; }}
QPushButton:hover {{ border-color: {MUTED}; }}
QPushButton:focus {{ border-color: {ACCENT}; }}
QPushButton:disabled {{ color: {MUTED}; background: {PANEL}; }}
QPushButton#primary {{ background: {ACCENT}; color: {INK}; border-color: {ACCENT}; font-weight: 600; }}
QPushButton#primary:hover {{ background: #97c7ee; }}
QPushButton#primary:focus {{ border-color: {TEXT}; }}
QPushButton#primary:disabled {{ background: {RAISED}; color: {MUTED}; border-color: {LINE}; }}
QPushButton#step {{ background: transparent; border: none; border-radius: 6px; padding: 8px 10px; text-align: left; }}
QPushButton#step:hover {{ background: {RAISED}; }}
QPushButton#step:focus {{ border: 1px solid {ACCENT}; padding: 7px 9px; }}
QPushButton#step:checked {{ background: {RAISED}; font-weight: 600; }}
QFrame#card {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 8px; }}
QLineEdit, QSpinBox, QComboBox, QPlainTextEdit {{
    background: {PANEL}; border: 1px solid {LINE}; border-radius: 6px; padding: 6px 8px;
    selection-background-color: {ACCENT}; selection-color: {INK};
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QPlainTextEdit:focus {{ border-color: {ACCENT}; }}
QComboBox QAbstractItemView {{ background: {RAISED}; selection-background-color: {ACCENT}; selection-color: {INK}; }}
QPlainTextEdit {{ font-family: monospace; font-size: 13px; }}
QRadioButton {{ spacing: 8px; padding: 3px 0; background: transparent; }}
QRadioButton:disabled {{ color: {MUTED}; }}
QRadioButton::indicator {{ width: 14px; height: 14px; border: 1px solid {MUTED}; border-radius: 8px; }}
QRadioButton::indicator:checked {{ width: 8px; height: 8px; border: 4px solid {ACCENT}; background: {INK}; }}
QRadioButton::indicator:disabled {{ border-color: {LINE}; }}
QRadioButton:focus {{ color: {ACCENT}; }}
QProgressBar {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 6px; text-align: center; height: 18px; }}
QProgressBar::chunk {{ background: #33587a; border-radius: 5px; }}
QScrollBar:vertical {{ background: {INK}; width: 12px; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 5px; min-height: 30px; margin: 2px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
"""


def apply(app):
    """The same look everywhere, since desktop styles fight with our colors."""
    role = QPalette.ColorRole
    colors = {
        role.Window: INK, role.WindowText: TEXT, role.Base: PANEL, role.AlternateBase: RAISED, role.Text: TEXT,
        role.Button: RAISED, role.ButtonText: TEXT, role.ToolTipBase: RAISED, role.ToolTipText: TEXT,
        role.PlaceholderText: MUTED, role.Highlight: ACCENT, role.HighlightedText: INK, role.Link: ACCENT,
    }
    palette = QPalette()
    for which, color in colors.items():
        palette.setColor(which, QColor(color))
    for which in (role.WindowText, role.Text, role.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, which, QColor(MUTED))
    app.setStyle("Fusion")
    # file pickers and message boxes take their colors from here, and not from the style sheet
    app.setPalette(palette)
    app.setStyleSheet(STYLE)
