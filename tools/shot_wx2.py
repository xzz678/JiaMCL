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
from ui.qqmusic_dialog import QRLoginDialog  # noqa: E402

win = MainWindow()
win.resize(1180, 760)
win.show()
win.goto_page(4)
for _ in range(10):
    app.processEvents()
    time.sleep(0.05)

dlg = QRLoginDialog(win, win.music_page.qq, "wx")
dlg.setModal(False)
dlg.show()
for _ in range(60):
    app.processEvents()
    time.sleep(0.1)

path = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\shot_wx2.png"
dlg.grab().save(path)
win.grab().save(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\shot_page_wx.png")
print("saved", path, dlg.state_label.text())
