import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import UA  # noqa: E402

u = "https://y.qq.com/wkframe/client/login_success.html"
req = urllib.request.Request(u, headers={"User-Agent": UA})
body = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "ignore")
print(len(body))
print(body[:4000])
