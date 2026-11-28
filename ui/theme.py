"""Shared palette for Qt and PyQtGraph."""

CANVAS = "#262626"
SURFACE = "#262626"
RAISED = "#303030"
BORDER = "#494949"
TEXT = "#F2EFE8"
SECONDARY = "#BDBBB5"
MUTED = "#AAA8A2"
ACCENT = "#EEE7D8"
IDEAL = "#225570"
JITTERED = "#87520C"
ERROR = "#9B3E31"
THEORY = "#456249"
REFERENCE = "#666058"
GRID = "#8E8575"

CONFIGURATION = "#AEA699"
PAPER = "#F5F2E7"
AXIS = "#504B42"
MONO = "IBM Plex Mono"

STYLE = f"""
QWidget {{ background: {CANVAS}; color: {TEXT}; font-size: 13px; }}
QFrame#header {{ background: {SURFACE}; border-bottom: 1px solid {BORDER}; }}
QFrame#panel {{ background: {SURFACE}; border: 0; }}
QFrame#configuration {{ background: {CONFIGURATION}; border-radius: 8px; }}
QFrame#configuration QLabel {{ color: #262522; }}
QFrame#configuration QComboBox, QFrame#configuration QAbstractSpinBox,
QFrame#configuration QPushButton {{ border-color: #554f47; }}
QFrame#configuration QComboBox:focus, QFrame#configuration QAbstractSpinBox:focus,
QFrame#configuration QPushButton:focus {{ border-color: #fff8eb; }}
QFrame#rule {{ background: {BORDER}; }}
QLabel {{ background: transparent; }}
QLabel[role="metricHero"] {{ font: 38px "IBM Plex Mono"; }}
QLabel[role="title"] {{ font-size: 26px; font-weight: 500; }}
QLabel[role="hero"] {{ font-size: 40px; font-weight: 500; }}
QLabel[role="section"] {{ font-size: 17px; font-weight: 500; }}
QLabel[role="muted"] {{ color: {SECONDARY}; }}
QLabel[role="warning"] {{ color: #E0BF8B; }}
QLabel[role="metric"] {{ font: 19px "IBM Plex Mono"; color: {TEXT}; }}
QPushButton, QToolButton, QComboBox, QLineEdit, QAbstractSpinBox {{
    color: {TEXT}; background: {RAISED}; border: 1px solid {BORDER};
    border-radius: 8px; min-height: 34px; padding: 0 11px; }}
QFrame#panel QPushButton, QFrame#panel QComboBox, QFrame#panel QLineEdit,
QFrame#panel QAbstractSpinBox {{ background: {RAISED}; }}
QAbstractSpinBox QLineEdit, QFrame#panel QAbstractSpinBox QLineEdit {{
    background: transparent; color: {TEXT}; padding: 0; margin: 0;
    min-height: 0; border: 0;
}}
QPushButton:hover, QToolButton:hover {{ border-color: {ACCENT}; }}
QPushButton:focus, QToolButton:focus, QComboBox:focus, QLineEdit:focus,
QAbstractSpinBox:focus, QSlider:focus {{ border: 1px solid {ACCENT}; }}
QPushButton[primary="true"], QFrame#panel QPushButton[primary="true"] {{
    background: {ACCENT}; color: {CANVAS}; font-weight: 500; }}
QPushButton[nav="true"] {{ background: transparent; border-color: transparent; color: {SECONDARY}; }}
QPushButton[nav="true"]:checked {{ background: {RAISED}; color: {TEXT}; border-color: {BORDER}; }}
QPushButton:disabled, QComboBox:disabled {{ color: {MUTED}; border-color: {BORDER}; }}
QTabWidget::pane {{ border: 0; }}
QTabBar::tab {{ color: {SECONDARY}; padding: 9px 13px; border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {TEXT}; border-bottom-color: transparent; }}
QScrollArea {{ border: 0; }}
QScrollBar:vertical {{ background: {CANVAS}; width: 7px; margin: 1px; }}
QScrollBar::handle:vertical {{ background: {BORDER}; min-height: 24px; border-radius: 3px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QSplitter::handle {{ background: {CANVAS}; }}
QSlider::groove:horizontal {{ height: 4px; background: {BORDER}; border-radius: 2px; }}
QSlider::handle:horizontal {{ width: 13px; margin: -5px 0; background: {ACCENT}; border-radius: 6px; }}
QToolTip {{ background: {SURFACE}; color: {TEXT}; border: 1px solid {BORDER}; }}
"""
