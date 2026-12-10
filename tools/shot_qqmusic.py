import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QSize, Qt, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)
app.setStyleSheet("")

from ui import theme  # noqa: E402

theme.set_theme("mint")
app.setStyleSheet(theme.QSS)

from ui.main_window import MainWindow  # noqa: E402

w = MainWindow()
w.resize(1200, 770)
w.show()
print("pages =", w.stack.count(), "| sidebar =", len(w.sidebar.buttons))
print("music page idx =", w.stack.indexOf(w.music_page))
w.goto_page(4)
app.processEvents()

page = w.music_page
print("has webengine =", page.view is not None)
if page.view is not None:
    for _ in range(40):
        app.processEvents()
        time.sleep(0.05)
    print("state =", page.state_badge.text())

w.grab().save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shot_qqmusic.png"))
print("shot ok")
QTimer.singleShot(0, app.quit)
app.exec()
