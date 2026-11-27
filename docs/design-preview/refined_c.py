"""Prototype C refinement. Unslop by Damir Sokolovsky, CC BY 4.0."""
import sys
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import (QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt,
                            QTimer, QVariantAnimation)
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QGraphicsOpacityEffect,
                               QLabel, QPushButton, QTabBar)

import preview as original
from preview import VIEWS, Preview, divider, label, layout

PAPER = "#f5f2e7"
AXIS = "#504b42"
GRID = "#8e8575"
BLUE, AMBER, CORAL, SAGE = "#225570", "#87520c", "#9b3e31", "#456249"
REFERENCE = "#666058"
BASE, SURFACE, INK = "#262626", "#303030", "#f2efe8"
SANS, MONO = "Segoe UI", "Cascadia Mono"


def motion(parent, setter, duration=150):
    animation = QVariantAnimation(parent)
    animation.setDuration(duration)
    animation.setEasingCurve(QEasingCurve.Type.OutCubic)
    animation.valueChanged.connect(setter)
    return animation


def animate(animation, start, end):
    animation.stop()
    animation.setStartValue(start)
    animation.setEndValue(end)
    animation.start()


class Action(QPushButton):
    def __init__(self, text, command, primary=False):
        super().__init__(text)
        self.clicked.connect(command)
        self.primary = primary
        self.hover = self.press = self.ripple = 0.
        self.origin = QPointF()
        self.hover_animation = motion(self, lambda value: self.set_level("hover", value), 115)
        self.press_animation = motion(self, lambda value: self.set_level("press", value), 85)
        self.ripple_animation = motion(self, lambda value: self.set_level("ripple", value), 285)
        self.setMinimumHeight(36)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pressed.connect(self.impulse)
        self.released.connect(lambda: animate(self.press_animation, self.press, 0.))

    def set_level(self, name, value):
        setattr(self, name, value)
        self.update()

    def enterEvent(self, event):
        animate(self.hover_animation, self.hover, 1.)
        super().enterEvent(event)

    def leaveEvent(self, event):
        animate(self.hover_animation, self.hover, 0.)
        super().leaveEvent(event)

    def impulse(self):
        animate(self.press_animation, self.press, 1.)
        if self.primary:
            if not self.underMouse():
                self.origin = QPointF(self.rect().center())
            animate(self.ripple_animation, .001, 1.)

    def mousePressEvent(self, event):
        self.origin = event.position()
        super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(.75, .75 + self.press, -.75, -.75)
        shape = QPainterPath()
        shape.addRoundedRect(rect, 7, 7)
        level = round((235 + 13*self.hover - 18*self.press) if self.primary
                      else (47 + 10*self.hover - 5*self.press))
        painter.fillPath(shape, QColor(level, level, level-2 if self.primary else level))
        painter.setPen(QColor("#d9ceba" if self.hasFocus() else "#525252" if not self.primary else "#dedbd3"))
        painter.drawPath(shape)
        if self.primary and 0 < self.ripple < 1:
            painter.save()
            painter.setClipPath(shape)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(40, 36, 28, int(36*(1-self.ripple))))
            radius = self.ripple * (self.width() + self.height())
            painter.drawEllipse(self.origin, radius, radius)
            painter.restore()
        painter.setPen(QColor("#252525" if self.primary else INK))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text())


class Tabs(QTabBar):
    def __init__(self):
        super().__init__()
        self.indicator = QRectF()
        self.slide = motion(self, self.set_indicator, 175)
        self.currentChanged.connect(self.move_indicator)

    def set_indicator(self, rect):
        self.indicator = rect
        self.update()

    def target(self):
        rect = self.tabRect(self.currentIndex())
        return QRectF(rect.left()+12, rect.bottom()-1, max(0, rect.width()-24), 2)

    def move_indicator(self, _):
        end = self.target()
        animate(self.slide, self.indicator if not self.indicator.isEmpty() else end, end)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.slide.stop()
        self.set_indicator(self.target())

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.fillRect(self.indicator, QColor("#e8dac0"))


class Presets(QComboBox):
    def showPopup(self):
        super().showPopup()
        popup = self.view().window()
        if popup is self.window():
            return
        self.fade = QPropertyAnimation(popup, b"windowOpacity", self)
        self.fade.setDuration(135)
        self.fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.fade.setStartValue(.35)
        self.fade.setEndValue(1.)
        self.fade.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)


