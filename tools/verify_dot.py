"""验证悬浮按钮 + 回车发送 + 本地兜底。"""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

app = QApplication([])

from core import ai
from ui.ai_dialog import AIAssistantDialog
from ui.main_window import MainWindow

r = ai.chat([], "Java 版本用哪个")
print("本地兜底:", r.get("ok"), (r.get("text") or r.get("error"))[:80])

w = MainWindow()
w.resize(1180, 760)
w.show()
app.processEvents()
dot = getattr(w, "ai_dot", None)
print("悬浮按钮:", dot is not None, "size", dot.width() if dot else None, "pos", dot.pos() if dot else None)

# 拖动测试
if dot:
    start = dot.pos()
    ev = QMouseEvent(QMouseEvent.MouseButtonPress, dot.rect().center(),
                     dot.mapToGlobal(dot.rect().center()), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
    dot.mousePressEvent(ev)

# 截图看图标
if dot:
    dot.grab().save("tools/dot_check.png")
    print("dot 截图已存")

d = AIAssistantDialog(w)
d.show()
app.processEvents()
d.input.setText("内存给多少合适")
d.input.returnPressed.emit()
app.processEvents()
print("回车后 history:", len(d.history), "按钮:", d.send_btn.text())
