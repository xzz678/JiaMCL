import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import UA  # noqa: E402

u = "https://y.gtimg.cn/music/wkframe/js/common/music.js"
req = urllib.request.Request(u, headers={"User-Agent": UA, "Referer": "https://y.qq.com/"})
b = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore")
print(len(b))
for m in re.finditer(r"([a-zA-Z_]{3,20})\s*[:=]\s*function", b):
    pass
hits = [m.start() for m in re.finditer("login", b, re.I)]
print("login hits", len(hits))
for i in hits[:10]:
    print("   ", b[max(0, i - 80): i + 160].replace("\n", " "))
