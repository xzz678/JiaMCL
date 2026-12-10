import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
app = QApplication([])
from ui.main_window import MainWindow
w = MainWindow()
w.resize(1200, 780)
w.show()
w.goto_page(3)
cp = w.content
cp.switch([k for k, _ in cp.TABS].index("modpacks"))

def shot():
    w.grab().save(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\shot_modpacks.png")
    w.goto_page(7)
    w.settings.music_chk.setChecked(True)
    QTimer.singleShot(300, shot2)

def shot2():
    w.grab().save(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\shot_settings.png")
    app.quit()

QTimer.singleShot(4500, shot)
app.exec()
print("shots ok")
