import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
from PySide6.QtWidgets import QApplication, QPushButton
from PySide6.QtCore import QTimer
app = QApplication([])
from ui.main_window import MainWindow
w = MainWindow(); w.resize(1200, 780); w.show()
w.goto_page(3)
cp = w.content
cp.switch([k for k, _ in cp.TABS].index("modpacks"))

def dump():
    mp = cp.modpacks
    print("page", mp.geometry(), "scrollview", mp.scroll.viewport().width(),
          "container", mp.container.width(), mp.container.minimumSizeHint())
    for i in range(min(2, mp.list_lay.count())):
        it = mp.list_lay.itemAt(i)
        wd = it.widget()
        if wd is None:
            continue
        print("row", i, wd.geometry(), wd.minimumSizeHint(), wd.sizeHint())
        for b in wd.findChildren(QPushButton):
            print("   btn", b.text(), b.geometry(), b.isVisible())
    app.quit()

QTimer.singleShot(4500, dump)
app.exec()
