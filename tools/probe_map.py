import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import UA  # noqa: E402

u = "https://y.gtimg.cn/music/wkframe/js/common/map.js"
b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}),
                           timeout=15).read().decode("utf-8", "ignore")
print(b[:3000])
