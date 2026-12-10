import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
app = QApplication([])
from ui import theme
from core.config import cfg
theme.set_theme("mint")
cfg["theme"] = "mint"
app.setStyleSheet(theme.QSS)
from ui.main_window import MainWindow
w = MainWindow()
w.resize(1200, 780)
w.show()
w.music.show()
w.music._dur = 100
w.music._pos = 42
QTimer.singleShot(2500, lambda: (
    w.grab().save(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\shot_mint.png"),
    print("name color:", w.sidebar.name_label.styleSheet()),
    app.quit()))
app.exec()
