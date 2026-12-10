import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication  # noqa: E402
app = QApplication(sys.argv)

from ui.music_native import NativeQQPage  # noqa: E402


class FakeWin:
    def show_toast(self, *a, **k):
        pass


page = NativeQQPage(FakeWin())
page.resize(900, 620)
page.show()
page.search.setText("起风了")
page.do_search()
for _ in range(40):
    app.processEvents()
    time.sleep(0.1)
page.grab().save("tools/shot_page.png")
print("ok", len(page.songs))
