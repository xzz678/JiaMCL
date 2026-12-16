"""网易云音乐（原生轻量版）：扫码登录 + 搜索 + 播放直链。

走 music.163.com 的明文 /api 接口（不加密），Cookie 用 DPAPI 加密存本地。
"""
import json
import time
import urllib.parse
import urllib.request
from http.cookiejar import Cookie, CookieJar

from .config import DATA_DIR
from .secure import decrypt, encrypt

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
AUTH_FILE = DATA_DIR / "netease_auth.txt"

_jar = CookieJar()
_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(_jar))
csrf = ""


def _headers():
    return {"User-Agent": UA, "Referer": "https://music.163.com/", "Accept": "*/*"}


def _cookies():
    return {c.name: c.value for c in _jar}


def _request(path: str, data=None, timeout=20) -> dict:
    url = "https://music.163.com/api/%s" % path
    if data:
        body = urllib.parse.urlencode(data).encode()
        req = urllib.request.Request(url, data=body, headers={
            **_headers(), "Content-Type": "application/x-www-form-urlencoded"})
    else:
        sep = "&" if "?" in url else "?"
        req = urllib.request.Request(url + sep + "csrf_token=" + csrf, headers=_headers())
    try:
        with _opener.open(req, timeout=timeout) as r:
            text = r.read().decode("utf-8", "ignore")
        return json.loads(text) if text.strip() else {"code": -1, "raw": ""}
    except Exception as e:  # noqa: BLE001
        return {"code": -1, "error": "%s: %s" % (type(e).__name__, e)}


def _mk_cookie(name, value):
    return Cookie(0, name, value, None, False, ".music.163.com", True, False,
                  "/", True, False, None, False, None, None, {})


def _save_auth(cookie_str: str):
    try:
        AUTH_FILE.write_text(encrypt(json.dumps(
            {"cookie": cookie_str, "csrf": csrf, "ts": int(time.time())})), "utf-8")
    except Exception:
        pass


def load_auth() -> bool:
    global csrf
    if not AUTH_FILE.exists():
        return False
    try:
        data = json.loads(decrypt(AUTH_FILE.read_text("utf-8")))
    except Exception:
        return False
    csrf = data.get("csrf") or ""
    for part in str(data.get("cookie") or "").split(";"):
        if "=" not in part:
            continue
        name, _, value = part.strip().partition("=")
        try:
            _jar.set_cookie(_mk_cookie(name, value))
        except Exception:
            pass
    return True


def logout():
    global csrf
    csrf = ""
    try:
        AUTH_FILE.unlink()
    except Exception:
        pass
    _jar.clear()


def qr_new():
    """申请扫码 unikey，返回 (key, 二维码内容)。"""
    d = _request("login/qrcode/unikey", {"type": 1})
    key = str(d.get("unikey") or "")
    if not key:
        raise RuntimeError("申请二维码失败: %s" % str(d)[:120])
    return key, "https://music.163.com/login?codekey=" + key


def qr_check(key: str) -> dict:
    """800 过期 / 801 等待 / 802 已扫待确认 / 803 成功。

    先用带时间戳的 GET（绕过 CDN 缓存），失败再回退 POST。
    """
    global csrf
    ts = int(time.time() * 1000)
    q = urllib.parse.urlencode({"type": 1, "key": key, "t": ts, "_t": ts,
                                "noCookie": "true"})
    d = _request("login/qrcode/client/login?" + q)
    code = int(d.get("code") or 0)
    if code <= 0:
        d = _request("login/qrcode/client/login",
                     {"key": key, "type": 1, "t": ts, "csrf_token": csrf})
        code = int(d.get("code") or 0)
    _log_qr(code, d)
    if code == 803:
        raw = d.get("cookie") or ""
        for part in raw.split(";"):
            if "=" not in part:
                continue
            name, _, value = part.strip().partition("=")
            try:
                _jar.set_cookie(_mk_cookie(name, value))
            except Exception:
                pass
        csrf = _cookies().get("__csrf", csrf) or csrf
        _save_auth(raw)
    return {"code": code, "message": d.get("message") or "",
            "nickname": (d.get("account") or {}).get("nickname") or ""}


