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
for _ in range(100):
    app.processEvents(); time.sleep(0.05)
page.play_index(0)
for _ in range(40):
    app.processEvents(); time.sleep(0.05)
page.open_immersive()
im = page.immersive
for _ in range(30):
    app.processEvents(); time.sleep(0.05)
im.timer.stop()
bar = im.scroll.verticalScrollBar()
print("lyrics", len(im.lyrics), "bar", bar.value(), bar.maximum())
im._scroll_to(im.ly_labels[20])
vals = []
for i in range(40):
    app.processEvents(); time.sleep(0.01)
    if i % 4 == 0:
        vals.append(bar.value())
print("values", vals)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shot_im_smooth.png")
win.grab().save(out)
print("saved", out)
