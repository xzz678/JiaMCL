import re
import sys
import os
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.qqmusic import UA  # noqa: E402

H = {"User-Agent": UA, "Referer": "https://y.qq.com/"}


def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=20)\
        .read().decode("utf-8", "ignore")


for u in ("https://y.qq.com/n/ryqq/profile",
          "https://y.qq.com/wkframe/client/login.html",
          "https://y.qq.com/portal/wkframe/popup_login.html",
          "https://y.qq.com/wkframe/popup_login.html",
          "https://y.qq.com/portal/wkframe/login.html"):
    try:
        b = get(u)
    except Exception as e:  # noqa: BLE001
        print("ERR", u, e)
        continue
    print("==", u, len(b))
    for kw in ("微信", "qrconnect", "wkframe", "iframe"):
        hits = [m.start() for m in re.finditer(kw, b)][:3]
        for h in hits:
            print("   ", kw, "|", b[max(0, h - 140): h + 220].replace("\n", " ")[:330])
