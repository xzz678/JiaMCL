import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])
from ui.main_window import MainWindow  # noqa: E402

w = MainWindow()
w.show()
sp = w.settings
print("dir  =", sp.music_dir.text())
print("hint =", sp.music_hint.text())
print("chk  =", sp.music_chk.isChecked())
sp.reset_music_dir()
print("reset=", sp.music_dir.text(), "|", sp.music_hint.text())
QTimer.singleShot(300, app.quit)
app.exec()
print("OK")