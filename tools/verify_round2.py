import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from ui import theme as _theme
from core.config import cfg

app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))

from ui.main_window import MainWindow

w = MainWindow()
w.resize(1200, 760)
w.show()

out = ROOT / "tools"

def snap(name, widget):
    widget.grab().save(str(out / name))

def step1():
    _theme.set_glass(True)
    w.goto_page(0)
    QTimer.singleShot(700, lambda: (snap("glass_strong_home.png", w), step2()))

def step2():
    w.goto_page(4)
    w.music_hub.show_tab(0)
    qq = w.music_page
    if qq.songs:
        qq.toggle_like_song(qq.songs[0])
        qq.toggle_like_song(qq.songs[1]) if len(qq.songs) > 1 else None
        qq.load_like()
    QTimer.singleShot(400, lambda: (snap("qq_likes.png", w), step3()))

def step3():
    w.music_hub.show_tab(1)
    ne = w.netease_page
    ne.load_like()
    QTimer.singleShot(3500, step4)

def step4():
    ne = w.netease_page
    print("likes", ne.list_box.count(), "hint", ne.hint.text()[:40])
    ok = all(p in w.music.online_pages for p in (w.music_page, ne))
    print("dot pages", len(w.music.online_pages), "ok", ok)
    if ne.songs:
        ne.play_index(0)
    QTimer.singleShot(6000, step5)

def step5():
    ne = w.netease_page
    live = w.music._live_page()
    print("live page is netease:", live is ne, "playing:",
          ne.player.playbackState() if ne.player else None)
    print("dot visible", w.music.isVisible())
    snap("dot_netease.png", w.music)
    w.grab().save(str(out / "glass_music.png"))
    app.quit()

QTimer.singleShot(800, step1)
app.exec()
