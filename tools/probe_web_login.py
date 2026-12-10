import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.qqmusic import UA  # noqa: E402

urls = [
    "https://y.qq.com/",
    "https://y.qq.com/portal/profile.html",
    "https://y.qq.com/n/ryqq/profile",
    "https://y.qq.com/wkframe/client/login.html",
]

for u in urls:
    try:
        raw = urllib.request.urlopen(urllib.request.Request(
            u, headers={"User-Agent": UA}), timeout=20).read().decode("utf-8", "ignore")
    except Exception as e:  # noqa: BLE001
        print("ERR", u, e)
        continue
    print("==", u, len(raw))
    for kw in ("qrconnect", "wxLogin", "wxlogin", "wx_", "appid", "open.weixin"):
        for m in list(re.finditer(kw, raw))[:2]:
            seg = raw[max(0, m.start() - 160): m.start() + 320].replace("\n", " ")
            print("  ", kw, "->", seg[:420])
    # 找 require 的登录模块
    for m in re.finditer(r'(https?:)?//[^"\']*login[^"\']*\.js', raw):
        print("   JS:", m.group(0))
