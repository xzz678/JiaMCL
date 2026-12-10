"""实例页 / 账号弹窗 / 崩溃弹窗预览。"""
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
    win.goto_page(1)
    pump(10)
    shot("instances")

    from ui.dialogs import AccountDialog, CrashDialog
    d = AccountDialog(win)
    d.setAttribute(Qt.WA_DontShowOnScreen, True)
    d.show()
    pump()
    d.grab().save(os.path.join(OUT, "accounts.png"))
    d.close()
    print("saved accounts")

    c = CrashDialog(win, {"items": [("Java 版本不对", "这个版本需要 Java 21，当前用的是 Java 8。"),
                                   ("内存不足", "分配了 2 GB，建议提到 4 GB 以上。")],
                          "path": r"C:\Users\x\AppData\Roaming\.minecraft\crash-reports\crash-1.txt"})
    c.setAttribute(Qt.WA_DontShowOnScreen, True)
    c.show()
    pump()
    c.grab().save(os.path.join(OUT, "crash.png"))
    c.close()
    print("saved crash")
    app.quit()


QTimer.singleShot(7000, step1)
app.exec()