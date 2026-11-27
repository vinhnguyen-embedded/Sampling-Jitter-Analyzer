"""Independent Qt design exploration. Run with A, B or C."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QApplication, QComboBox, QDoubleSpinBox, QFrame, QFileDialog,
    QHBoxLayout, QLabel, QPushButton, QTabBar, QVBoxLayout, QWidget)

from application.models import SineConfig
from application.sine_views import capture_sine, sine_detail, marker_indices
from services.export import sine_csv

PALETTES = {
    "A": ("#222222", "#292929", "#3c3c3c", "#eae8e2", "#aeaca8", "#d8b47d"),
    "B": ("#252422", "#2c2b28", "#44423e", "#f2ede3", "#b8b2a6", "#dfb87c"),
    "C": ("#232424", "#2a2b2b", "#414343", "#eeefeb", "#b1b6b2", "#a6bcab"),
}
BLUE, AMBER, CORAL, SAGE = "#86adc5", "#dfb87c", "#e49283", "#a6bcab"
VIEWS = ("Lấy mẫu", "Dạng sóng", "Sai số", "Phổ", "Quét SNR", "Phân bố")
PARAMS = (
    ("Tần số f₀", 1000, 1, 23999, 0, " Hz"), ("Lấy mẫu Fₛ", 48000, 100, 96000, 0, " Hz"),
    ("Jitter σₜ", 10, 0, 1000, 2, " µs"), ("Biên độ", 1, 0, 10, 2, ""),
    ("Thời lượng", 1, .01, 2, 2, " s"), ("Pha đầu", 0, -6.3, 6.3, 2, " rad"),
    ("Seed", 42, 0, 9999999, 0, ""),
)


def layout(parent=None, horizontal=False, gap=12):
    box = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    box.setContentsMargins(0, 0, 0, 0)
    box.setSpacing(gap)
    return box


def label(text, size=14, tone="primary", family="Segoe UI", weight=400):
    item = QLabel(text)
    font = QFont(family)
    font.setPixelSize(size)
    font.setWeight(QFont.Weight(weight))
    item.setFont(font)
    item.setProperty("tone", tone)
    return item


def divider(vertical=False):
    rule = QFrame()
    rule.setProperty("rule", True)
    if vertical:
        rule.setFixedWidth(1)
    else:
        rule.setFixedHeight(1)
    return rule


def button(text, callback, primary=False):
    item = QPushButton(text)
    item.setProperty("primary", primary)
    item.clicked.connect(callback)
    return item


def decibel(value):
    if np.isnan(value):
        return "N/A"
    if np.isposinf(value):
        return "+∞"
    return f"{value:.2f}"


class Preview(QWidget):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.base, self.surface, self.border, self.ink, self.muted, self.accent = PALETTES[kind]
        self.setWindowTitle(f"Sampling Jitter Analyzer · Prototype {kind}")
        self.resize(1440, 900)
        self.setStyleSheet(f"""
            QWidget {{background:{self.base};color:{self.ink};}}
            QLabel[tone="quiet"] {{color:{self.muted};}}
            QLabel[tone="accent"] {{color:{self.accent};}}
            QFrame[rule="true"] {{background:{self.border};}}
            QPushButton, QComboBox, QDoubleSpinBox {{border:1px solid {self.border};border-radius:5px;
                background:{self.surface};min-height:32px;padding:0 8px;font-size:13px;}}
            QPushButton:hover {{border-color:{self.muted};}}
            QPushButton[primary="true"] {{background:{self.ink};color:{self.base};font-weight:600;}}
            QPushButton:focus, QComboBox:focus, QDoubleSpinBox:focus {{border-color:{self.accent};}}
            QTabBar::tab {{color:{self.muted};font-size:14px;padding:8px 16px;
                border-bottom:2px solid transparent;}}
            QTabBar::tab:selected {{color:{self.ink};border-bottom-color:{self.ink};}}
        """)
        root = layout(self, gap=12)
        root.setContentsMargins(32, 20, 32, 20)
        nav = layout(horizontal=True, gap=24)
        nav.addWidget(label("Sampling Jitter Analyzer", 16, weight=600))
        nav.addStretch()
        nav.addWidget(label("Phân tích sin", 14))
        nav.addWidget(label("HCMUT  /  Nhóm 06", 13, "quiet"))
        root.addLayout(nav)
        root.addWidget(divider())

        self.values = []
        self.fields = []
        for name, value, low, high, decimals, suffix in PARAMS:
            field = QWidget()
            stack = layout(field, gap=4)
            stack.addWidget(label(name, 13, "quiet"))
            edit = QDoubleSpinBox()
            edit.setAccessibleName(name)
            edit.setDecimals(decimals)
            edit.setRange(low, high)
            edit.setValue(value)
            edit.setSuffix(suffix)
            stack.addWidget(edit)
            self.fields.append(field)
            self.values.append(edit)
        self.preset = QComboBox()
        self.preset.setAccessibleName("Mức jitter đặt sẵn")
        for text, value in (("Mức đặt sẵn", None), ("Không jitter", 0), ("10 ns", .01),
                            ("100 ns", .1), ("1 µs", 1), ("10 µs", 10), ("100 µs", 100)):
            self.preset.addItem(text, value)
        self.preset.activated.connect(self.choose_preset)
        self.tabs = QTabBar()
        self.tabs.setExpanding(False)
        for view in VIEWS:
            self.tabs.addTab(view)
        self.tabs.setCurrentIndex(1 if kind == "C" else 0)
        self.tabs.currentChanged.connect(self.draw)
        self.graph = self.plot()
        self.residual = self.plot()
        self.residual.setVisible(kind == "C")
        self.status = label("", 13, "quiet")
        self.status.setWordWrap(True)
        self.key = label("", 14, "quiet")
        self.key.setTextFormat(Qt.TextFormat.RichText)
        self.plot_title = label("", 19, weight=500)
        self.plot_note = label("", 13, "quiet")
        self.metrics = [label("", size, tone, "Cascadia Mono") for size, tone in
                        ((40, "primary"), (19, "primary"), (19, "primary"), (19, "primary"))]
        if kind == "A":
            self.concept_a(root)
        elif kind == "B":
            self.concept_b(root)
        else:
            self.concept_c(root)
        root.addWidget(divider())
        footer = layout(horizontal=True, gap=8)
        footer.addWidget(self.status, 1)
        footer.addWidget(button("Đặt lại zoom", self.reset_zoom))
        footer.addWidget(button("Xuất CSV", lambda: self.export(True)))
        footer.addWidget(button("Xuất PNG", lambda: self.export(False)))
        root.addLayout(footer)
        self.run()

    def title(self, title, subtitle, size, family="Segoe UI"):
        box = layout(gap=4)
        box.addWidget(label(title, size, family=family, weight=500))
        box.addWidget(label(subtitle, 14, "quiet"))
        return box

    def plot(self):
        graph = pg.PlotWidget(background=self.surface)
        graph.setMinimumHeight(80)
        graph.showGrid(x=True, y=True, alpha=.16)
        graph.hideButtons()
        for name in ("left", "bottom"):
            axis = graph.getAxis(name)
            axis.setPen(self.border)
            axis.setTextPen(self.muted)
            axis.setTickFont(QFont("Cascadia Mono", 9))
            axis.enableAutoSIPrefix(False)
        return graph

    def chart_header(self):
        row = layout(horizontal=True, gap=12)
        row.addWidget(self.plot_title)
        row.addStretch()
        row.addWidget(self.key)
        return row

    def metrics_row(self, parent):
        row = layout(horizontal=True, gap=28)
        for i, caption in enumerate(("SNR mô phỏng", "RMS sai số", "SNR xấp xỉ", "σₜ đo được")):
            column = layout(gap=4)
            column.addWidget(label(caption, 13, "quiet"))
            column.addWidget(self.metrics[i])
            row.addLayout(column)
        row.addStretch()
        parent.addLayout(row)

    def concept_a(self, root):
        root.addLayout(self.title("Phân tích sin", "Đối chiếu mẫu danh định và mẫu thực trên cùng đường sin", 38))
        body = layout(horizontal=True, gap=24)
        rail_widget = QWidget()
        rail_widget.setFixedWidth(224)
        rail = layout(rail_widget, gap=8)
        rail.addWidget(label("Tín hiệu và lấy mẫu", 17, weight=600))
        for field in self.fields[:3]:
            rail.addWidget(field)
        rail.addWidget(self.preset)
        rail.addSpacing(8)
        rail.addWidget(divider())
        for i in (3, 4, 5, 6):
            rail.addWidget(self.fields[i])
        rail.addLayout(self.actions())
        rail.addStretch()
        body.addWidget(rail_widget)
        body.addWidget(divider(True))
        chart = layout(gap=8)
        chart.addWidget(self.tabs)
        chart.addLayout(self.chart_header())
        chart.addWidget(self.graph, 1)
        chart.addWidget(self.plot_note)
        chart.addWidget(divider())
        self.metrics_row(chart)
        body.addLayout(chart, 1)
        root.addLayout(body, 1)

    def concept_b(self, root):
        hero = layout(horizontal=True, gap=24)
        hero.addLayout(self.title("Phân tích sin", "Ảnh hưởng của jitter lên thời điểm và biên độ của từng mẫu", 54, "Georgia"))
        hero.addStretch()
        metric = layout(gap=4)
        metric.addWidget(label("SNR mô phỏng", 14, "quiet"))
        metric.addWidget(self.metrics[0])
        hero.addLayout(metric)
        root.addLayout(hero)
        root.addWidget(divider())
        strip = layout(horizontal=True, gap=12)
        for field in self.fields:
            strip.addWidget(field, 1)
        tail = layout(gap=4)
        tail.addWidget(label("Mức jitter", 13, "quiet"))
        tail.addWidget(self.preset)
        strip.addLayout(tail)
        strip.addLayout(self.actions())
        root.addLayout(strip)
        root.addWidget(self.tabs)
        root.addLayout(self.chart_header())
        root.addWidget(self.graph, 1)
        root.addWidget(self.plot_note)
        ledger = layout(horizontal=True, gap=32)
        for item, caption in zip(self.metrics[1:], ("RMS sai số", "SNR xấp xỉ", "σₜ đo được")):
            ledger.addWidget(label(caption, 13, "quiet"))
            ledger.addWidget(item)
        ledger.addStretch()
        root.addLayout(ledger)

    def concept_c(self, root):
        root.addLayout(self.title("Phân tích sin", "So sánh đầu ra số và sai số trên cùng lưới thời gian danh định", 34, "Segoe UI"))
        body = layout(horizontal=True, gap=24)
        chart = layout(gap=8)
        chart.addWidget(self.tabs)
        chart.addLayout(self.chart_header())
        chart.addWidget(self.graph, 3)
        chart.addWidget(label("Sai số theo mẫu", 15, weight=600))
        chart.addWidget(self.residual, 1)
        chart.addWidget(self.plot_note)
        body.addLayout(chart, 1)
        body.addWidget(divider(True))
        rail_widget = QWidget()
        rail_widget.setFixedWidth(272)
        rail = layout(rail_widget, gap=8)
        rail.addWidget(label("Kết quả mô phỏng", 16, weight=600))
        rail.addWidget(self.metrics[0])
        rail.addWidget(label("SNR mô phỏng · dB", 13, "quiet"))
        for item, name in zip(self.metrics[1:], ("RMS sai số", "SNR xấp xỉ", "σₜ đo được")):
            row = layout(horizontal=True, gap=8)
            row.addWidget(label(name, 13, "quiet"), 1)
            row.addWidget(item)
            rail.addLayout(row)
        rail.addWidget(divider())
        rail.addWidget(label("Cấu hình lấy mẫu", 16, weight=600))
        for i in (0, 2, 4, 6):
            row = layout(horizontal=True, gap=8)
            row.addWidget(self.fields[i], 1)
            if i+1 < len(self.fields):
                row.addWidget(self.fields[i+1], 1)
            else:
                options = layout(gap=4)
                options.addWidget(label("Mức jitter", 13, "quiet"))
                options.addWidget(self.preset)
                row.addLayout(options, 1)
            rail.addLayout(row)
        rail.addLayout(self.actions())
        rail.addStretch()
        body.addWidget(rail_widget)
        root.addLayout(body, 1)

    def actions(self):
        box = layout(horizontal=True, gap=4)
        box.addWidget(button("Seed mới", self.new_seed))
        box.addWidget(button("Mô phỏng", self.run, True))
        return box

    def choose_preset(self, index):
        value = self.preset.itemData(index)
        if value is not None:
            self.values[2].setValue(value)

    def new_seed(self):
        import secrets
        self.values[-1].setValue(secrets.randbelow(10_000_000))
        self.run()

    def run(self):
        f, fs, sigma, amplitude, duration, phase, seed = [x.value() for x in self.values]
        try:
            self.result, self.count, self.ref_t, self.ref = capture_sine(
                SineConfig(f, fs, duration, sigma * 1e-6, amplitude, phase, int(seed)), 3)
        except ValueError as error:
            self.status.setText(str(error))
            return
        r = self.result
        texts = (f"{decibel(r.snr_db)} dB" if self.kind != "C" else decibel(r.snr_db),
                 f"{r.error_rms:.4f}", f"{decibel(r.theoretical_snr_db)} dB" if r.theory_valid else "N/A",
                 f"{r.measured_sigma_s*1e6:.2f} µs")
        for widget, text in zip(self.metrics, texts):
            widget.setText(text)
        warning = "  ·  ".join(r.warnings)
        self.status.setText(warning or f"{len(r.ideal):,} mẫu  ·  Seed {r.config.seed}")
        self.draw()

    def curve(self, graph, x, y, color, *, marker=None, dashed=False):
        kwargs = dict(pen=pg.mkPen(color, width=1.6,
                                   style=Qt.PenStyle.DashLine if dashed else Qt.PenStyle.SolidLine),
                      connect="finite")
        if marker:
            kwargs.update(pen=None, symbol=marker, symbolSize=7, symbolPen=None, symbolBrush=color)
        graph.plot(x, y, **kwargs)

    def legend(self, *items):
        self.key.setText("&nbsp;&nbsp;&nbsp;".join(f'<span style="color:{color}">{symbol}</span> {text}'
                                  for color, symbol, text in items))

    def draw(self, *_):
        r, n = self.result, self.count
        view = VIEWS[self.tabs.currentIndex()]
        g = self.graph
        g.clear()
        g.setLabel("left", "Biên độ")
        g.setLabel("bottom", "Thời gian danh định", units="ms")
        self.plot_title.setText(view)
        self.plot_note.setText(f"{n} mẫu trong khung xem · {len(r.ideal):,} mẫu dùng để tính chỉ số")
        t = r.t_ideal[:n] * 1e3
        idx = marker_indices(n)
        self.legend()
        if view == "Lấy mẫu":
            g.setLabel("bottom", "Thời gian lấy mẫu", units="ms")
            self.plot_title.setText("Thời điểm lấy mẫu")
            self.curve(g, self.ref_t*1e3, self.ref, self.muted)
            self.curve(g, t[idx], r.ideal[idx], BLUE, marker="o")
            self.curve(g, r.t_jittered[idx]*1e3, r.jittered[idx], AMBER, marker="t")
            self.legend((self.muted, "━", "Sin liên tục"), (BLUE, "●", "Danh định"), (AMBER, "▼", "Thực"))
            j = int(np.argmax(np.abs(r.delta_t[:n])))
            actual = r.t_jittered[j]*1e3
            g.plot([t[j], actual], [r.ideal[j], r.ideal[j]], pen=pg.mkPen(CORAL, width=2))
            arrow = pg.ArrowItem(angle=180 if actual > t[j] else 0, headLen=9, brush=CORAL, pen=None)
            arrow.setPos(actual, r.ideal[j])
            arrow.setVisible(bool(actual != t[j]))
            g.addItem(arrow, ignoreBounds=True)
            self.plot_note.setText(f"Mẫu {j}  ·  t = {t[j]:.4f} ms  ·  tⱼ = {actual:.4f} ms  ·  Δt = {r.delta_t[j]*1e6:+.2f} µs")
        elif view == "Dạng sóng":
            self.plot_title.setText("Đầu ra trên lưới danh định")
            self.curve(g, t[idx], r.ideal[idx], BLUE)
            self.curve(g, t[idx], r.jittered[idx], AMBER, dashed=True)
            self.legend((BLUE, "━", "Lý tưởng"), (AMBER, "┄", "Sau jitter"))
        elif view == "Sai số":
            self.curve(g, t[idx], r.error[idx], CORAL)
        else:
            data = sine_detail(r, view, lambda: None)
            self.plot_note.setText(f"{len(r.ideal):,} mẫu · Seed {r.config.seed}")
            if view == "Phổ":
                g.setLabel("bottom", "Tần số", units="Hz")
                g.setLabel("left", "Biên độ", units="dBFS")
                for (x, y), color in zip(data, (BLUE, AMBER, CORAL)):
                    self.curve(g, x, y, color)
                self.legend((BLUE, "━", "Lý tưởng"), (AMBER, "━", "Sau jitter"), (CORAL, "━", "Sai số"))
            elif view == "Quét SNR":
                positive = data["positive_sigma"]
                x = np.log10(data["sigma_values"][positive])
                theory = np.where(data["theory_valid"], data["snr_theoretical"], np.nan)
                g.setLabel("bottom", "log₁₀ σₜ (s)")
                g.setLabel("left", "SNR", units="dB")
                self.curve(g, x, data["snr_simulated"][positive], BLUE)
                self.curve(g, x, theory[positive], SAGE, dashed=True)
                self.legend((BLUE, "━", "Mô phỏng"), (SAGE, "┄", "Xấp xỉ hợp lệ"))
            else:
                x, y = data
                g.setLabel("bottom", "Δt", units="µs")
                g.setLabel("left", "Số mẫu")
                g.addItem(pg.BarGraphItem(x=x, height=y, width=(x[1]-x[0])*.9, brush=AMBER))
        if self.kind == "C":
            self.residual.clear()
            self.residual.setLabel("left", "Sai số")
            self.residual.setLabel("bottom", "Thời gian danh định", units="ms")
            self.curve(self.residual, t[idx], r.error[idx], CORAL)
            self.residual.setXLink(g if view in ("Dạng sóng", "Sai số") else None)
        self.reset_zoom()

    def reset_zoom(self):
        self.graph.enableAutoRange()
        self.residual.enableAutoRange()

    def export(self, csv):
        fmt = "CSV" if csv else "PNG"
        path, _ = QFileDialog.getSaveFileName(self, f"Xuất {fmt}", f"sin.{fmt.lower()}", f"{fmt} (*.{fmt.lower()})")
        if path:
            if csv:
                sine_csv(path, self.result, lambda: None)
            else:
                self.graph.grab().save(path)


if __name__ == "__main__":
    app = QApplication([])
    app.setFont(QFont("Segoe UI", 10))
    pg.setConfigOptions(antialias=True)
    if len(sys.argv) > 1 and sys.argv[1] == "capture":
        windows = [Preview(k) for k in "ABC"]
        def save_all():
            for window in windows:
                window.setFixedSize(1440, 900)
                window.show()
                app.processEvents()
                for index in range(len(VIEWS)):
                    window.tabs.setCurrentIndex(index)
                window.tabs.setCurrentIndex(1 if window.kind == "C" else 0)
                app.processEvents()
                assert window.values[0].lineEdit().width() > 30
                path = Path(__file__).with_name(f"{window.kind}.png")
                assert window.grab().save(str(path))
                print(window.kind, window.size(), app.platformName(), flush=True)
                window.hide()
            app.quit()
        QTimer.singleShot(0, save_all)
    else:
        window = Preview(sys.argv[1].upper() if len(sys.argv) > 1 else "A")
        window.show()
    sys.exit(app.exec())
