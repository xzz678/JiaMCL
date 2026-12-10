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
page.search.setText("周杰伦 发如雪")
page.do_search()
for _ in range(90):
    app.processEvents()
    time.sleep(0.1)
print("songs", len(page.songs))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shot_list.png")
win.grab().save(out)
print("saved", out)
