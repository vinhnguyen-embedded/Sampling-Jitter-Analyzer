"""Native navigation, project identity and application lifecycle."""

from pathlib import Path

import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QFontDatabase, QPixmap
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QDialog, QFrame, QHBoxLayout, QMainWindow, QStackedWidget, QVBoxLayout,
    QWidget,
)

from application.models import SineConfig
from application.sine_views import capture_sine
from ui import theme
from ui.audio_page import AudioPage
from ui.sine_page import SinePage
from ui.motion import pulse
from ui.widgets import button, label, legend, plot, trace

ROOT = Path(__file__).resolve().parents[1]
MEMBERS = ("Nguyễn Quang Vinh", "Huỳnh Tấn Hòa", "Bùi Tấn Hợp", "Đoàn Thành Đạt")


def logo(size):
    widget = label()
    pixmap = QPixmap(str(ROOT / "logo_bachkhoa.png"))
    widget.setPixmap(pixmap.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation))
    widget.setAccessibleName("Logo Trường Đại học Bách khoa")
    return widget


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sampling Jitter Analyzer · Nhóm 06")
        self.resize(1440, 900)
        self.setMinimumSize(920, 650)
        for path in (ROOT / "assets" / "fonts").glob("*.ttf"):
            QFontDatabase.addApplicationFont(str(path))
        QApplication.instance().setFont(QFont("Be Vietnam Pro", 10))
        self.setStyleSheet(theme.STYLE)
        pg.setConfigOptions(antialias=True, imageAxisOrder="col-major")
        shell = QWidget()
        self.setCentralWidget(shell)
        layout = QVBoxLayout(shell)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        nav = QFrame()
        nav.setObjectName("header")
        nav_layout = QHBoxLayout(nav)
        nav_layout.setContentsMargins(25, 9, 25, 9)
        nav_layout.setSpacing(8)
        nav_layout.addWidget(label("Sampling Jitter Analyzer", "section"))
        nav_layout.addSpacing(10)
        self.group = QButtonGroup(self)
        for index, text in enumerate(("Tổng quan", "Khám phá jitter", "Phân tích sin", "Âm thanh")):
            nav_button = button(text, lambda checked=False, i=index: self.navigate(i))
            nav_button.setProperty("nav", True)
            nav_button.setCheckable(True)
            self.group.addButton(nav_button, index)
            nav_layout.addWidget(nav_button)
        nav_layout.addStretch()
        nav_layout.addWidget(button("Trợ giúp", self.about))
        layout.addWidget(nav)
        self.stack = QStackedWidget()
        self.explorer = SinePage(True)
        self.sine = SinePage()
        self.audio = AudioPage()
        self.pages = (self.overview(), self.explorer, self.sine, self.audio)
        for page in self.pages:
            self.stack.addWidget(page)
        layout.addWidget(self.stack, 1)
        self.opened = {0}
        self.closing = False
        self.navigate(0)

    def navigate(self, index):
        old = self.stack.currentIndex()
        if old == 1 and index != old:
            self.explorer.pause_animation()
        if old == 3 and index != old:
            self.audio.stop_audio()
        self.group.button(index).setChecked(True)
        self.group.button(index).setFocus(Qt.FocusReason.OtherFocusReason)
        self.stack.setCurrentIndex(index)
        if old != index:
            title = self.pages[index].property("pageTitle")
            if title is not None:
                pulse(title, .74)
        if index not in self.opened:
            self.opened.add(index)
            self.pages[index].run()

    def overview(self):
        page = QWidget()
        base = QVBoxLayout(page)
        base.setContentsMargins(36, 25, 36, 22)
        base.setSpacing(15)
        heading = label("Phân tích jitter lấy mẫu", "hero")
        page.setProperty("pageTitle", heading)
        base.addWidget(heading)
        base.addWidget(label("Khám phá cách sai lệch thời điểm lấy mẫu biến thành sai số trên tín hiệu sin và âm thanh.",
                             "muted", True))
        actions = QHBoxLayout()
        actions.addWidget(button("Khám phá jitter", lambda: self.navigate(1), True))
        actions.addWidget(button("Phân tích sin", lambda: self.navigate(2)))
        actions.addWidget(button("Nghe so sánh", lambda: self.navigate(3)))
        actions.addStretch()
        base.addLayout(actions)
        graph = plot("Thời gian", "Biên độ", "ms")
        base.addWidget(graph, 8)
        result, n, ref_t, ref = capture_sine(SineConfig(duration_s=.02, sigma_s=21e-6,
                                                       sample_rate_hz=24_000), 2)
        legend(graph)
        trace(graph, ref_t*1e3, ref, theme.REFERENCE, "Sin liên tục")
        trace(graph, result.t_ideal[:n]*1e3, result.ideal[:n], theme.IDEAL,
              "Mẫu danh định", marker="o", line=False)
        trace(graph, result.t_jittered[:n]*1e3, result.jittered[:n], theme.JITTERED,
              "Mẫu thực", marker="t", line=False)
        base.addWidget(label("Ví dụ minh họa · f₀ = 1 kHz · Fₛ = 24 kHz · σₜ = 21 µs", "muted"))
        row = QHBoxLayout()
        row.addWidget(logo(37))
        identity = QVBoxLayout()
        identity.setSpacing(2)
        identity.addWidget(label("Trường Đại học Bách khoa · Nhóm 06", "section"))
        identity.addWidget(label("Bài tập lớn Xử lý số tín hiệu", "muted"))
        row.addLayout(identity)
        row.addStretch()
        row.addWidget(button("Thông tin nhóm", self.about))
        base.addLayout(row)
        return page

    def about(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Trợ giúp · Sampling Jitter Analyzer")
        dialog.setMinimumWidth(490)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.addWidget(logo(62))
        layout.addWidget(label("HCMUT · Nhóm 06", "title"))
        layout.addWidget(label("  ·  ".join(MEMBERS), "muted", True))
        layout.addWidget(label("Dùng chuột để zoom, kéo để pan và Tab để chuyển điều khiển. "
                               "Mẫu danh định nằm tại n/Fₛ. Mẫu thực dịch một lượng Δt, "
                               "còn đầu ra số vẫn mang chỉ số danh định. "
                               "Trong Âm thanh, chọn A hoặc B khi đang phát để giữ cùng vị trí.", wrap=True))
        layout.addWidget(button("Đóng", dialog.accept, True))
        dialog.exec()

    def closeEvent(self, event):
        jobs = [task for page in self.pages[1:] for task in (page.runner, page.details, page.exporter)]
        if not self.closing:
            self.closing = True
            self.explorer.pause_animation()
            self.explorer.debounce.stop()
            self.audio.stop_audio()
            for job in jobs:
                job.cancel()
        if any(job.busy for job in jobs):
            event.ignore()
            self.centralWidget().setEnabled(False)
            self.setWindowTitle("Đang đóng · Sampling Jitter Analyzer")
            QTimer.singleShot(80, self.close)
            return
        super().closeEvent(event)
