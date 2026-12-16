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

cfg["minimal_home"] = False

app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))
from ui.main_window import MainWindow

w = MainWindow()
w.resize(1240, 780)
w.show()
out = ROOT / "tools"


def step1():
    w.set_minimal(True)
    print("sidebar vis", w.sidebar.isVisible(), "stack vis", w.stack.isVisible(),
          "minimal vis", w.minimal.isVisible())
    print("name", w.minimal.name_lb.text(), "| verify", w.minimal.verify_lb.text())
    print("launch sub", w.minimal.launch_tile.sub.text(), "| enabled", w.minimal.launch_tile.isEnabled())
    w.grab().save(str(out / "minimal_home.png"))
    QTimer.singleShot(500, step2)


def step2():
    w.goto_page(7)
    print("after goto 7: minimal vis", w.minimal.isVisible(), "sidebar", w.sidebar.isVisible())
    s = w.settings
    print("settings min btn", s.min_btn.text(), s.min_btn.isChecked())
    w.grab().save(str(out / "minimal_settings.png"))
    QTimer.singleShot(400, step3)


def step3():
    w.goto_page(0)
    print("back to 0: minimal vis", w.minimal.isVisible(), "sidebar", w.sidebar.isVisible())
    w.grab().save(str(out / "minimal_home2.png"))
    cfg["minimal_home"] = False
    cfg.save()
    app.quit()


QTimer.singleShot(900, step1)
app.exec()
