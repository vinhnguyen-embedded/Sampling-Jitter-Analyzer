import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QPushButton, QScrollArea

from application.workers import TaskRunner
from ui.main_window import MainWindow


@pytest.fixture(scope="module")
def qt():
    return QApplication.instance() or QApplication([])


def wait_for(qt, condition):
    deadline = time.monotonic() + 8
    while not condition() and time.monotonic() < deadline:
        qt.processEvents()
        time.sleep(.015)
    assert condition()


def test_native_pages_and_controls(qt):
    window = MainWindow()
    window.resize(1024, 768)
    window.show()
    qt.processEvents()
    try:
        assert window.size().width() == 1024
        overview = window.pages[0]
        assert isinstance(overview, QScrollArea)
        assert overview.verticalScrollBar().maximum() > 0
        features = {action.accessibleName(): action
                    for action in overview.findChildren(QPushButton, "feature")}
        features["Khám phá jitter"].click()
        explorer = window.explorer
        assert isinstance(explorer, QScrollArea)
        assert window.stack.currentWidget() is explorer
        assert explorer.verticalScrollBar().maximum() > 0
        assert not hasattr(explorer, "runner")
        window.navigate(0)
        cta = next(action for action in overview.findChildren(QPushButton)
                   if action.text() == "Khám phá jitter →")
        cta.click()
        assert window.stack.currentWidget() is explorer
        window.navigate(0)
        features["Phân tích sin"].click()
        sine = window.sine
        wait_for(qt, lambda: sine.result is not None)
        assert sine.apply.isVisible()
        sine.tabs.currentWidget().setXRange(.2, 1.4, padding=0)
        assert sine.residual.viewRange()[0] == sine.tabs.currentWidget().viewRange()[0]
        for index in range(sine.tabs.count()):
            sine.tabs.setCurrentIndex(index)
            assert sine.residual.isVisible() == (index == 1)
            assert sine.residual_heading.isVisible() == (index == 1)
        for i, tab in ((3, "Phổ"), (4, "Quét SNR"), (5, "Phân bố")):
            sine.tabs.setCurrentIndex(i)
            wait_for(qt, lambda: tab in sine.cache)
        window.navigate(0)
        features["Âm thanh"].click()
        audio = window.audio
        wait_for(qt, lambda: audio.result is not None)
        result = audio.result
        assert not audio.player.playing
        assert not audio.timer.isActive()
        assert not audio.wave_views[1].series
        audio.tabs.setCurrentIndex(1)
        assert audio.wave_views[1].series
        window.navigate(2)
        window.navigate(3)
        assert audio.result is result
        audio.seek_frame(300)
        audio.mode.setCurrentIndex(1)
        assert audio.player.position() == 300
        audio.mode.setCurrentIndex(2)
        assert audio.gain.isEnabled()
        for i, kind in ((2, "psd"), (3, "stft"), (4, "sweep")):
            audio.tabs.setCurrentIndex(i)
            wait_for(qt, lambda: (kind, 0) in audio.cache)
        assert audio.color_bar is not None
    finally:
        window.close()
        qt.processEvents()


def test_worker_discards_replaced_generation(qt):
    from threading import Event

    release = Event()
    runner = TaskRunner()
    received = []
    runner.finished.connect(lambda result, error: received.append((result, error)))

    def first(check):
        release.wait(2)
        check()
        return "stale"

    runner.start(first)
    runner.start(lambda check: "current")
    release.set()
    wait_for(qt, lambda: len(received) == 1 and not runner.jobs)
    assert received == [("current", "")]


def test_analysis_cache_deduplicates_and_invalidates(qt):
    from threading import Event

    from application.analysis_cache import AnalysisCache

    cache = AnalysisCache()
    releases = Event()
    called = []

    def work(check):
        called.append("old")
        releases.wait(2)
        check()
        return 1

    cache.request("fft", work)
    cache.request("fft", work)
    cache.request("sweep", lambda check: 2)
    releases.set()
    wait_for(qt, lambda: "fft" in cache and "sweep" in cache)
    assert called == ["old"]
    assert cache.get("fft") == 1
    cache.clear()
    assert "fft" not in cache
    cache.request("fft", lambda check: 3)
    wait_for(qt, lambda: cache.get("fft") == 3)


def test_rapid_sine_tabs_reuse_rendered_fft_and_latest_simulation(qt):
    import numpy as np

    from application.sine_views import sine_detail

    window = MainWindow()
    window.show()
    try:
        window.navigate(2)
        sine = window.sine
        wait_for(qt, lambda: sine.result is not None)
        for index in (3, 4, 1, 3, 5, 3):
            sine.tabs.setCurrentIndex(index)
        wait_for(qt, lambda: "Phổ" in sine.cache and "Quét SNR" in sine.cache)
        graph = sine.tabs.widget(3)
        items = tuple(graph.listDataItems())
        sine.tabs.setCurrentIndex(1)
        sine.tabs.setCurrentIndex(3)
        assert tuple(graph.listDataItems()) == items
        full = sine_detail(sine.result, "Phổ", lambda: None)
        for (x, y, _), (expected_x, expected_y) in zip(sine.spectrum.series, full, strict=True):
            np.testing.assert_array_equal(x, expected_x)
            np.testing.assert_array_equal(y, expected_y)
        sine.sigma.setValue(1)
        sine.run()
        generation = sine.runner.generation
        sine.run()
        assert sine.runner.generation == generation
        sine.sigma.setValue(0)
        sine.run()
        wait_for(qt, lambda: sine.result.config.sigma_s == 0)
        assert 4 not in sine.rendered
        assert not sine.result.error.any()
    finally:
        window.close()
        wait_for(qt, lambda: not window.isVisible())


def test_fft_display_envelope_preserves_peak_and_exact_zoom():
    import numpy as np

    from ui.spectral_plot import visible_extrema

    x = np.arange(20_000)
    y = np.zeros_like(x)
    y[10021], y[10031] = 100, -80
    plot_x, plot_y = visible_extrema(x, y, x[0], x[-1], 400)
    assert len(plot_x) <= 800
    assert plot_y.max() == 100 and plot_y.min() == -80
    zoom_x, zoom_y = visible_extrema(x, y, 10015, 10035, 400)
    np.testing.assert_array_equal(zoom_x, x[10014:10037])
    np.testing.assert_array_equal(zoom_y, y[10014:10037])


def test_production_export_actions(qt, tmp_path, monkeypatch):
    import numpy as np
    from scipy.io import wavfile
    from PySide6.QtWidgets import QFileDialog

    window = MainWindow()
    window.show()
    try:
        window.navigate(2)
        wait_for(qt, lambda: window.sine.result is not None)
        csv = tmp_path / "sine.csv"
        png = tmp_path / "wave.png"
        wav = tmp_path / "audio.wav"
        paths = iter((csv, png, wav))
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(next(paths)), ""))
        window.sine.export_csv()
        wait_for(qt, csv.exists)
        rows = np.loadtxt(csv, delimiter=",", skiprows=1)
        np.testing.assert_array_equal(rows[:, -1], window.sine.result.error)
        window.sine.export_png()
        assert png.read_bytes().startswith(b"\x89PNG")
        window.navigate(3)
        wait_for(qt, lambda: window.audio.ready)
        window.audio.export_wav()
        wait_for(qt, wav.exists)
        sample_rate, samples = wavfile.read(wav)
        assert sample_rate == window.audio.result.fs
        np.testing.assert_array_equal(samples, window.audio.result.jittered.astype(np.float32))
    finally:
        window.close()
        wait_for(qt, lambda: not window.isVisible())
