import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402

qq = QQMusic()
png = qq.fetch_qr()
print("qr bytes", len(png))
open(os.path.join(os.path.dirname(__file__), "qr_probe2.png"), "wb").write(png)
code, target, msg = qq.poll()
print("poll1:", code, msg)

songs = qq.search("周杰伦", 5)
print("search:", len(songs))
for x in songs[:5]:
    print("  ", x["name"], "|", x["singer"], "| vip", x["vip"])

if songs:
    url = qq.song_url(songs[0]["mid"])
    print("purl:", url[:120])
    if url:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            head = r.read(16)
        print("stream ok, first bytes:", head[:8])
print("logged_in:", qq.logged_in, "| name:", qq.display_name())
