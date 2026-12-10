import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication  # noqa: E402
app = QApplication(sys.argv)

from ui.main_window import MainWindow  # noqa: E402

win = MainWindow()
win.resize(1180, 760)
win.show()
win.goto_page(4)
page = win.music_page
page.search.setText("起风了")
page.do_search()
for _ in range(60):
    app.processEvents()
    time.sleep(0.1)
print("songs", len(page.songs))
free = [i for i, s in enumerate(page.songs) if not s["vip"]]
if free:
    page.play_index(free[0])
for _ in range(90):
    app.processEvents()
    time.sleep(0.1)
print("state", page.player.playbackState(), "pos", page.player.position())
win.grab().save("tools/shot_real.png")
print("saved tools/shot_real.png")