class CursorSwitch(QCheckBox):
    def __init__(self):
        super().__init__("Con trỏ mẫu")
        self.setChecked(True)
        self.position = 1.
        self.slide = motion(self, self.set_position, 140)
        self.toggled.connect(lambda value: animate(self.slide, self.position, float(value)))
        self.setMinimumWidth(128)
        self.setFixedHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_position(self, value):
        self.position = value
        self.update()

    def hitButton(self, position):
        return self.rect().contains(position)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor("#d9ceba" if self.hasFocus() else "#565656"))
        painter.setBrush(QColor("#414141"))
        painter.drawRoundedRect(QRectF(1, 7, 32, 17), 8, 8)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#f0e7d4" if self.isChecked() else "#a5a5a5"))
        painter.drawEllipse(QRectF(4 + 14*self.position, 10, 11, 11))
        painter.setPen(QColor(INK))
        painter.drawText(QRectF(42, 0, self.width()-42, self.height()), Qt.AlignmentFlag.AlignVCenter, self.text())


class RefinedC(Preview):
    def __init__(self):
        self.previous_snr = None
        self.cursor_items = []
        self.selected = None
        super().__init__("C")
        self.setWindowTitle("Sampling Jitter Analyzer · Prototype C")
        self.setMinimumSize(1024, 700)
        self.setStyleSheet(f"""
          QWidget {{background:{BASE};color:{INK};}}
          QLabel[tone="quiet"] {{color:#bdbbb5;}}
          QFrame[rule="true"] {{background:#494949;}}
          QDoubleSpinBox,QComboBox {{background:{SURFACE};border:1px solid #505050;border-radius:6px;
              padding:0 8px;min-height:32px;font-size:13px;}}
          QComboBox QAbstractItemView {{background:#343434;color:{INK};selection-background-color:#515151;}}
          QDoubleSpinBox:focus,QComboBox:focus {{border-color:#d9ceba;}}
          QTabBar::tab {{background:transparent;color:#bdbbb5;padding:8px 14px;font-size:14px;}}
          QTabBar::tab:selected,QTabBar::tab:hover {{color:{INK};}}
          QTabBar::tab:focus {{background:#343434;}}
        """)
        for item in self.findChildren(QLabel):
            if item not in self.metrics:
                font = item.font()
                font.setFamily(SANS)
                item.setFont(font)
        for item in self.metrics:
            font = item.font()
            font.setFamily(MONO)
            item.setFont(font)
        self.readout_fade = QGraphicsOpacityEffect(self.sample_readout)
        self.readout_fade.setOpacity(1.)
        self.sample_readout.setGraphicsEffect(self.readout_fade)
        self.tooltip_fade = QPropertyAnimation(self.readout_fade, b"opacity", self)
        self.tooltip_fade.setDuration(125)
        self.tooltip_fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.note_motion = motion(self, self.fade_note, 135)
        self.cursor_switch.toggled.connect(self.cursor_visibility)
        for graph in (self.graph, self.residual):
            graph.scene().sigMouseMoved.connect(lambda point, graph=graph: self.track_sample(graph, point))
            graph.scene().sigMouseClicked.connect(lambda event, graph=graph: self.pick_sample(graph, event))
        self.show_sample(self.selected)

    def plot(self):
        graph = super().plot()
        graph.setBackground(PAPER)
        graph.showGrid(x=True, y=True, alpha=.30)
        for name in ("left", "bottom"):
            axis = graph.getAxis(name)
            axis.setPen(GRID)
            axis.setTextPen(AXIS)
            axis.setTickFont(QFont(MONO, 9))
            axis.setStyle(maxTickLevel=0)
        graph.getAxis("left").setWidth(68)
        return graph

    def concept_c(self, root):
        old_tabs = self.tabs
        self.tabs = Tabs()
        self.tabs.setExpanding(False)
        for text in VIEWS:
            self.tabs.addTab(text)
        self.tabs.setCurrentIndex(1)
        self.tabs.currentChanged.connect(self.draw)
        old_tabs.deleteLater()
        old_combo = self.preset
        self.preset = Presets()
        self.preset.setAccessibleName("Mức jitter đặt sẵn")
        for i in range(old_combo.count()):
            self.preset.addItem(old_combo.itemText(i), old_combo.itemData(i))
        self.preset.activated.connect(self.choose_preset)
        old_combo.deleteLater()
        root.addLayout(self.title("Phân tích sin", "Đối chiếu tín hiệu và sai số trên cùng trục thời gian", 36))
        body = layout(horizontal=True, gap=24)
        chart = layout(gap=8)
        top = layout(horizontal=True, gap=8)
        top.addWidget(self.tabs, 1)
        self.cursor_switch = CursorSwitch()
        top.addWidget(self.cursor_switch)
        chart.addLayout(top)
        chart.addLayout(self.chart_header())
        chart.addWidget(self.graph, 3)
        chart.addWidget(label("Sai số theo mẫu", 15, weight=500))
        chart.addWidget(self.residual, 1)
        readings = layout(horizontal=True, gap=8)
        self.sample_readout = label("", 13, "quiet")
        self.sample_readout.setMinimumHeight(24)
        readings.addWidget(self.sample_readout, 1)
        chart.addLayout(readings)
        body.addLayout(chart, 1)
        body.addWidget(divider(True))
        rail = layout(gap=8)
        rail.addWidget(label("Kết quả mô phỏng", 16, weight=500))
        rail.addWidget(self.metrics[0])
        rail.addWidget(label("SNR mô phỏng · dB", 13, "quiet"))
        rail.addSpacing(4)
        for item, name in zip(self.metrics[1:], ("RMS sai số", "SNR xấp xỉ", "σₜ đo được")):
            row = layout(horizontal=True, gap=8)
            row.addWidget(label(name, 13, "quiet"), 1)
            row.addWidget(item)
            rail.addLayout(row)
        rail.addSpacing(8)
        rail.addWidget(divider())
        rail.addSpacing(8)
        rail.addWidget(label("Cấu hình lấy mẫu", 16, weight=500))
        for i in (0, 2, 4, 6):
            row = layout(horizontal=True, gap=8)
            row.addWidget(self.fields[i], 1)
            if i < 6:
                row.addWidget(self.fields[i+1], 1)
            else:
                box = layout(gap=4)
                box.addWidget(label("Mức jitter", 13, "quiet"))
                box.addWidget(self.preset)
                row.addLayout(box, 1)
            rail.addLayout(row)
        rail.addSpacing(4)
        rail.addLayout(self.actions())
        rail.addStretch()
        from PySide6.QtWidgets import QWidget
        panel = QWidget()
        panel.setFixedWidth(304)
        panel.setLayout(rail)
        body.addWidget(panel)
        root.addLayout(body, 1)
        self.metric_motion = motion(self, lambda x: self.metrics[0].setText(f"{x:.2f}"), 170)

    def actions(self):
        row = layout(horizontal=True, gap=8)
        row.addWidget(Action("Seed mới", self.new_seed), 1)
        row.addWidget(Action("Mô phỏng", self.run, True), 1)
        return row

    def run(self):
        previous = getattr(self, "result", None)
        super().run()
        current = getattr(self, "result", None)
        self.metric_motion.stop()
        if previous is not None and current is not previous:
            a, b = previous.snr_db, current.snr_db
            if np.isfinite(a) and np.isfinite(b) and a != b:
                animate(self.metric_motion, float(a), float(b))

    def curve(self, graph, x, y, color, **kwargs):
        item = super().curve(graph, x, y, color, **kwargs)
        if item is None:
            item = graph.listDataItems()[-1]
        if hasattr(self, "tooltip_fade"):
            item.setOpacity(.48)
            previous = getattr(self, "chart_motion", [])
            previous.append(item)
            self.chart_motion = previous
        return item

    def legend(self, *items):
        shell_colors = {BLUE:"#a9c5d5", AMBER:"#e0bf8b", CORAL:"#e0a698", SAGE:"#b5c9ad", REFERENCE:"#bdbbb5"}
        super().legend(*((shell_colors.get(color, color), symbol, text) for color, symbol, text in items))

    def draw(self, *args):
        if hasattr(self, "curve_fade"):
            self.curve_fade.stop()
        self.chart_motion = []
        self.cursor_items = []
        self.cursor_note = None
        self.delta_span = None
        super().draw(*args)
        for graph in (self.graph, self.residual):
            for axis_name in ("left", "bottom"):
                axis = graph.getAxis(axis_name)
                axis.setLabel(axis.labelText, units=axis.labelUnits, color=AXIS)
        view = VIEWS[self.tabs.currentIndex()]
        if view == "Dạng sóng":
            self.graph.hideAxis("bottom")
            self.residual.setXLink(self.graph)
        else:
            self.graph.showAxis("bottom")
        if view in ("Dạng sóng", "Sai số"):
            self.graph.setXRange(0, self.result.t_ideal[self.count-1]*1e3, padding=.025)
        self.make_cursor()
        if self.chart_motion:
            self.curve_fade = getattr(self, "curve_fade", None) or motion(self, self.fade_curves, 160)
            animate(self.curve_fade, .48, 1.)

    def fade_curves(self, opacity):
        for item in self.chart_motion:
            item.setOpacity(opacity)

    def make_cursor(self):
        view = VIEWS[self.tabs.currentIndex()]
        if view in ("Lấy mẫu", "Dạng sóng", "Sai số"):
            graphs = (self.graph, self.residual) if self.residual.isVisibleTo(self) else (self.graph,)
            for graph in graphs:
                hair = pg.InfiniteLine(angle=90, pen=pg.mkPen("#786d5b", width=1))
                graph.addItem(hair, ignoreBounds=True)
                mark = pg.PlotDataItem(pen=None, symbol="o", symbolSize=9, symbolBrush=PAPER,
                                       symbolPen=pg.mkPen(CORAL, width=2))
                graph.addItem(mark, ignoreBounds=True)
                self.cursor_items.append((graph, hair, mark))
            self.cursor_note = pg.TextItem(color=AXIS, fill="#fbf8ef", border="#c7bdab", anchor=(0, 0))
            self.cursor_note.setFont(QFont(MONO, 9))
            self.cursor_note.setZValue(20)
            self.graph.addItem(self.cursor_note, ignoreBounds=True)
            self.cursor_note.hide()
            if view == "Lấy mẫu":
                # Replace the overview arrow with the displacement of the selected sample.
                for item in list(self.graph.items()):
                    if isinstance(item, pg.ArrowItem):
                        self.graph.removeItem(item)
                lines = self.graph.listDataItems()
                self.graph.removeItem(lines[-2])
                self.delta_span = pg.PlotDataItem(pen=pg.mkPen(CORAL, width=2))
                self.graph.addItem(self.delta_span, ignoreBounds=True)
        self.selected = min(self.count-1, 71) if self.selected is None else min(self.selected, self.count-1)
        self.show_sample(self.selected)

    def cursor_visibility(self, checked):
        self.show_sample(self.selected)
        animate(self.tooltip_fade, self.readout_fade.opacity(), 1. if checked else .72)

    def pick_sample(self, graph, event):
        self.track_sample(graph, event.scenePos())

    def track_sample(self, graph, point):
        if not self.cursor_switch.isChecked() or not any(entry[0] is graph for entry in self.cursor_items):
            return
        viewbox = graph.getViewBox()
        if not viewbox.sceneBoundingRect().contains(point):
            if self.cursor_note is not None:
                self.cursor_note.hide()
            return
        x = viewbox.mapSceneToView(point).x()
        sample = min(self.count-1, max(0, round(x * self.result.sample_rate_hz / 1000)))
        if sample != self.selected:
            self.show_sample(sample)
        note = self.cursor_note
        if note is not None:
            r = self.result
            (left, right), (bottom, top) = self.graph.getViewBox().viewRange()
            t = r.t_ideal[sample]*1e3
            note.setText(f"  Δt {r.delta_t[sample]*1e6:+.2f} µs   ·   n {sample}  ")
            note.setAnchor((1 if t > (left+right)/2 else 0, 0))
            note.setPos(np.clip(t, left, right), top - (top-bottom)*.045)
            if not note.isVisible():
                note.show()
                animate(self.note_motion, .25, 1.)

    def fade_note(self, opacity):
        if self.cursor_note is not None:
            self.cursor_note.setOpacity(opacity)

    def show_sample(self, index):
        enabled = self.cursor_switch.isChecked() and bool(self.cursor_items) and index is not None
        for _, hair, mark in self.cursor_items:
            hair.setVisible(enabled)
            mark.setVisible(enabled)
        if not enabled:
            if self.cursor_note is not None:
                self.cursor_note.hide()
            if self.delta_span is not None:
                self.delta_span.hide()
            self.sample_readout.setText(self.plot_note.text())
            return
        self.selected = index
        r = self.result
        t, tj, dt = r.t_ideal[index]*1e3, r.t_jittered[index]*1e3, r.delta_t[index]*1e6
        view = VIEWS[self.tabs.currentIndex()]
        for graph, hair, mark in self.cursor_items:
            x = tj if view == "Lấy mẫu" and graph is self.graph else t
            y = r.error[index] if graph is self.residual or view == "Sai số" else r.jittered[index]
            hair.setValue(x)
            mark.setData([x], [y])
        if self.delta_span is not None:
            self.delta_span.setData([t, tj], [r.ideal[index], r.ideal[index]])
            self.delta_span.show()
        self.sample_readout.setText(f"Mẫu {index}   ·   t {t:.3f} ms   ·   tⱼ {tj:.3f} ms   ·   Δt {dt:+.2f} µs   ·   Sai số {r.error[index]:+.4f}")


