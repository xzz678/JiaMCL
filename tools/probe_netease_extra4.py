import sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import netease

uid = "8334630531"
ids = "[1988093851,347230]"
enc = urllib.parse.quote(ids, safe="")
print("enc ids:", enc)

for path in (
    "song/detail?ids=%s" % enc,
    "song/detail?ids=%s&csrf_token=" % enc,
    "likelist?uid=%s" % uid,
    "likelist?uid=%s&csrf_token=" % uid,
    "song/like?uid=%s" % uid,
    "v1/likelist?uid=%s" % uid,
    "playlist/my?limit=30",
    "user/playlist?uid=%s&limit=30" % uid,
):
    r = netease._request(path)
    pl = r.get("playlist")
    more = None
    if isinstance(pl, list):
        more = "list %d" % len(pl)
    print(path, "-> code", r.get("code"), "songs", len(r.get("songs") or []),
          "ids", len(r.get("ids") or []), more or "",
          sorted([k for k in r.keys() if k != "code"])[:5])
