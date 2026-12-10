import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)

from ui import theme  # noqa: E402

theme.set_theme("mint")
app.setStyleSheet(theme.QSS)

from ui.main_window import MainWindow  # noqa: E402

w = MainWindow()
w.resize(1200, 770)
w.show()
print("pages", w.stack.count(), "| music idx", w.stack.indexOf(w.music_page))
w.goto_page(4)

page = w.music_page
print("logged in:", page.qq.logged_in, "| badge:", page.state_badge.text())
page.search.setText("起风了")
page.do_search()

for _ in range(60):
    app.processEvents()
    time.sleep(0.1)
print("rows:", len(page.songs))
if page.songs:
    print("first:", page.songs[0]["name"], page.songs[0]["singer"], "vip", page.songs[0]["vip"])
    page.play_index(0)
    for _ in range(50):
        app.processEvents()
        time.sleep(0.1)
    print("now:", page.now_title.text(), "|", page.now_meta.text())

w.grab().save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shot_native.png"))
print("shot ok")
QTimer.singleShot(0, app.quit)
app.exec()
