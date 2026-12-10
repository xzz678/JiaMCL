import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from ui import theme as _theme

app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))
from ui.main_window import MainWindow

w = MainWindow()
w.show()

def go():
    for q in ("打开设置", "打开联机", "切到皮肤", "打开Java"):
        print(q, "->", w.ai_action(q))
    print("help ->", w.ai_action("你能做什么")[1])
    app.quit()

QTimer.singleShot(700, go)
app.exec()
