import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["QT_QPA_PLATFORM"] = "windows"

from PySide6.QtWidgets import QApplication  # noqa: E402
app = QApplication(sys.argv)

from ui.music_native import NativeQQPage  # noqa: E402


class FakeWin:
    def show_toast(self, *a, **k):
        pass


page = NativeQQPage(FakeWin())
page.resize(1000, 700)
page.show()

print("direct search:", len(page.qq.search("起风了", 10)))

page.search.setText("起风了")
page.do_search()
for _ in range(80):
    app.processEvents()
    time.sleep(0.1)
print("ui songs:", len(page.songs), "| hint:", page.hint.text())
if not page.songs:
    sys.exit(0)

free = [i for i, s in enumerate(page.songs) if not s["vip"]]
print("free idx:", free[:5])
idx = free[0]
print("play:", page.songs[idx]["name"], page.songs[idx]["singer"])
page.play_index(idx)
for _ in range(150):
    app.processEvents()
    time.sleep(0.1)

pl = page.player
print("state:", pl.playbackState(), "| media:", pl.mediaStatus(),
      "| pos:", pl.position(), "/", pl.duration(), "| err:", pl.errorString())
print("meta:", page.now_meta.text())
