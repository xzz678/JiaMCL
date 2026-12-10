import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.qqmusic import UA  # noqa: E402

raw = urllib.request.urlopen(urllib.request.Request(
    "https://y.qq.com/", headers={"User-Agent": UA}), timeout=20).read().decode("utf-8", "ignore")
print("len", len(raw))
for kw in ("微信", "wechat", "wx.", "登录"):
    hits = [m.start() for m in re.finditer(kw, raw)][:6]
    print(kw, len(hits))
    for h in hits:
        print("   ", raw[max(0, h - 120): h + 220].replace("\n", " ")[:340])

# 登录弹窗页（新版）
for u in ("https://y.qq.com/n/ryqq/login", "https://y.qq.com/portal/login.html"):
    try:
        b = urllib.request.urlopen(urllib.request.Request(
            u, headers={"User-Agent": UA}), timeout=20).read().decode("utf-8", "ignore")
        print("==", u, len(b), "微信" in b, "qrconnect" in b)
        for m in list(re.finditer("qrconnect", b))[:2]:
            print("   ", b[max(0, m.start() - 200): m.start() + 260].replace("\n", " "))
    except Exception as e:  # noqa: BLE001
        print("ERR", u, e)
