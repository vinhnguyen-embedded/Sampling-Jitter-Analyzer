"""Native controls and scientific plot defaults."""

import math

import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFrame, QLabel, QPushButton, QScrollArea, QVBoxLayout,
)

from PySide6.QtGui import QFont
from ui import theme
from ui.motion import Action, Presets

PRESETS = [("0 · không jitter", 0), ("10 ns", .01), ("100 ns", .1),
           ("1 µs", 1), ("10 µs · minh họa", 10), ("100 µs · minh họa", 100)]


def label(text="", role=None, wrap=False):
    widget = QLabel(text)
    widget.setWordWrap(wrap)
    if role:
        widget.setProperty("role", role)
    return widget


def button(text, slot, primary=False):
    return Action(text, slot, primary)

def panel(padding=16):
    widget = QFrame()
    widget.setObjectName("panel")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(padding, padding, padding, padding)
    layout.setSpacing(9)
    return widget, layout


def scroll(widget):
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setWidget(widget)
    return area


def number(name, minimum, maximum, value, decimals=0, suffix=""):
    control = QDoubleSpinBox()
    control.setAccessibleName(name)
    control.setKeyboardTracking(False)
    control.setDecimals(decimals)
    control.setRange(minimum, maximum)
    control.setValue(value)
    control.setSuffix(suffix)
    control.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.UpDownArrows)
    return control


def presets(sigma, *, compact=False):
    box = Presets()
    box.setAccessibleName("Mức jitter đặt sẵn")
    box.addItem("Tùy chỉnh", None)
    for display, value in PRESETS:
        box.addItem(display.partition(" · ")[0] if compact else display, value)
        box.setItemData(box.count() - 1, display, Qt.ItemDataRole.ToolTipRole)
    box.setCurrentIndex(max(0, box.findData(sigma.value())))
    box.activated.connect(lambda i: sigma.setValue(box.itemData(i)) if i else None)
    sigma.valueChanged.connect(lambda value: box.setCurrentIndex(max(0, box.findData(value))))
    return box


def plot(x_label, y_label, units_x=None, units_y=None):
    graph = pg.PlotWidget(background=theme.PAPER)
    graph.setMinimumHeight(100)
    graph.setAccessibleName(f"Biểu đồ {y_label} theo {x_label}")
    item = graph.getPlotItem()
    item.setLabel("bottom", x_label, units_x, color=theme.AXIS)
    item.setLabel("left", y_label, units_y, color=theme.AXIS)
    item.showGrid(x=True, y=True, alpha=.26)
    item.hideButtons()
    item.setMenuEnabled(False)
    for axis in ("left", "bottom"):
        item.getAxis(axis).setPen(theme.GRID)
        item.getAxis(axis).setTextPen(theme.AXIS)
        item.getAxis(axis).setTickFont(QFont(theme.MONO, 9))
        item.getAxis(axis).setStyle(maxTickLevel=0)
        item.getAxis(axis).enableAutoSIPrefix(False)
    return graph


def legend(graph):
    item = graph.getPlotItem()
    if item.legend is None:
        item.addLegend(offset=(-12, 9), labelTextColor=theme.AXIS, brush="#FBF8EF", pen=theme.GRID)
    else:
        item.legend.clear()


def trace(graph, x, y, color, text=None, *, dashed=False, marker=None, line=True, dense=False):
    pen = pg.mkPen(color, width=1.6, style=Qt.PenStyle.DashLine if dashed else Qt.PenStyle.SolidLine) if line else None
    curve = pg.PlotDataItem(name=text, pen=pen, symbol=marker, symbolSize=6,
                           symbolBrush=color, symbolPen=None, connect="finite", antialias=not dense)
    graph.addItem(curve)
    if dense:
        curve.setDownsampling(auto=True, method="peak")
        curve.setClipToView(True)
    curve.setData(x, y)
    return curve


def db(value):
    if math.isnan(value):
        return "N/A"
    if math.isinf(value):
        return "+∞" if value > 0 else "−∞"
    return f"{value:.2f} dB"