def _log_qr(code, d):
    try:
        f = DATA_DIR / "qr_debug.log"
        line = "%s code=%s msg=%s keys=%s\n" % (
            time.strftime("%H:%M:%S"), code, d.get("message") or "",
            sorted([k for k in d.keys() if k != "message"])[:6])
        old = f.read_text("utf-8", "ignore") if f.exists() else ""
        f.write_text((old + line)[-6000:], "utf-8")
    except Exception:
        pass


def login_cookie(raw: str) -> dict:
    """手动粘贴 Cookie 登录（扫码确认不回来时的备用通道）。

    支持三种粘法：
      1. document.cookie 的 name=value; name=value 串
      2. 只粘 MUSIC_U 的值
      3. Netscape cookies.txt（curl / 浏览器导出，制表符分隔 7 列）
    """
    global csrf
    raw = (raw or "").strip()
    if raw.lower().startswith("cookie:"):
        raw = raw[7:].strip()

    pairs = {}
    for line in raw.replace("\r", "").split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith("#HttpOnly_"):
            line = line[len("#HttpOnly_"):]
        elif line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 7 and "=" not in parts[0]:
            name, value = parts[5].strip(), parts[6].strip()
            if name:
                pairs[name] = value
            continue
        for part in line.split(";"):
            part = part.strip()
            if "=" not in part:
                continue
            name, _, value = part.partition("=")
            name, value = name.strip(), value.strip()
            if name:
                pairs[name] = value

    if not pairs:
        if raw and "=" not in raw and "\t" not in raw:
            pairs = {"MUSIC_U": raw}
        else:
            raise RuntimeError("没读到 Cookie")
    if "MUSIC_U" not in pairs:
        raise RuntimeError("这段内容里没有 MUSIC_U，登录态不完整")

    for name, value in pairs.items():
        try:
            _jar.set_cookie(_mk_cookie(name, value))
        except Exception:
            pass
    csrf = pairs.get("__csrf", csrf)
    _save_auth("; ".join("%s=%s" % kv for kv in pairs.items()))
    info = user_info()
    return info


def user_info() -> dict:
    d = _request("w/nuser/account/get", {"csrf_token": csrf} if csrf else None)
    p = d.get("profile") or {}
    return {"nickname": p.get("nickname") or "", "userId": p.get("userId") or 0}


def is_logged_in() -> bool:
    try:
        return bool(user_info().get("nickname"))
    except Exception:
        return False


def search(keyword: str, limit: int = 30) -> list:
    q = urllib.parse.urlencode({"s": keyword, "type": 1, "limit": limit, "offset": 0})
    d = _request("search/get/web?" + q)
    songs = ((d.get("result") or {}).get("songs")) or []
    ids = [s.get("id") for s in songs if s.get("id")]
    covers = {}
    try:
        for s in song_detail(ids):
            al = s.get("al") or s.get("album") or {}
            covers[s.get("id")] = al.get("picUrl") or ""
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
    return out


def song_url(song_id, br: int = 128000) -> str:
    q = urllib.parse.urlencode({"ids": "[%s]" % song_id, "br": br})
    d = _request("song/enhance/player/url?" + q)
    data = d.get("data") or []
    return (data[0].get("url") or "") if data else ""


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


def playlists(uid: int) -> list:
    """账号歌单列表：我喜欢的音乐排最前，其余是自建/收藏。"""
    if not uid:
        return []
    d = _request("user/playlist?uid=%s&limit=100" % uid)
    out = []
    for p in d.get("playlist") or []:
        try:
            special = int(p.get("specialType") or 0)
        except Exception:
            special = 0
        out.append({
            "id": p.get("id"),
            "name": p.get("name") or "-",
            "count": p.get("trackCount") or 0,
            "special": special,
        })
    out.sort(key=lambda x: 0 if x["special"] == 5 else 1)
    return out


def playlist_songs(pid, limit: int = 500) -> list:
    d = _request("v6/playlist/detail?id=%s&n=%d&s=8" % (pid, int(limit)))
    return ((d.get("playlist") or {}).get("tracks")) or []


def lyric(song_id) -> str:
    """歌词（LRC 文本）。"""
    d = _request("song/lyric?id=%s&lv=1&kv=1&tv=-1" % song_id)
    return ((d.get("lrc") or {}).get("lyric")) or ""


try:                                  # 启动即恢复上次登录态
    load_auth()
except Exception:
    pass
