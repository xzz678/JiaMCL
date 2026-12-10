import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402
from core import wechat  # noqa: E402

qq = QQMusic()
print("logged", qq.logged_in, "cookies", len(qq.cookies))
try:
    _, body = qq._request(wechat.QR_PAGE, headers={"Referer": "https://y.qq.com/"})
    text = body.decode("utf-8", "ignore")
    print("len", len(text))
    print(text[:700].replace("\n", " "))
    for pat in (r"uuid\s*[:=]\s*[\"']([\w\-]{8,})[\"']", r"uuid=([\w\-]{8,})",
                r"[\"']uuid[\"']\s*:\s*[\"']([\w\-]+)[\"']"):
        m = re.search(pat, text)
        print("pat", pat, "->", bool(m), m.group(1) if m else "")
except Exception as e:  # noqa: BLE001
    print("ERR", e)
