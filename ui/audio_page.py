"""WAV and analytic test listening workspace."""

from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QProgressBar, QSlider, QVBoxLayout, QWidget,
)

from application.analysis_cache import AnalysisCache
from application.audio_controller import (
    AudioConfig, audio_detail, audio_sweep, channel_samples, initial_selection,
    minmax_envelope, simulate_audio,
)
from application.workers import TaskRunner
from services.audio_io import write_float_wav
from services.audio_player import AudioPlayer, playback_buffers
from src.signal_generator import SOURCES
from src.spectrum import DB_FLOOR, decibels
from ui import theme
from ui.motion import AnimatedTabs, Presets
from ui.spectral_plot import SpectralViewport
from ui.widgets import button, db, label, legend, number, panel, plot, presets, scroll, trace


class AudioPage(QWidget):
    def __init__(self):
        super().__init__()
        self.result = None
        self.ready = False
        self.path = None
        self.player = AudioPlayer()
        self.runner = TaskRunner(self)
        self.details = AnalysisCache(self)
        self.exporter = TaskRunner(self)
        self.runner.finished.connect(self.loaded)
        self.details.ready.connect(self.detail_ready)
        self.exporter.finished.connect(self.export_done)
        self.cache = self.details
        self.rendered = {}
        self.pending_config = None
        self.timer = QTimer(self, interval=55)
        self.timer.timeout.connect(self.update_transport)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(26, 19, 26, 20)
        outer.setSpacing(12)
        heading = label("Phân tích âm thanh", "title")
        self.setProperty("pageTitle", heading)
        outer.addWidget(heading)
        outer.addWidget(label("Nghe A/B tại cùng vị trí và tách riêng sai số do jitter.", "muted"))
        body = QHBoxLayout()
        body.setSpacing(14)
        outer.addLayout(body, 1)
        rail, controls = panel(13)
        rail.setObjectName("configuration")
        sidebar = scroll(rail)
        sidebar.setFixedWidth(235)
        body.addWidget(sidebar)
        controls.addWidget(label("Nguồn âm", "section"))
        self.source = Presets()
        self.source.setAccessibleName("Nguồn âm")
        for key, name in SOURCES.items():
            self.source.addItem(name, key)
        self.source.setCurrentIndex(self.source.findData("tone5"))
        self.source.currentIndexChanged.connect(self.config_changed)
        controls.addWidget(self.source)
        controls.addWidget(button("Mở tệp WAV…", self.open_wav))
        controls.addWidget(label("Độ lệch chuẩn σₜ", "muted"))
        self.sigma = number("Độ lệch chuẩn jitter", 0, 100_000, 10, 4, " µs")
        self.sigma.valueChanged.connect(self.config_changed)
        controls.addWidget(self.sigma)
        controls.addWidget(presets(self.sigma))
        self.method = Presets()
        self.method.setAccessibleName("Nội suy WAV")
        self.method.addItem("WAV · Lanczos 32 tap", "lanczos")
        self.method.addItem("WAV · tuyến tính", "linear")
        self.method.currentIndexChanged.connect(self.config_changed)
        controls.addWidget(self.method)
        self.seed = number("Seed", 0, 2147483647, 42)
        controls.addWidget(label("Seed", "muted"))
        controls.addWidget(self.seed)
        self.seed.valueChanged.connect(self.config_changed)
        controls.addWidget(button("Mô phỏng", self.run, True))
        self.cancel_button = button("Hủy tính toán", self.cancel)
        self.cancel_button.setEnabled(False)
        controls.addWidget(self.cancel_button)
        controls.addStretch()
        self.channel = Presets()
        self.channel.setAccessibleName("Kênh hiển thị")
        self.channel.currentIndexChanged.connect(self.render_wave)
        controls.addWidget(self.channel)
        controls.addWidget(button("Xuất WAV float…", self.export_wav))

        workspace = QVBoxLayout()
        workspace.setSpacing(8)
        body.addLayout(workspace, 1)
        self.metadata = label("Đang chờ nguồn âm.", "muted", True)
        workspace.addWidget(self.metadata)
        self.overview = plot("Thời gian", "Tổng quan", "s")
        self.overview.setMaximumHeight(130)
        workspace.addWidget(self.overview)
        self.tabs = AnimatedTabs()
        workspace.addWidget(self.tabs, 1)
        self.wave = plot("Thời gian danh định", "Biên độ", "s")
        self.residual = plot("Thời gian danh định", "Sai số", "s")
        self.wave_views = tuple(SpectralViewport(graph) for graph in (self.wave, self.residual))
        self.psd = plot("Tần số", "PSD", "Hz", "dBFS/Hz")
        self.stft = QWidget()
        layout = QHBoxLayout(self.stft)
        layout.setContentsMargins(5, 5, 5, 5)
        self.heatmaps = [plot("Thời gian", name, "s", "Hz") for name in ("Gốc", "Sau jitter")]
        self.heatmaps[1].setXLink(self.heatmaps[0])
        self.heatmaps[1].setYLink(self.heatmaps[0])
        for heatmap in self.heatmaps:
            layout.addWidget(heatmap, 1)
        self.color_bar = None
        self.sweep = plot("σₜ (s) · log₁₀", "SNR", None, "dB")
        for widget, name in ((self.wave, "Dạng sóng"), (self.residual, "Sai số"), (self.psd, "PSD"),
                             (self.stft, "Phổ thời gian"), (self.sweep, "Quét SNR")):
            self.tabs.addTab(widget, name)
        self.tabs.currentChanged.connect(self.change_tab)
        self.region = pg.LinearRegionItem(values=(0, .04), brush=pg.mkBrush(139, 157, 255, 35))
        self.region.sigRegionChangeFinished.connect(self.zoom_selection)
        self.overview.scene().sigMouseClicked.connect(self.reposition_selection)
        self.playhead = pg.InfiniteLine(angle=90, pen=theme.THEORY)
        transport = QHBoxLayout()
        self.mode = Presets()
        self.mode.setAccessibleName("Chế độ nghe")
        self.mode.addItems(["A · Gốc", "B · Sau jitter", "Sai số cô lập"])
        self.mode.currentIndexChanged.connect(self.player.select)
        self.mode.currentIndexChanged.connect(self.show_gain)
        self.play_button = button("Phát", self.toggle_playback, True)
        self.stop_button = button("Dừng", self.stop_audio)
        self.gain = Presets()
        self.gain.setAccessibleName("Gain chỉ cho sai số cô lập")
        for value in (0, 20, 40):
            self.gain.addItem(f"Sai số +{value} dB", value)
        self.gain.currentIndexChanged.connect(self.update_gain)
        self.time = label("0.00 / 0.00 s", "muted")
        for widget in (self.mode, self.play_button, self.stop_button, self.gain, self.time):
            transport.addWidget(widget)
        transport.addStretch()
        workspace.addLayout(transport)
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.setAccessibleName("Vị trí phát")
        self.seek.sliderMoved.connect(self.seek_frame)
        self.seek.actionTriggered.connect(lambda _: self.seek_frame(self.seek.sliderPosition())
                                          if not self.seek.isSliderDown() else None)
        workspace.addWidget(self.seek)
        self.seek.setToolTip("Kéo để đổi vị trí phát. Cả A, B và sai số dùng cùng vị trí.")
        self.gain_info = label("", "muted", True)
        self.status = label("", "warning", True)
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Tiến độ mô phỏng âm thanh")
        self.progress.setMaximumHeight(12)
        self.progress.setTextVisible(False)
        self.progress.hide()
        self.runner.progress.connect(self.progress.setValue)
        workspace.addWidget(self.gain_info)
        workspace.addWidget(self.status)
        workspace.addWidget(self.progress)
        self.gain.setEnabled(False)
        self.play_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.seek.setEnabled(False)

    def config_changed(self):
        if not hasattr(self, "status"):
            return
        self.runner.cancel()
        self.pending_config = None
        self.reset_progress()
        self.stop_audio()
        self.set_ready(False)
        wav = self.source.currentData() == "wav"
        self.method.setEnabled(wav)
        self.status.setText("Thông số đã đổi · bấm Mô phỏng để cập nhật.")

    def open_wav(self):
        path, _ = QFileDialog.getOpenFileName(self, "Chọn nguồn WAV", "", "WAV (*.wav)")
        if path:
            self.path = Path(path)
            index = self.source.findData("wav")
            if index < 0:
                self.source.addItem(self.path.name, "wav")
                index = self.source.count() - 1
            self.source.setItemText(index, self.path.name)
            self.source.setCurrentIndex(index)
            self.run()

    def run(self):
        key = self.source.currentData()
        self.method.setEnabled(key == "wav")
        config = AudioConfig(key, self.path if key == "wav" else None, self.sigma.value()*1e-6,
                             self.method.currentData(), int(self.seed.value()))
        if config == self.pending_config:
            return
        if config.path is None and self.result is not None and config == self.result.config:
            self.set_ready(True)
            self.status.setText(self.warnings)
            return
        self.pending_config = config
        self.stop_audio()
        self.set_ready(False)
        gain = self.gain.currentData()
        self.status.setText("Đang đọc và mô phỏng âm thanh…")
        self.cancel_button.setEnabled(True)
        self.progress.setValue(0)
        self.progress.show()

        def work(check):
            check(10)
            result = simulate_audio(config, check)
            check(80)
            buffers, attenuation = playback_buffers(result.ideal, result.jittered, result.error, gain)
            return result, buffers, attenuation, initial_selection(result)
        self.runner.start(work)

    def cancel(self):
        self.runner.cancel()
        self.pending_config = None
        self.details.cancel()
        self.reset_progress()
        self.status.setText("Đã hủy tính toán.")

    def reset_progress(self):
        self.progress.hide()
        self.cancel_button.setEnabled(False)

    def set_ready(self, ready):
        self.ready = ready
        for widget in (self.seek, self.play_button, self.stop_button):
            widget.setEnabled(ready)
        self.gain.setEnabled(ready and self.mode.currentIndex() == 2)

    def loaded(self, payload, error):
        self.pending_config = None
        self.reset_progress()
        if error:
            self.status.setText(error)
            return
        self.result, buffers, self.attenuation, selection = payload
        self.cache.clear()
        self.rendered.clear()
        r = self.result
        self.player.load(r.fs, buffers)
        self.player.select(self.mode.currentIndex())
        self.seek.setRange(0, len(r.t) - 1)
        self.set_ready(True)
        self.channel.blockSignals(True)
        self.channel.clear()
        self.channel.addItems([f"Kênh {i+1}" for i in range(r.channels)])
        self.channel.blockSignals(False)
        method = ("Lanczos" if r.config.method == "lanczos" else "Tuyến tính") if r.config.path else "Giải tích"
        self.metadata.setText(f"{r.fs:,} Hz   ·   {r.channels} kênh   ·   {len(r.t)/r.fs:.2f} s   ·   "
                              f"{method}   ·   SNR {db(r.snr_db)}   ·   RMS {r.rms:.3g}   ·   "
                              f"σ đo {r.measured_sigma_s*1e6:.3g} µs")
        self.warnings = "  ".join(r.warnings)
        self.status.setText(self.warnings)
        self.region.setBounds((0, len(r.t)/r.fs))
        self.region.setRegion(selection)
        self.show_gain()
        self.update_transport()
        self.render_wave()

    def render_wave(self):
        if self.result is None:
            return
        r = self.result
        x, _, _ = channel_samples(r, self.channel.currentIndex())
        self.overview.clear()
        time, envelope = minmax_envelope(r.t, x)
        reduced = time is not r.t
        # Each overview bin is a vertical min/max segment. Joining the bins
        # produces a dense zigzag that is expensive to rasterize on Windows.
        self.overview.addItem(pg.PlotCurveItem(
            time, envelope, pen=pg.mkPen("#7796a2", width=1),
            antialias=False, connect="pairs" if reduced else "all",
        ))
        self.overview.addItem(self.region)
        self.overview.addItem(self.playhead, ignoreBounds=True)
        self.overview.setXRange(0, len(r.t)/r.fs, padding=0)
        for view in self.wave_views:
            view.series = ()
            view.graph.clear()
        self.zoom_selection()
        self.change_tab()

    def render_time_tab(self, index):
        view = self.wave_views[index]
        if view.series:
            return
        r = self.result
        channel = self.channel.currentIndex()
        x, y, error = channel_samples(r, channel)
        graph = view.graph
        graph.disableAutoRange(axis="x")
        if index == 0:
            legend(graph)
            specs = ((x, theme.IDEAL, "Gốc"), (y, theme.JITTERED, "Sau jitter"))
        else:
            specs = ((error, theme.ERROR, None),)
        view.series = tuple((r.t, values, trace(graph, [], [], color, title,
                                                dashed=title == "Sau jitter"))
                            for values, color, title in specs)
        view.refresh()
        graph.enableAutoRange(axis="y")

    def zoom_selection(self):
        low, high = self.region.getRegion()
        if low < high:
            for graph in (self.wave, self.residual):
                graph.setXRange(low, high, padding=0)

    def reposition_selection(self, event):
        if self.result is None or event.isAccepted():
            return
        box = self.overview.getViewBox()
        if not box.sceneBoundingRect().contains(event.scenePos()):
            return
        low, high = self.region.getRegion()
        width = high - low
        center = box.mapSceneToView(event.scenePos()).x()
        start = max(0, min(center - width / 2, len(self.result.t)/self.result.fs - width))
        self.region.setRegion((start, start + width))

    def change_tab(self):
        self.cancel_button.setEnabled(self.progress.isVisible() or self.details.active is not None)
        if self.result is None:
            return
        index = self.tabs.currentIndex()
        if index < 2:
            self.render_time_tab(index)
            if self.ready:
                self.status.setText(self.warnings)
            return
        key = self.detail_key()
        kind, channel = key
        result = self.result
        if self.rendered.get(kind) == key:
            self.status.setText(self.warnings)
            return
        if key in self.cache:
            self.detail_ready(key, self.cache.get(key), "")
            return
        for graph in {"psd": (self.psd,), "stft": self.heatmaps, "sweep": (self.sweep,)}[kind]:
            graph.setTitle("Đang tính dữ liệu…", color=theme.AXIS)
        self.status.setText("Đang tính dữ liệu biểu đồ…")
        self.cancel_button.setEnabled(True)
        self.details.request(key, lambda check: audio_sweep(result, check) if kind == "sweep"
                             else audio_detail(result, channel, kind, check))

    def detail_key(self):
        index = self.tabs.currentIndex()
        if index < 2:
            return None
        kind = ("psd", "stft", "sweep")[index - 2]
        return kind, 0 if kind == "sweep" else self.channel.currentIndex()

    def detail_ready(self, key, data, error):
        self.cancel_button.setEnabled(self.progress.isVisible() or bool(self.details.pending))
        if key != self.detail_key():
            return
        kind = key[0]
        for graph in {"psd": (self.psd,), "stft": self.heatmaps, "sweep": (self.sweep,)}[kind]:
            graph.setTitle(None)
        if error:
            self.status.setText(error)
            return
        self.rendered[kind] = key
        if kind == "psd":
            self.psd.clear()
            legend(self.psd)
            for (f, p), color, name in zip(data, (theme.IDEAL, theme.JITTERED, theme.ERROR),
                                            ("Gốc", "Sau jitter", "Sai số"), strict=True):
                trace(self.psd, f, decibels(p), color, name, dashed=name == "Sau jitter", dense=True)
            self.psd.enableAutoRange()
        elif kind == "stft":
            high = max(DB_FLOOR + 10, *(float(np.max(entry[2])) for entry in data))
            cmap = pg.colormap.get("viridis")
            images = []
            for graph, (f, t, values) in zip(self.heatmaps, data, strict=True):
                image = getattr(graph, "spectrum_image", None)
                if image is None:
                    image = graph.spectrum_image = pg.ImageItem(axisOrder="col-major")
                    graph.addItem(image)
                image.setImage(values.T, levels=(DB_FLOOR, high), autoLevels=False)
                image.setColorMap(cmap)
                dt = t[1] - t[0] if len(t) > 1 else len(self.result.t)/self.result.fs
                df = f[1] - f[0]
                image.setRect(QRectF(t[0]-dt/2, -df/2, dt*len(t), df*len(f)))
                images.append(image)
                graph.enableAutoRange()
            if self.color_bar is None:
                self.color_bar = pg.ColorBarItem(
                    values=(DB_FLOOR, high), width=10, colorMap=cmap,
                    label="dBFS/Hz", interactive=False,
                )
                self.color_bar.setImageItem(images, insert_in=self.heatmaps[1].getPlotItem())
                for axis in self.color_bar.axes.values():
                    axis["item"].setTextPen(theme.AXIS)
                    axis["item"].setPen(theme.GRID)
            else:
                self.color_bar.setLevels((DB_FLOOR, high))
                self.color_bar.setImageItem(images)
        else:
            self.sweep.clear()
            sigma, snr = data
            positive = sigma > 0
            trace(self.sweep, np.log10(sigma[positive]), snr[positive], theme.IDEAL, marker="o")
            if self.result.config.sigma_s > 0:
                self.sweep.addLine(x=np.log10(self.result.config.sigma_s), pen=theme.JITTERED)
            self.sweep.enableAutoRange()
        self.status.setText(self.warnings)

    def show_gain(self):
        if self.result is None:
            return
        residual = self.mode.currentIndex() == 2
        self.gain.setEnabled(residual and self.ready)
        common, isolated = self.attenuation
        attenuation = isolated if residual else common
        self.gain_info.setText(f"Mức phát 55%   ·   Giảm đỉnh {abs(attenuation):.2f} dB"
                               + ("   ·   Gain chỉ áp dụng khi nghe sai số" if residual else "   ·   Gain chung A/B"))

    def update_gain(self):
        if self.result is not None:
            r = self.result
            buffers, self.attenuation = playback_buffers(r.ideal, r.jittered, r.error, self.gain.currentData())
            self.player.update_buffers(buffers)
            self.show_gain()

    def toggle_playback(self):
        if self.player.playing:
            self.player.pause()
        else:
            try:
                self.player.play()
                self.timer.start()
            except Exception as error:
                self.status.setText(f"Thiết bị phát: {error}")
        self.update_transport()

    def stop_audio(self):
        try:
            self.player.stop()
        except Exception as error:
            self.status.setText(f"Thiết bị phát: {error}")
        self.update_transport()

    def seek_frame(self, frame):
        if self.result is not None:
            self.player.seek(frame)
            self.update_transport()

    def update_transport(self):
        if self.result is None:
            return
        if not self.player.playing:
            self.timer.stop()
        frame = self.player.position()
        if not self.seek.isSliderDown():
            self.seek.setValue(frame)
        self.playhead.setValue(frame/self.result.fs)
        self.play_button.setText("Tạm dừng" if self.player.playing else "Phát")
        self.time.setText(f"{frame/self.result.fs:.2f} / {len(self.result.t)/self.result.fs:.2f} s")
        if self.player.device_status:
            self.status.setText(f"Thiết bị phát: {self.player.device_status}")

    def export_wav(self):
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Lưu audio sau jitter", "jittered.wav", "WAV (*.wav)")
        if path:
            result = self.result
            self.exporter.start(lambda check: write_float_wav(path, result.fs, result.jittered, check))

    def export_done(self, _value, error):
        self.status.setText(error or "Đã lưu WAV float32.")
