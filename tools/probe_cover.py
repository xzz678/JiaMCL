import sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import netease

for sid in (210049, 5257138, 1988093851):
    ids = "[" + str(sid) + "]"
    d = netease._request("song/detail?ids=" + urllib.parse.quote(ids, safe=""))
    songs = d.get("songs") or []
    print(sid, "->", d.get("code"), len(songs), (songs[0].get("al") or {}).get("picUrl") if songs else None)

# 专辑详情
d = netease._request("album/detail?id=512175")
print("album:", d.get("code"), (d.get("album") or {}).get("picUrl"), len(d.get("songs") or []))
