import os, sys, traceback
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
app = QApplication([])
try:
    from ui.main_window import MainWindow
    w = MainWindow()
    w.show()
    print("window ok", w.size())
    # 切到资源页 -> 整合包 tab
    w.goto_page(3)
    cp = w.content
    idx = [k for k, _ in cp.TABS].index("modpacks")
    cp.switch(idx)
    print("tabs", cp.TABS, "current", cp.stack.currentIndex())
    # 设置页音乐卡
    sp = w.settings
    print("music chk", sp.music_chk.isChecked(), "vol", sp.music_vol.value())
    QTimer.singleShot(4000, app.quit)
    app.exec()
    print("rows", len(cp.modpacks.rows), "status", cp.modpacks.status.text())
except Exception:
    traceback.print_exc()
