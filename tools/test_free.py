import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402

qq = QQMusic()
for kw in ("起风了", "孤勇者", "海阔天空", "后来"):
    songs = qq.search(kw, 6)
    free = [s for s in songs if not s["vip"]]
    print(kw, "total", len(songs), "free", len(free))
    for s in free[:2]:
        u = qq.song_url(s["mid"])
        ok = False
        if u:
            try:
                with urllib.request.urlopen(
                        urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}),
                        timeout=15) as r:
                    head = r.read(8)
                    ok = bool(head)
            except Exception as e:
                print("   stream err", e)
        print("   ", s["name"], "|", s["singer"], "| url" if ok else "| 无直链")
