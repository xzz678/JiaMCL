import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402

qq = QQMusic()
rows = qq.search("起风了", 15)
print("rows", len(rows))
for r in rows[:6]:
    print(f"  {r['mid']} | {r['name']} | {r['singer']} | vip={r['vip']} | url={qq.song_url(r['mid'])[:80]}")

free = [r for r in rows if not r["vip"]]
if free:
    u = qq.song_url(free[0]["mid"])
    print("try stream:", u[:90])
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Range": "bytes=0-15"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            print("http", resp.getcode(), resp.read(16))
    except Exception as e:  # noqa: BLE001
        print("stream err", e)
