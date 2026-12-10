"""离屏验证 1.6.5：内置地址、设置页显示、更新检查。"""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from core.config import VERSION, DEFAULT_SERVER_BASE, cfg

app = QApplication([])

print("VERSION:", VERSION)
print("DEFAULT_SERVER_BASE:", DEFAULT_SERVER_BASE)
print("cfg server_base:", cfg.get("server_base"))

from ui.main_window import MainWindow

w = MainWindow()
w.show()
app.processEvents()

print("settings field text:", w.settings.server_base.text())
print("placeholder:", w.settings.server_base.placeholderText())
print("account btn exists:", hasattr(w, "account_btn"))
print("title:", w.windowTitle())
