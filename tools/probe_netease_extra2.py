import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import netease

print("auth loaded:", netease.load_auth())
print("user:", netease.user_info())

# 封面：song/detail
d = netease._request("song/detail?ids=[%s]" % 1988093851)
print("detail code", d.get("code"), "songs", len(d.get("songs") or []))
if d.get("songs"):
    s = d["songs"][0]
    print("al:", s.get("al"), "ar:", [a.get("name") for a in s.get("ar") or []])

# 热歌榜几种写法
for path in ("playlist/detail?id=3778678",
             "toplist/detail",
             "playlist/detail?ids=[3778678]",
             "playlist/track/all?id=3778678&limit=30"):
    r = netease._request(path)
    pl = r.get("playlist") or {}
    print(path, "->", r.get("code"), "tracks", len(pl.get("tracks") or []),
          "| songs", len(r.get("songs") or []))
