import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import UA  # noqa: E402

for u in ("http://y.qq.com/wkframe/client/login.html",
          "https://y.qq.com/wkframe/client/login.html",
          "https://y.qq.com/m/client/login/index.html"):
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        body = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "ignore")
        print("==", u, len(body))
        print(body[:1200].replace("\n", " "))
        for m in re.finditer(r"(https?://[\w./?=&%:+-]{20,140})", body):
            s = m.group(1)
            if any(k in s for k in ("wx", "login", "qr", "open.weixin")):
                print("   URL:", s)
    except Exception as e:  # noqa: BLE001
        print("ERR", u, e)
