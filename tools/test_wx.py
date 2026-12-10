import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402
from core.wechat import WeChatLogin  # noqa: E402

qq = QQMusic()
wx = WeChatLogin(qq)
png = wx.fetch_qr()
print("uuid", wx.uuid, "png bytes", len(png))
open(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\wx_qr2.png", "wb").write(png)
print("poll ->", wx.poll())
print("finish(bad code) ->", wx.finish("code-FAKE000000000"))
