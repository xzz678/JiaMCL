"""离屏验证 1.6.6 AI 助手。"""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from core import ai
from core.config import VERSION

print("VERSION:", VERSION)

r = ai.translate("Sodium is a rendering engine replacement that greatly improves frame rates.")
print("translate:", r.get("ok"), (r.get("text") or r.get("error"))[:100])

r2 = ai.chat([], "你好")
print("chat:", r2.get("ok"), (r2.get("text") or r2.get("error"))[:100])

r3 = ai.help_launch("java.lang.UnsupportedClassVersionError")
print("help:", r3.get("ok"), (r3.get("text") or r3.get("error"))[:100])

app = QApplication([])
from ui.ai_dialog import AIAssistantDialog
from ui.main_window import MainWindow

w = MainWindow()
w.show()
app.processEvents()
print("ai_btn:", hasattr(getattr(w, "titlebar", None), "ai_btn"))

d = AIAssistantDialog(w)
d.show()
app.processEvents()
d.send("Java 版本选哪个？")
app.processEvents()
print("dialog size:", d.width(), d.height(), "history:", len(d.history))
