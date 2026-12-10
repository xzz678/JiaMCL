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
for _ in range(60):
    app.processEvents()
    time.sleep(0.1)
print("songs", len(page.songs))
free = [i for i, s in enumerate(page.songs) if not s["vip"]]
if free:
    page.play_index(free[0])
for _ in range(40):
    app.processEvents()
    time.sleep(0.1)
print("state", page.player.playbackState(), "pos", page.player.position(),
      "| dot visible", win.music.isVisible())
win.grab().save("tools/shot_v17.png")

# 微信登录弹窗
from ui.qqmusic_dialog import QRLoginDialog  # noqa: E402

dlg = QRLoginDialog(win, page.qq, "wx")
dlg.show()
for _ in range(30):
    app.processEvents()
    time.sleep(0.1)
dlg.grab().save("tools/shot_wx_dialog.png")
print("dialog state:", dlg.state_label.text())
print("ok")
