"""Explorer and sine analysis workspaces."""

from math import log10

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFileDialog, QFrame, QHBoxLayout, QSizePolicy, QSlider, QVBoxLayout, QWidget,
)

from application.analysis_cache import AnalysisCache
from application.models import SineConfig
from application.sine_views import capture_sine, marker_indices, sine_detail
from application.workers import TaskRunner
from services.export import sine_csv
from ui import theme
from ui.motion import AnimatedTabs, CursorSwitch, pulse
from ui.spectral_plot import SpectralViewport
from ui.widgets import button, db, label, legend, number, panel, plot, presets, scroll, trace


class SinePage(QWidget):
    def __init__(self, explorer=False):
        super().__init__()
        self.explorer = explorer
        self.result = None
        self.stale = False
        self.sample = 0
        self.runner = TaskRunner(self)
        self.details = AnalysisCache(self)
        self.exporter = TaskRunner(self)
        self.runner.finished.connect(self.show_result)
        self.details.ready.connect(self.show_detail)
        self.exporter.finished.connect(self.export_done)
        self.cache = self.details
        self.rendered = set()
        self.pending_config = None
        self.fields = []
        self.timer = QTimer(self, interval=180)
        self.timer.timeout.connect(self.advance)
        self.debounce = QTimer(self, singleShot=True, interval=110)
        self.debounce.timeout.connect(self.run)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(26, 19, 26, 20)
        outer.setSpacing(12)
        title = "Khám phá jitter" if explorer else "Phân tích sin"
        heading = label(title, "title")
        self.setProperty("pageTitle", heading)
        outer.addWidget(heading)
        outer.addWidget(label("Quan sát thời điểm lấy mẫu dịch chuyển trên đường sin."
                              if explorer else "Đối chiếu mẫu, sai số và SNR của tín hiệu sin.", "muted"))
        body = QHBoxLayout()
        body.setSpacing(14)
        outer.addLayout(body, 1)
        controls, self.controls = panel(13)
        controls.setObjectName("configuration")
        if not explorer:
            self.controls.setSpacing(6)
        rail = scroll(controls)
        rail.setFixedWidth(235 if explorer else 302)
        if explorer:
            body.addWidget(rail)
        else:
            self.controls.addWidget(label("Kết quả mô phỏng", "section"))
            self.snr_value = label("—", "metricHero")
            self.controls.addWidget(self.snr_value)
            self.controls.addWidget(label("SNR mô phỏng · dB", "muted"))
            self.sine_metrics = [label("—", "metric") for _ in range(3)]
            for caption, value in zip(("RMS sai số", "SNR xấp xỉ", "σₜ đo được"), self.sine_metrics):
                row = QHBoxLayout()
                row.addWidget(label(caption, "muted"), 1)
                row.addWidget(value)
                self.controls.addLayout(row)
            rule = QFrame()
            rule.setObjectName("rule")
            rule.setFixedHeight(1)
            self.controls.addWidget(rule)
        self.controls.addWidget(label("Thông số" if explorer else "Cấu hình lấy mẫu", "section"))
        self.frequency = self.field("Tần số tín hiệu f₀", 1, 95_999, 1000, 0, " Hz")
        self.fs = self.field("Tần số lấy mẫu Fₛ", 100, 192_000, 48_000, 0, " Hz")
        self.sigma = self.field("Độ lệch chuẩn σₜ", 0, 100_000, 10, 4, " µs")
        sigma_preset = presets(self.sigma, compact=not explorer)
        if not explorer:
            sigma_preset.setSizeAdjustPolicy(sigma_preset.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            sigma_preset.setMinimumContentsLength(8)
        if explorer:
            self.controls.addWidget(sigma_preset)
        self.amplitude = self.field("Biên độ", 0, 10, 1, 3) if not explorer else None
        self.duration = self.field("Thời lượng", .001, 60, 1, 3, " s") if not explorer else None
        self.phase = self.field("Pha ban đầu", -6.29, 6.29, 0, 3, " rad") if not explorer else None
        self.seed = self.field("Seed", 0, 2147483647, 42)
        regenerate = button("Seed mới", self.regenerate)
        if explorer:
            self.controls.addWidget(regenerate)
        else:
            for first, second in zip(self.fields[::2], [*self.fields[1::2], ("Mức jitter", sigma_preset)]):
                row = QHBoxLayout()
                row.setSpacing(8)
                for caption, control in (first, second):
                    column = QVBoxLayout()
                    column.setSpacing(4)
                    column.addWidget(label(caption, "muted"))
                    column.addWidget(control)
                    row.addLayout(column, 1)
                self.controls.addLayout(row)
            self.apply = button("Mô phỏng", self.run, True)
            row = QHBoxLayout()
            row.addWidget(regenerate, 1)
            row.addWidget(self.apply, 1)
            self.controls.addLayout(row)
        self.controls.addStretch()

        workspace = QVBoxLayout()
        workspace.setSpacing(8)
        body.addLayout(workspace, 1)
        if not explorer:
            rule = QFrame()
            rule.setObjectName("rule")
            rule.setFixedWidth(1)
            body.addWidget(rule)
            body.addWidget(rail)
        if explorer:
            self.capture = plot("Thời gian", "Biên độ", "ms")
            workspace.addWidget(self.capture, 3)
            self.lower = plot("Chỉ số mẫu", "Δt", None, "µs")
            self.error = plot("Chỉ số mẫu", "Sai số")
            self.error.setXLink(self.lower)
            secondary = QHBoxLayout()
            secondary.addWidget(self.lower, 1)
            secondary.addWidget(self.error, 1)
            workspace.addLayout(secondary, 2)
            actions = QHBoxLayout()
            self.play_button = button("Bắt đầu", self.toggle_animation, True)
            for widget in (self.play_button, button("Bước", self.advance),
                           button("Đặt lại mẫu", self.reset_sample), button("Đặt lại zoom", self.reset_zoom)):
                actions.addWidget(widget)
            self.motion = label("Minh họa chậm · chọn Bước để tắt chuyển động liên tục", "muted", True)
            actions.addStretch()
            workspace.addLayout(actions)
            workspace.addWidget(self.motion)
            self.sample_info = label("", "muted", True)
            workspace.addWidget(self.sample_info)
            self.capture.scene().sigMouseClicked.connect(self.pick_sample)
        else:
            self.tabs = AnimatedTabs()
            workspace.addWidget(self.tabs, 1)
            definitions = (
                ("Lấy mẫu", "Thời gian", "Biên độ", "ms", None),
                ("Dạng sóng", "Thời gian danh định", "Biên độ", "ms", None),
                ("Sai số", "Thời gian danh định", "Biên độ", "ms", None),
                ("Phổ", "Tần số", "Biên độ", "Hz", "dBFS"),
                ("Quét SNR", "σₜ (s) · log₁₀", "SNR", None, "dB"),
                ("Phân bố", "Δt", "Số mẫu", "µs", None),
            )
            for name, x, y, ux, uy in definitions:
                graph = plot(x, y, ux, uy)
                if self.tabs.count() < 3:
                    graph.getAxis("left").setWidth(64)
                self.tabs.addTab(graph, name)
                graph.scene().sigMouseMoved.connect(lambda pos, g=graph: self.read_cursor(g, pos))
            self.tabs.setCurrentIndex(1)
            self.tabs.currentChanged.connect(self.tab_changed)
            self.residual_heading = label("Sai số theo mẫu", "section")
            workspace.addWidget(self.residual_heading)
            self.residual = plot("Thời gian danh định", "Sai số", "ms")
            self.residual.getAxis("left").setWidth(64)
            self.residual.setMaximumHeight(160)
            self.residual.scene().sigMouseMoved.connect(lambda pos: self.read_cursor(self.residual, pos))
            self.syncing_time = False
            for graph in (self.tabs.widget(1), self.tabs.widget(2), self.residual):
                graph.getViewBox().sigXRangeChanged.connect(
                    lambda _box, bounds, source=graph: self.sync_time_range(source, bounds))
            workspace.addWidget(self.residual)
            self.cursor_mode = CursorSwitch()
            actions = QHBoxLayout()
            actions.addWidget(self.cursor_mode)
            self.cursor_mode.toggled.connect(self.toggle_cursor)
            actions.addWidget(button("Đặt lại zoom", self.reset_zoom))
            actions.addWidget(button("Xuất CSV", self.export_csv))
            actions.addWidget(button("Xuất PNG", self.export_png))
            self.cursor = label("", "muted", True)
            self.cursor.setMinimumHeight(20)
            workspace.addWidget(self.cursor)
            actions.addStretch()
            workspace.addLayout(actions)
        self.metrics = label("", "metric", True)
        self.status = label("", "warning", True)
        self.status.setToolTip("Jitter tác động mạnh nhất tại các vị trí có độ dốc lớn.")
        if explorer:
            workspace.addWidget(self.metrics)
        workspace.addWidget(self.status)

    def field(self, title, low, high, initial, decimals=0, suffix=""):
        caption = label(title, "muted")
        control = number(title, low, high, initial, decimals, suffix)
        if self.explorer:
            self.controls.addWidget(caption)
            self.controls.addWidget(control)
        else:
            control.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            self.fields.append((title, control))
        control.valueChanged.connect(self.changed)
        if self.explorer and title != "Seed":
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setAccessibleName(title)
            slider.setRange(0, 100)
            if suffix == " µs":
                to_slider = lambda x: 0 if x == 0 else round(1 + 99 * (log10(max(x, .0001)) + 4) / 9)
                from_slider = lambda x: 0 if x == 0 else 10 ** (-4 + (x - 1) * 9 / 99)
            else:
                to_slider = lambda x: round(100 * (log10(x) - log10(low)) / (log10(high) - log10(low)))
                from_slider = lambda x: low * (high / low) ** (x / 100)
            slider.setValue(to_slider(initial))
            slider.sliderMoved.connect(lambda value: control.setValue(from_slider(value)))
            slider.actionTriggered.connect(lambda _action: control.setValue(from_slider(slider.sliderPosition()))
                                           if not slider.isSliderDown() else None)
            control.valueChanged.connect(lambda x: slider.setValue(to_slider(x)))
            self.controls.addWidget(slider)
        return control

    def changed(self):
        if hasattr(self, "status"):
            self.stale = True
            self.runner.cancel()
            self.pending_config = None
            self.pause_animation()
            self.status.setText("Thông số đã đổi · đang chờ cập nhật." if self.explorer
                                else "Thông số đã đổi · bấm Mô phỏng để cập nhật.")
            if self.explorer:
                self.debounce.start()

    def regenerate(self):
        import secrets
        self.seed.setValue(secrets.randbelow(2147483648))
        if not self.explorer:
            self.run()

    def run(self):
        frequency = self.frequency.value()
        config = SineConfig(
            frequency_hz=frequency, sample_rate_hz=self.fs.value(),
            duration_s=self.duration.value() if self.duration else max(.03, 2 / frequency),
            sigma_s=self.sigma.value() * 1e-6, amplitude=self.amplitude.value() if self.amplitude else 1,
            phase_rad=self.phase.value() if self.phase else 0, seed=int(self.seed.value()),
        )
        if config == self.pending_config or (self.result is not None and config == self.result.config):
            if self.result is not None and config == self.result.config:
                self.stale = False
                self.status.setText(self.warnings)
            return
        self.pending_config = config
        self.pause_animation()
        self.status.setText("Đang mô phỏng…")
        self.runner.start(lambda check: capture_sine(config, 2 if self.explorer else 5))

    def show_result(self, payload, error):
        self.pending_config = None
        if error:
            self.status.setText(error)
            return
        self.result, self.count, self.ref_t, self.ref = payload
        self.stale = False
        self.cache.clear()
        self.rendered.clear()
        if not self.explorer:
            for index in range(self.tabs.count()):
                self.tabs.widget(index).clear()
            if hasattr(self, "spectrum"):
                self.spectrum.series = ()
        self.sample = 0
        r = self.result
        theory = db(r.theoretical_snr_db) if r.theory_valid else "N/A"
        if self.explorer:
            metrics = f"Tₛ {(1e6/r.sample_rate_hz):.2f} µs  ·  σₜ/Tₛ {r.sigma_over_sample_period:.1%}"
        else:
            metrics = f"≈ {theory}  ·  σ đo {r.measured_sigma_s * 1e6:.2f} µs"
        self.metrics.setText(f"SNR {db(r.snr_db)}  ·  RMS {r.error_rms:.3g}  ·  {metrics}")
        if not self.explorer:
            self.snr_value.setText(db(r.snr_db).removesuffix(" dB"))
            for widget, value in zip(self.sine_metrics, (f"{r.error_rms:.4g}", theory, f"{r.measured_sigma_s*1e6:.2f} µs")):
                widget.setText(value)
            pulse(self.snr_value)
            self.residual.clear()
            trace(self.residual, r.t_ideal*1e3, r.error, theme.ERROR, dense=True)
            self.residual.setXRange(0, r.t_ideal[self.count-1]*1e3, padding=.02)
        self.metrics.setToolTip(f"≈ SNR lý thuyết. Trung bình Δt = {r.measured_mean_s * 1e6:.4f} µs")
        self.warnings = "  ".join(r.warnings)
        self.status.setText(self.warnings)
        if self.explorer:
            self.draw_capture(self.capture)
            n = np.arange(self.count)
            for graph, values, color in ((self.lower, r.delta_t[:self.count] * 1e6, theme.JITTERED),
                                          (self.error, r.error[:self.count], theme.ERROR)):
                graph.clear()
                curve = trace(graph, n, values, color)
                curve.setDownsampling(auto=True, method="peak")
                curve.setClipToView(True)
                graph.addLine(y=0, pen=theme.GRID)
            self.update_sample()
        else:
            self.tab_changed()

    def draw_capture(self, graph):
        r, n = self.result, self.count
        indices = marker_indices(n)
        graph.clear()
        legend(graph)
        trace(graph, self.ref_t * 1e3, self.ref, theme.REFERENCE, "Sin liên tục")
        trace(graph, r.t_ideal[indices] * 1e3, r.ideal[indices], theme.IDEAL,
              "Mẫu danh định", marker="o", line=False)
        trace(graph, r.t_jittered[indices] * 1e3, r.jittered[indices], theme.JITTERED,
              "Mẫu thực", marker="t", line=False)
        graph.enableAutoRange()
        if self.explorer:
            self.displacement = trace(graph, [], [], theme.ERROR, dashed=True)
            self.selected = trace(graph, [], [], theme.JITTERED, marker="t", line=False)
            self.arrow = pg.ArrowItem(headLen=10, brush=theme.ERROR, pen=None)
            graph.addItem(self.arrow, ignoreBounds=True)
            self.update_sample()

    def update_sample(self):
        if self.result is None:
            return
        r, n = self.result, self.sample
        self.sample_info.setText(f"Mẫu {n}    t = {r.t_ideal[n]*1e3:.4f} ms    "
                                 f"tⱼ = {r.t_jittered[n]*1e3:.4f} ms    Δt = {r.delta_t[n]*1e6:+.3f} µs")
        self.displacement.setData(np.array([r.t_ideal[n], r.t_jittered[n]]) * 1e3, [r.ideal[n]] * 2)
        self.selected.setData([r.t_jittered[n]*1e3], [r.jittered[n]])
        self.arrow.setPos(r.t_jittered[n]*1e3, r.ideal[n])
        self.arrow.setStyle(angle=180 if r.delta_t[n] > 0 else 0)
        self.arrow.setVisible(bool(r.delta_t[n] != 0))
        for graph in (self.lower, self.error):
            if getattr(graph, "sample_line", None) not in graph.getPlotItem().items:
                graph.sample_line = graph.addLine(x=n, pen=theme.REFERENCE)
            graph.sample_line.setValue(n)

    def pick_sample(self, event):
        if self.result is not None and self.capture.sceneBoundingRect().contains(event.scenePos()):
            x = self.capture.getViewBox().mapSceneToView(event.scenePos()).x()
            self.sample = min(self.count-1, max(0, round(x * self.result.sample_rate_hz / 1e3)))
            self.update_sample()

    def advance(self):
        if self.result is not None:
            self.sample = (self.sample + 1) % self.count
            self.update_sample()

    def reset_sample(self):
        self.pause_animation()
        self.sample = 0
        self.update_sample()

    def pause_animation(self):
        self.timer.stop()
        if self.explorer:
            self.play_button.setText("Bắt đầu")

    def toggle_animation(self):
        if self.timer.isActive():
            self.pause_animation()
        elif self.result is not None:
            self.timer.start()
            self.play_button.setText("Tạm dừng")

    def reset_zoom(self):
        if not self.explorer and self.tabs.currentIndex() == 3 and hasattr(self, "spectrum"):
            if self.spectrum.series:
                self.spectrum.display(self.spectrum.series)
            return
        for graph in (self.capture, self.lower, self.error) if self.explorer else (self.tabs.currentWidget(),):
            graph.enableAutoRange()

    def toggle_cursor(self, enabled):
        if not enabled:
            self.cursor.clear()
            for graph in [self.residual, *(self.tabs.widget(i) for i in range(self.tabs.count()))]:
                if hasattr(graph, "crosshair"):
                    graph.crosshair.hide()
                if hasattr(graph, "delta_note"):
                    graph.delta_note.hide()

    def read_cursor(self, graph, pos):
        if self.result is None or not self.cursor_mode.isChecked():
            return
        current = self.tabs.currentWidget()
        if graph not in (current, self.residual) or not graph.getViewBox().sceneBoundingRect().contains(pos):
            if hasattr(graph, "delta_note"):
                graph.delta_note.hide()
            return
        point = graph.getViewBox().mapSceneToView(pos)
        if self.tabs.currentIndex() <= 2 or graph is self.residual:
            r = self.result
            sample = min(len(r.t_ideal)-1, max(0, round(point.x()*r.sample_rate_hz/1000)))
            t, tj, delta = r.t_ideal[sample]*1e3, r.t_jittered[sample]*1e3, r.delta_t[sample]*1e6
            self.cursor.setText(f"Mẫu {sample}  ·  Δt {delta:+.2f} µs  ·  e {r.error[sample]:+.4f}")
            if self.tabs.currentIndex() <= 2:
                self.set_crosshair(current, tj if self.tabs.currentIndex() == 0 else t)
            self.set_crosshair(self.residual, t)
            if graph is current:
                if getattr(graph, "delta_note", None) not in graph.getPlotItem().items:
                    graph.delta_note = pg.TextItem(color=theme.AXIS, fill="#FBF8EF", border=theme.GRID)
                    graph.addItem(graph.delta_note, ignoreBounds=True)
                (left, right), (_, top) = graph.getViewBox().viewRange()
                graph.delta_note.setText(f"  Δt {delta:+.2f} µs  ")
                graph.delta_note.setAnchor((int(point.x() > (left+right)/2), 0))
                graph.delta_note.setPos(point.x(), top)
                graph.delta_note.show()
        else:
            self.cursor.setText(f"x {point.x():.4g}   y {point.y():.4g}")
            self.set_crosshair(graph, point.x())

    @staticmethod
    def set_crosshair(graph, x):
        if getattr(graph, "crosshair", None) not in graph.getPlotItem().items:
            graph.crosshair = pg.InfiniteLine(angle=90, pen=theme.REFERENCE)
            graph.addItem(graph.crosshair, ignoreBounds=True)
        graph.crosshair.setValue(x)
        graph.crosshair.show()

    def sync_time_range(self, source, bounds):
        current = self.tabs.currentWidget()
        if self.syncing_time or self.tabs.currentIndex() not in (1, 2) or source not in (current, self.residual):
            return
        destination = current if source is self.residual else self.residual
        self.syncing_time = True
        try:
            destination.setXRange(*bounds, padding=0)
        finally:
            self.syncing_time = False

    def tab_changed(self):
        waveform = self.tabs.currentIndex() == 1
        self.residual_heading.setVisible(waveform)
        self.residual.setVisible(waveform)
        if self.result is None:
            return
        graph, index = self.tabs.currentWidget(), self.tabs.currentIndex()
        self.status.setText("Thông số đã đổi · biểu đồ của lần chạy trước." if self.stale else self.warnings)
        if self.cursor_mode.isChecked() and index <= 2:
            sample = min(71, self.count - 1)
            r = self.result
            self.set_crosshair(graph, (r.t_jittered[sample] if index == 0 else r.t_ideal[sample])*1e3)
            self.set_crosshair(self.residual, r.t_ideal[sample]*1e3)
            self.cursor.setText(f"Mẫu {sample}  ·  Δt {r.delta_t[sample]*1e6:+.2f} µs")
        if index in self.rendered:
            if index in (1, 2):
                self.sync_time_range(graph, graph.viewRange()[0])
            return
        if index < 3:
            self.rendered.add(index)
        if index == 0:
            self.draw_capture(graph)
            if self.cursor_mode.isChecked():
                self.set_crosshair(graph, self.result.t_jittered[sample]*1e3)
        elif index <= 2:
            r = self.result
            x = r.t_ideal * 1e3
            legend(graph)
            if index == 1:
                trace(graph, x, r.ideal, theme.IDEAL, "Lý tưởng")
                trace(graph, x, r.jittered, theme.JITTERED, "Sau jitter", dashed=True)
            else:
                trace(graph, x, r.error, theme.ERROR, "Sai số")
            for curve in graph.listDataItems():
                curve.setDownsampling(auto=True, method="peak")
                curve.setClipToView(True)
            graph.setXRange(x[0], x[self.count - 1], padding=.02)
            graph.enableAutoRange(axis="y")
            if index == 1:
                graph.hideAxis("bottom")
            self.sync_time_range(graph, graph.viewRange()[0])
        else:
            kind = self.tabs.tabText(index)
            if kind in self.cache:
                self.show_detail(kind, self.cache.get(kind), "")
            else:
                self.status.setText("Đang tính dữ liệu biểu đồ…")
                result = self.result
                self.details.request(kind, lambda check: sine_detail(result, kind, check))

    def show_detail(self, kind, data, error):
        index = self.tabs.currentIndex()
        if kind != self.tabs.tabText(index):
            return
        if error:
            self.status.setText(error)
            return
        self.rendered.add(index)
        graph = self.tabs.currentWidget()
        if kind == "Phổ":
            legend(graph)
            series = []
            for (x, y), color, name in zip(data, (theme.IDEAL, theme.JITTERED, theme.ERROR),
                                            ("Lý tưởng", "Sau jitter", "Sai số"), strict=True):
                curve = pg.PlotDataItem(name=name, pen=pg.mkPen(color, width=1),
                                        antialias=False, connect="finite")
                graph.addItem(curve)
                series.append((x, y, curve))
            if not hasattr(self, "spectrum"):
                self.spectrum = SpectralViewport(graph)
            self.spectrum.display(series)
        elif kind == "Quét SNR":
            legend(graph)
            positive = data["positive_sigma"]
            x = np.log10(data["sigma_values"][positive])
            trace(graph, x, data["snr_simulated"][positive], theme.IDEAL, "Mô phỏng", marker="o")
            theo = np.where(data["theory_valid"], data["snr_theoretical"], np.nan)
            trace(graph, x, theo[positive], theme.THEORY, "Xấp xỉ hợp lệ", dashed=True)
            if self.result.config.sigma_s > 0:
                graph.addLine(x=log10(self.result.config.sigma_s), pen=theme.JITTERED)
        else:
            x, y = data
            graph.addItem(pg.BarGraphItem(x=x, height=y, width=(x[1]-x[0])*.92, brush=theme.IDEAL))
        if kind != "Phổ":
            graph.enableAutoRange()
        if self.stale:
            self.status.setText("Thông số đã đổi · biểu đồ của lần chạy trước.")
        else:
            self.status.setText(self.warnings or ("σₜ = 0 hiển thị riêng trong chỉ số SNR."
                                                 if kind == "Quét SNR" else ""))

    def export_csv(self):
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Xuất dữ liệu sin", "sampling.csv", "CSV (*.csv)")
        if path:
            result = self.result
            self.exporter.start(lambda check: sine_csv(path, result, check))

    def export_done(self, _payload, error):
        self.status.setText(error or "Đã lưu CSV.")

    def export_png(self):
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Xuất biểu đồ", "sampling.png", "PNG (*.png)")
        if path:
            saved = self.tabs.currentWidget().grab().save(path)
            self.status.setText("Đã lưu PNG." if saved else "Không lưu được PNG.")
