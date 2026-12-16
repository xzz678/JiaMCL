import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QLabel
from ui import theme as _theme
from core.config import cfg

cfg["minimal_home"] = False
app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))
from ui.main_window import MainWindow

w = MainWindow()
w.resize(1240, 780)
w.show()


def go():
    w.set_minimal(True)
    QTimer.singleShot(600, dump)


def dump():
    mn = w.minimal
    for lb in mn.findChildren(QLabel):
        g = lb.geometry()
        if g.y() < 60 and lb.text().strip():
            print(repr(lb.text()), g, lb.font().pointSize(), lb.styleSheet()[:60])
    print("nav children:", [(c.geometry().x(), c.text() if hasattr(c, "text") else "") for c in mn.nav_btns.values()])
    app.quit()


QTimer.singleShot(900, go)
app.exec()
