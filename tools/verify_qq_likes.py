import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from ui import theme as _theme

app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))

from ui.main_window import MainWindow

w = MainWindow()
w.resize(1200, 760)
w.show()

out = ROOT / "tools"

def step1():
    _theme.set_glass(True)
    w.goto_page(4)
    w.music_hub.show_tab(0)
    QTimer.singleShot(6000, step2)

def step2():
    qq = w.music_page
    print("qq songs", len(qq.songs))
    if len(qq.songs) >= 2:
        qq.toggle_like_song(qq.songs[0])
        qq.toggle_like_song(qq.songs[1])
    qq.load_like()
    QTimer.singleShot(1500, step3)

def step3():
    qq = w.music_page
    print("qq likes", len(qq.like_store()), "list", qq.list_box.count(),
          "btn", qq.like_btn.text(), "hint", qq.hint.text()[:30])
    w.grab().save(str(out / "qq_likes2.png"))
    w.goto_page(0)
    QTimer.singleShot(600, lambda: (w.grab().save(str(out / "glass_strong_home2.png")),
                                    app.quit()))

QTimer.singleShot(900, step1)
app.exec()
