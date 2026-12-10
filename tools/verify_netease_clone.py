import sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication
app = QApplication([])

from ui import theme
theme.set_theme("sakura"); theme.set_glass(True); app.setStyleSheet(theme.QSS)
from ui.main_window import MainWindow
w = MainWindow(); w.resize(1200, 770); w.show(); app.processEvents()

ne = w.netease_page
print("title labels:", [lb.text() for lb in ne.findChildren(type(ne.state_badge)) if lb.text()])
print("logged:", ne.qq.logged_in, "| name:", ne.qq.display_name())

rows = ne.qq.search("周杰伦", 10)
print("search rows:", len(rows), rows[:2])
hot = ne.qq.recommend()
print("hot:", len(hot), hot[1] if len(hot) > 1 else None)
like = ne.qq.like_songs()
print("like:", len(like), like[:2])
lyr = ne.qq.lyric(hot[0]["mid"]) if hot else ""
print("lyric head:", lyr[:40].replace("\n", " "))

w.goto_page(4); app.processEvents()
w.music_hub.show_tab(1); app.processEvents()
ne.do_search()
for _ in range(60):
    app.processEvents(); time.sleep(0.05)
w.grab().save(str(ROOT / "tools" / "netease_clone.png"))
print("songs in page:", len(ne.songs), "hint:", ne.hint.text())
print("ok")
