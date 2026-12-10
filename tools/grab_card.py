import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel,  # noqa: E402
                               QPushButton, QVBoxLayout, QWidget)

app = QApplication(sys.argv)

from ui import theme  # noqa: E402

theme.set_theme(theme.current_name() if hasattr(theme, "current_name") else "mint")
print("app qss len", len(app.styleSheet() or ""))
print("ink", getattr(theme, "INK", None), "PRIMARY", theme.PRIMARY)

w = QWidget()
w.resize(700, 120)
vl = QVBoxLayout(w)
card = theme.Card()
bl = QHBoxLayout(card)
lb = theme.label("QQ 音乐中文", "H2")
bl.addWidget(lb)
bb = QPushButton("搜索")
bb.setObjectName("Primary")
bl.addWidget(bb)
vl.addWidget(card)
w.show()
for _ in range(20):
    app.processEvents()
    time.sleep(0.05)
w.grab().save(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\grab_card3.png")
print("done")
