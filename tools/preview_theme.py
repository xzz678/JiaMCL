"""四套主题各截一张设置页，用来检查切换是否彻底。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ui import theme  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preview")
os.makedirs(OUT, exist_ok=True)

app = QApplication(sys.argv)
f = QFont("Microsoft YaHei UI")
f.setPointSize(9)
app.setFont(f)
app.setStyleSheet(theme.QSS)

win = MainWindow()
win.setAttribute(Qt.WA_DontShowOnScreen, True)
win.show()
app.processEvents()

for key, _label in theme.theme_names():
    theme.set_theme(key)
    win.retheme()
    win.goto_page(4)
    app.processEvents()
    win.grab().save(os.path.join(OUT, f"theme_{key}.png"))
    print("saved", key)

theme.set_theme("sakura")
app.quit()