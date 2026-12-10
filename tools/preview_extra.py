"""渲染资源页四个 tab 的预览。"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)

from PySide6.QtCore import Qt, QTimer  # noqa: E402
from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ui.main_window import MainWindow  # noqa: E402
from ui.theme import QSS  # noqa: E402

app = QApplication(sys.argv)
font = QFont("Microsoft YaHei UI")
font.setPointSize(9)
app.setFont(font)
app.setStyleSheet(QSS)

win = MainWindow()
win.setAttribute(Qt.WA_DontShowOnScreen, True)
win.resize(1200, 770)
win.show()
app.processEvents()

OUT = os.path.join(HERE, "tools", "preview")
os.makedirs(OUT, exist_ok=True)


def pump(n=8):
    for _ in range(n):
        app.processEvents()


def shot(name):
    pump()
    win.grab().save(os.path.join(OUT, f"{name}.png"))
    print("saved", name)


def step1():
    win.goto_page(2)
    pump(20)
    shot("content_mods")
    win.content.switch(1)
    QTimer.singleShot(9000, step2)


def step2():
    shot("content_packs")
    win.content.switch(2)
    QTimer.singleShot(7000, step3)


def step3():
    shot("content_shaders")
    app.quit()


QTimer.singleShot(18000, step1)
app.exec()