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
    w.goto_page(8)
    QTimer.singleShot(700, step2)

def step2():
    w.grab().save(str(out / "glass_settings2.png"))
    w.goto_page(4)
    w.music_hub.show_tab(1)
    QTimer.singleShot(4000, step3)

def step3():
    w.grab().save(str(out / "glass_music2.png"))
    w.goto_page(4)
    w.music_hub.show_tab(0)
    QTimer.singleShot(2000, step4)

def step4():
    w.grab().save(str(out / "glass_qq2.png"))
    app.quit()

QTimer.singleShot(800, step1)
app.exec()