def configure_fonts(app):
    global SANS, MONO
    root = Path(__file__).resolve().parents[2] / "assets" / "fonts"
    for path in root.glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(path))
    families = QFontDatabase.families()
    if "Be Vietnam Pro" in families:
        SANS = "Be Vietnam Pro"
    if "IBM Plex Mono" in families:
        MONO = "IBM Plex Mono"
    app.setFont(QFont(SANS, 10))


if __name__ == "__main__":
    app = QApplication([])
    configure_fonts(app)
    pg.setConfigOptions(antialias=True)
    original.BLUE, original.AMBER, original.CORAL, original.SAGE = BLUE, AMBER, CORAL, SAGE
    original.button = lambda text, callback, primary=False: Action(text, callback, primary)
    window = RefinedC()
    capture = "--capture" in sys.argv
    if capture:
        window.setFixedSize(1440, 900)
    window.show()

    if capture:
        def verify_and_capture():
            try:
                assert window.size().width() == 1440
                assert window.graph.backgroundBrush().color().name() == PAPER
                root = Path(__file__).parent
                assert window.grab().save(str(root / "C-refined.png"))
                for index in (0, 2, 3, 4, 5, 1):
                    window.tabs.setCurrentIndex(index)
                window.cursor_switch.click()
                assert not window.cursor_items[0][1].isVisible()
                window.cursor_switch.click()
                assert window.cursor_items[0][1].isVisible()
                snr = window.result.snr_db
                window.values[2].setValue(1.)
                window.run()
                assert window.result.snr_db > snr
                window.values[2].setValue(0.)
                window.run()
                assert np.all(window.result.error == 0)
                window.values[2].setValue(10.)
                window.run()
                window.tabs.setCurrentIndex(0)
                box = window.graph.getViewBox()
                window.track_sample(window.graph, box.mapViewToScene(QPointF(1.48, .1)))
                assert window.cursor_note.isVisible()
            except Exception:
                import traceback
                traceback.print_exc()
                app.exit(1)
                return
            QTimer.singleShot(260, capture_sampling)

        def capture_sampling():
            root = Path(__file__).parent
            if not window.grab().save(str(root / "C-refined-sampling.png")):
                app.exit(1)
                return
            print(app.platformName(), window.size(), SANS, MONO, flush=True)
            window.setMinimumSize(1024, 700)
            window.setMaximumSize(16777215, 16777215)
            window.resize(1280, 760)
            window.tabs.setCurrentIndex(1)
            QTimer.singleShot(250, capture_compact)

        def capture_compact():
            root = Path(__file__).parent
            assert window.size().width() == 1280
            success = window.grab().save(str(root / "C-refined-1280.png"))
            print("compact", window.size(), flush=True)
            app.exit(0 if success else 1)

        QTimer.singleShot(250, verify_and_capture)
    sys.exit(app.exec())
