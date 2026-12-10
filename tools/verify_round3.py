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

cfg["glass"] = True
cfg["glass_blobs"] = True
cfg.save()

app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))

from ui.main_window import MainWindow

w = MainWindow()
w.resize(1200, 760)
w.show()
w.apply_visual_fx()
out = ROOT / "tools"


def step1():
    _theme.set_glass(True)
    w.apply_visual_fx()
    w.goto_page(4)
    w.music_hub.show_tab(0)
    QTimer.singleShot(2500, step2)


def step2():
    w.grab().save(str(out / "blob_a.png"))
    QTimer.singleShot(2500, step3)


def step3():
    w.grab().save(str(out / "blob_b.png"))
    qq = w.music_page
    print("blobs active", w.blobs.enabled, w.blobs.isVisible(), w.blobs.size().toTuple())
    print("bar cover px", qq.bar_cover.pixmap().size().toTuple() if qq.bar_cover.pixmap() else None)
    print("play_btn index in bar", qq.play_btn.parentWidget() is qq and True)
    w.goto_page(8)
    QTimer.singleShot(600, step4)


def step4():
    w.grab().save(str(out / "blob_settings.png"))
    # 关掉光斑
    w.settings.blob_btn.setChecked(False)
    w.settings.toggle_blobs()
    QTimer.singleShot(300, step5)


def step5():
    print("blobs after off", w.blobs.enabled, w.blobs.isVisible())
    w.goto_page(4)
    QTimer.singleShot(500, step6)


def step6():
    w.grab().save(str(out / "blob_off.png"))
    w.goto_page(4)
    w.music_hub.show_tab(0)
    qq = w.music_page
    if qq.songs:
        qq.play_index(0)
    QTimer.singleShot(5000, step7)


def step7():
    qq = w.music_page
    pm = qq.bar_cover.pixmap()
    print("cover loaded", bool(pm) and not pm.isNull(), pm.size().toTuple() if pm else None,
          "title", qq.now_title.text())
    w.grab().save(str(out / "bar_cover.png"))
    app.quit()


QTimer.singleShot(900, step1)
app.exec()
