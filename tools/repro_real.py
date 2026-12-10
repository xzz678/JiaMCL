"""真实窗口下复现：输入 e + 回车是否闪退。"""
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

app = QApplication(sys.argv)

from ui.ai_dialog import AIAssistantDialog
from ui.main_window import MainWindow

w = MainWindow()
w.show()

d = AIAssistantDialog(w)
d.show()
print("send button text:", repr(d.send_btn.text()), "visible:", d.send_btn.isVisible(),
      "size:", d.send_btn.size().toTuple(), "obj:", d.send_btn.objectName())
print("input geom:", d.input.geometry().getRect(), "dlg:", d.size().toTuple())

d.input.setFocus()
d.input.setText("e")
d.input.returnPressed.emit()
print("回车已触发")


def finish():
    print("history:", d.history)
    print("bots:", d.send_btn.text())
    app.quit()


QTimer.singleShot(6000, finish)
sys.exit(app.exec())
