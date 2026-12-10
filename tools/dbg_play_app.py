import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication  # noqa: E402
app = QApplication(sys.argv)

from core.config import cfg  # noqa: E402
from ui import theme  # noqa: E402

theme.set_theme(cfg.get("theme", "mint"))

from ui.main_window import MainWindow  # noqa: E402

win = MainWindow()
win.resize(1180, 760)
win.show()
win.goto_page(4)
page = win.music_page
page.search.setText("起风了")
page.do_search()
for _ in range(40):
    app.processEvents()
    time.sleep(0.1)
free = [i for i, s in enumerate(page.songs) if not s["vip"]]
print("local dot state", win.music.player.playbackState(), "tracks", len(win.music.tracks))
page.play_index(free[0])
for i in range(8):
    for _ in range(10):
        app.processEvents()
        time.sleep(0.1)
    print(i, page.player.playbackState(), page.player.mediaStatus(),
          page.player.position(), "| dot", win.music.isVisible())
