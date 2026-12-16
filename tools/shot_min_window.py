import os
import sys

sys.path.insert(0, os.getcwd())

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from ui import theme
from core.config import cfg

app = QApplication(sys.argv)
theme.set_theme(str(cfg.get("theme") or theme.DEFAULT_THEME))
theme.set_glass(bool(cfg.get("glass")))
app.setStyleSheet(theme.QSS)

from ui.main_window import MainWindow

win = MainWindow()
win.show()


def shoot():
    win.set_minimal(True)
    QTimer.singleShot(1600, grab)


def grab():
    mw = win.min_win
    mw.grab().save(r"tools\min_window.png")
    print("size", mw.size().width(), mw.size().height(), "visible", mw.isVisible())
    app.quit()


QTimer.singleShot(900, shoot)
app.exec()
