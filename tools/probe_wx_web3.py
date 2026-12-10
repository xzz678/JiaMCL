import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.qqmusic import UA  # noqa: E402

H = {"User-Agent": UA, "Referer": "https://y.qq.com/"}


def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=20)\
        .read().decode("utf-8", "ignore")


p = get("https://y.qq.com/portal/profile.html")
print("== profile.html ==")
print(p[:1200])

idx = get("https://y.qq.com/")
js = re.findall(r'src="([^"]+\.js)"', idx)
js = [("https:" + u if u.startswith("//") else ("https://y.qq.com" + u if u.startswith("/") else u)) for u in js]
print("js count", len(js))
for u in js[:18]:
    try:
        b = get(u)
    except Exception:  # noqa: BLE001
        continue
    if "微信登录" in b or "qrconnect" in b:
        print("HIT", u, len(b))
        for m in list(re.finditer("qrconnect", b))[:2]:
            print("   ", b[max(0, m.start() - 260): m.start() + 300].replace("\n", " "))
        for m in list(re.finditer("微信登录", b))[:2]:
            print("   T", b[max(0, m.start() - 200): m.start() + 200].replace("\n", " "))
