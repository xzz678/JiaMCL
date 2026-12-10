import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402
from core.wechat import WeChatLogin  # noqa: E402

qq = QQMusic()
wx = WeChatLogin(qq)
png = wx.fetch_qr()
print("wx uuid", wx.uuid, "png", len(png))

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
free = [i for i, s in enumerate(page.songs) if not s["vip"]]
page.play_index(free[0])
for i in range(10):
    for _ in range(10):
        app.processEvents()
        time.sleep(0.1)
    print(i, page.player.playbackState(), page.player.mediaStatus(),
          page.player.position(), page.player.errorString()[:60])
print("meta", page.now_meta.text())
