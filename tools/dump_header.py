import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication  # noqa: E402
app = QApplication(sys.argv)

from ui.main_window import MainWindow  # noqa: E402

win = MainWindow()
win.resize(1180, 760)
win.show()
win.goto_page(4)
page = win.music_page
for _ in range(10):
    app.processEvents()
    time.sleep(0.05)

for w in page.findChildren(type(page.search)):
    print("lineedit", w.geometry(), w.isVisible())

from PySide6.QtWidgets import QPushButton, QLabel  # noqa: E402

for w in page.findChildren(QPushButton):
    print("button", repr(w.text()), w.geometry(), w.isVisible(), w.objectName())
for w in page.findChildren(QLabel):
    if "音乐" in w.text():
        print("label", repr(w.text()), w.geometry(), w.isVisible(), w.objectName())
