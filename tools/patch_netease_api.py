import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

p = ROOT / "core" / "netease.py"
t = p.read_text("utf-8")

# 1) search 里补封面 + 专辑名（用 song/detail 批量取 al.picUrl）
old_search = '''    songs = ((d.get("result") or {}).get("songs")) or []
    out = []
    for s in songs:
        artists = " / ".join(a.get("name", "") for a in (s.get("artists") or []))
        out.append({
            "id": s.get("id"),
            "name": s.get("name") or "",
            "artists": artists,
            "album": (s.get("album") or {}).get("name") or "",
            "duration": s.get("duration") or 0,
        })
    return out'''
new_search = '''    songs = ((d.get("result") or {}).get("songs")) or []
    ids = [s.get("id") for s in songs if s.get("id")]
    covers = {}
    try:
        for s in song_detail(ids):
            covers[s.get("id")] = ((s.get("al") or {}).get("picUrl")) or ""
    except Exception:
        pass
    out = []
    for s in songs:
        artists = " / ".join(a.get("name", "") for a in (s.get("artists") or []))
        out.append({
            "id": s.get("id"),
            "name": s.get("name") or "",
            "artists": artists,
            "album": (s.get("album") or {}).get("name") or "",
            "duration": s.get("duration") or 0,
            "cover": covers.get(s.get("id"), ""),
        })
    return out'''
assert old_search in t
t = t.replace(old_search, new_search)

extra = '''


def song_detail(ids) -> list:
    """批量取歌曲详情（含 al.picUrl 封面）。ids 必须 URL 编码成 %5B..%5D。"""
    if not ids:
        return []
    ids_s = "[" + ",".join(str(i) for i in ids) + "]"
    d = _request("song/detail?ids=" + urllib.parse.quote(ids_s, safe=""))
    return d.get("songs") or []


def hot_tracks(limit: int = 30) -> list:
    """热歌榜（默认前 30 首）。"""
    d = _request("v6/playlist/detail?id=3778678&n=%d&s=0" % int(limit))
    return ((d.get("playlist") or {}).get("tracks")) or []


def like_songs(uid: int, limit: int = 200) -> list:
    """同步手机上的「我喜欢的音乐」歌单。"""
    if not uid:
        return []
    d = _request("user/playlist?uid=%s&limit=50" % uid)
    pls = d.get("playlist") or []
    target = None
    for p in pls:
        if int(p.get("specialType") or 0) == 5:
            target = p
            break
    if target is None:
        for p in pls:
            if "喜欢" in (p.get("name") or ""):
                target = p
                break
    if target is None:
        return []
    d2 = _request("v6/playlist/detail?id=%s&n=%d&s=0" % (target.get("id"), int(limit)))
    return ((d2.get("playlist") or {}).get("tracks")) or []


def lyric(song_id) -> str:
    """歌词（LRC 文本）。"""
    d = _request("song/lyric?id=%s&lv=1&kv=1&tv=-1" % song_id)
    return ((d.get("lrc") or {}).get("lyric")) or ""


try:                                  # 启动即恢复上次登录态
    load_auth()
except Exception:
    pass
'''
p.write_text(t + extra, "utf-8")
print("netease extended")
