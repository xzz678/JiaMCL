import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import UA  # noqa: E402

urls = ["https://y.qq.com/wkframe/js/common/music.js",
        "https://y.gtimg.cn/music/wkframe/js/common/mod.js",
        "https://y.gtimg.cn/music/wkframe/js/common/map.js"]
for u in urls:
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA, "Referer": "https://y.qq.com/"})
        b = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore")
        print("==", u, len(b), "wxLogin" in b)
        for m in re.finditer(r"(musicu\.fcg|LoginCgi|login_cgi|wxlogin|wx_login)", b):
            print("   ", b[max(0, m.start() - 120): m.start() + 200].replace("\n", " ")[:320])
    except Exception as e:  # noqa: BLE001
        print("ERR", u, e)
