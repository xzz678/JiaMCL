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
print("after init: immersive=", page.immersive, "index=", page.index,
      "state=", page.player.playbackState() if page.player else None)
page.search.setText("周杰伦 发如雪")
page.do_search()
for _ in range(90):
    app.processEvents()
    time.sleep(0.1)
print("songs", len(page.songs), "index", page.index,
      "state", page.player.playbackState() if page.player else None,
      "immersive", page.immersive,
      "visible", page.immersive.isVisible() if page.immersive else None)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shot_list2.png")
page.grab().save(out)
win.grab().save(out.replace("shot_list2", "shot_win2"))
print("saved")
