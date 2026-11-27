"""Launch Sampling Jitter Analyzer."""

import sys

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName("Sampling Jitter Analyzer")
    window = MainWindow()
    screen = application.primaryScreen()
    if screen is not None:
        area = screen.availableGeometry()
        window.resize(min(window.width(), area.width() - 24),
                      min(window.height(), area.height() - 48))
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
