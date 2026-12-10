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
if page.songs:
    page.play_index(0)
for _ in range(60):
    app.processEvents()
    time.sleep(0.1)
win.grab().save(r"C:\Users\zhang\Doubao\chats\2026-06-12\..\2026-12-06\new-chat-1\JiaMCL\tools\shot_v18.png")
page.open_immersive()
for _ in range(70):
    app.processEvents()
    time.sleep(0.1)
print("lyric lines", len(page.immersive.lyrics), "state", page.player.playbackState())
(page.immersive or win).grab().save(
    r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\shot_immersive.png")
print("done")
