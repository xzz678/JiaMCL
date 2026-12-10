"""复现 AI 页回车报错。"""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
app = QApplication([])

from ui.ai_dialog import AIAssistantDialog
from ui.main_window import MainWindow

w = MainWindow()
w.show()
app.processEvents()

d = AIAssistantDialog(w)
d.show()
app.processEvents()

d.input.setText("Fabric 和 Forge 有什么区别？")
d.input.returnPressed.emit()
app.processEvents()
print("第1次回车后 history:", len(d.history), "busy btn:", d.send_btn.text())

d.input.setText("Java 版本怎么选")
d.send()          # 模拟点发送
app.processEvents()
print("第2次发送后 history:", len(d.history))
print("OK no exception")
