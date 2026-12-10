import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "windows")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import Qt, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication, QScrollArea  # noqa: E402

app = QApplication(sys.argv[:1])
from ui import theme  # noqa: E402

app.setStyleSheet(theme.build_qss())
from ui.main_window import MainWindow  # noqa: E402

win = MainWindow()
win.setAttribute(Qt.WA_DontShowOnScreen)
win.show()
win.goto_page(7)


def scroll_bottom():
    for area in win.settings.findChildren(QScrollArea):
        bar = area.verticalScrollBar()
        bar.setValue(bar.maximum())


def shot():
    scroll_bottom()
    QTimer.singleShot(600, save)


def save():
    out = Path(__file__).resolve().parent / "preview" / "settings_site2.png"
    win.grab().save(str(out))
    print("saved", out)
    app.quit()


QTimer.singleShot(3000, shot)
app.exec()