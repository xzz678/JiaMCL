import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import netease

cid = "1988093851"
for path in (
    "song/detail?ids=%s" % cid,
    "song/detail?ids=[%s]&csrf_token=" % cid,
    "v3/song/detail?ids=[%s]" % cid,
    "v6/playlist/detail?id=3778678",
    "v6/playlist/detail?id=3778678&n=30&s=0",
    "playlist/detail?id=3778678&n=30&s=0",
    "song/lyric?id=1988093851&lv=1&kv=1&tv=-1",
    "likelist?uid=8334630531",
):
    r = netease._request(path)
    keys = [k for k in r.keys() if k not in ("code", "message")]
    print(path, "-> code", r.get("code"), "keys", keys[:6],
          "| songs", len(r.get("songs") or []),
          "| tracks", len((r.get("playlist") or {}).get("tracks") or []),
          "| ids", len(r.get("ids") or []))
