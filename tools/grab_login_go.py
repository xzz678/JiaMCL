import io
import re
import urllib.request

u = "https://raw.githubusercontent.com/guohuiyuan/music-lib/main/qq/login.go"
raw = urllib.request.urlopen(u, timeout=20).read().decode("utf-8", "ignore")
io.open(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\login_go.txt",
       "w", encoding="utf-8").write(raw)
i = raw.find("func fetchQQWXLoginCookies")
print(raw[i:i + 2600])
