import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import netease

d = netease._request("search/get/web?" + "s=%E5%91%A8%E6%9D%B0%E4%BC%A6&type=1&limit=3&offset=0")
s = d["result"]["songs"][0]
print("song keys:", sorted(s.keys()))
print("album:", s.get("album"))
print("artists:", [a.get("name") for a in s.get("artists") or []])

sid = s["id"]
print("lyric:", (netease._request("song/lyric?id=%s&lv=1&kv=1&tv=-1" % sid).get("lrc") or {}).get("lyric", "")[:60])

info = netease.user_info()
print("uid:", info)
if info.get("userId"):
    print("like ids:", netease._request("likelist?uid=%s" % info["userId"]).get("ids", [])[:5])

pl = netease._request("playlist/detail?id=3778678")
tracks = ((pl.get("playlist") or {}).get("tracks")) or []
print("hot tracks:", len(tracks), tracks[0].get("name") if tracks else None)
print("track keys:", sorted(tracks[0].keys())[:20] if tracks else None)
