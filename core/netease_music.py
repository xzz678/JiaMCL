"""网易云音乐后端：给 NativeQQPage 提供与 QQMusic 相同的接口。"""
from . import netease


def _row(song: dict) -> dict:
    return {
        "mid": str(song.get("id") or ""),
        "name": song.get("name") or song.get("title") or "-",
        "singer": " / ".join(a.get("name", "") for a in (song.get("ar") or song.get("artists") or [])) or
                  (song.get("artists") if isinstance(song.get("artists"), str) else ""),
        "album": ((song.get("al") or {}).get("name")) or (song.get("album") or {}).get("name") or "",
        "albummid": ((song.get("al") or {}).get("picUrl")) or song.get("cover") or "",
        "vip": 0,
    }


class NeteaseMusic:
    def __init__(self):
        self._nick = ""
        self._uid = 0

    # ---------- 登录态
    def _sync(self):
        try:
            info = netease.user_info()
            self._nick = info.get("nickname") or ""
            self._uid = int(info.get("userId") or 0)
        except Exception:
            pass
        return self._nick

    @property
    def logged_in(self) -> bool:
        netease.load_auth()
        return bool(self._sync())

    def display_name(self) -> str:
        self._sync()
        return self._nick or "网易云"

    def logout(self):
        netease.logout()
        self._nick = ""
        self._uid = 0

    def refresh_name(self):
        self._nick = ""
        self._sync()

    # ---------- 内容
    def search(self, keyword: str, limit: int = 30) -> list:
        out = []
        for s in netease.search(keyword, limit):
            out.append({
                "mid": str(s.get("id") or ""),
                "name": s.get("name") or "-",
                "singer": s.get("artists") or "",
                "album": s.get("album") or "",
                "albummid": s.get("cover") or "",
                "vip": 0,
            })
        return out

    def recommend(self) -> list:
        return [_row(s) for s in netease.hot_tracks(30)]

    def like_songs(self) -> list:
        self._sync()
        netease.load_auth()
        self._sync()
        return [_row(s) for s in netease.like_songs(self._uid)]

    def playlists(self) -> list:
        self._sync()
        netease.load_auth()
        self._sync()
        if not self._uid:
            return []
        return netease.playlists(self._uid)

    def playlist_songs(self, pid) -> list:
        return [_row(s) for s in netease.playlist_songs(pid)]

    def song_url(self, mid: str) -> str:
        try:
            return netease.song_url(int(mid))
        except Exception:
            return ""

    def lyric(self, mid: str) -> str:
        try:
            return netease.lyric(int(mid))
        except Exception:
            return ""
