"""QQ 音乐原生客户端（不依赖内嵌浏览器）。

登录：QQ 互联网页版二维码（ptqrshow → ptqrlogin 轮询 → 换 Cookie）
搜索：c.y.qq.com 旧版搜索接口（免签名）
播放：musicu.fcg 的 vkey.GetVkeyServer 取 mp3 直链（游客也能拿免费歌）

Cookie 用 DPAPI 加密存在本地数据目录。
"""
import html
import json
import random
import re
import threading
import time
import urllib.parse
import urllib.request

from .config import DATA_DIR
from .secure import decrypt, encrypt

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")

APPID = "716027609"
DAID = "383"

QR_URL = ("https://ssl.ptlogin2.qq.com/ptqrshow?appid=716027609&e=2&l=M&s=3&d=72&v=4"
          "&t={t}&daid=383&pt_3rd_aid=100497308&ptlang=2052&js_ver=10233&js_type=1"
          "&login_sig=&u1=https%3A%2F%2Fgraph.qq.com%2Foauth2.0%2Flogin")

POLL_URL = ("https://ssl.ptlogin2.qq.com/ptqrlogin?u1=https%3A%2F%2Fgraph.qq.com%2Foauth2.0%2Flogin"
            "&ptqrtoken={token}&ptredirect=0&h=1&t=1&g=1&from_ui=1&ptlang=2052"
            "&action=0-0-{t2}&js_ver=10233&js_type=1&login_sig=&pt_uistyle=40"
            "&aid=716027609&daid=383&pt_3rd_aid=100497308&has_onekey=1")

AUTH_FILE = DATA_DIR / "qqmusic_auth.txt"


def html_unescape(text: str) -> str:
    """QQ 音乐接口返回的歌词是 HTML 实体（&#10; 换行等）。"""
    t = text or ""
    t = t.replace("&#10;", "\n").replace("&nbsp;", " ").replace("&amp;", "&")
    return html.unescape(t)


def hash33(text: str) -> int:
    """ptqrtoken 算法：e = e*33 + char，最后取 31 位。"""
    e = 0
    for ch in text or "":
        e = (e << 5) + e + ord(ch)
    return e & 0x7fffffff


def _parse_cookie_line(line: str):
    pair = (line or "").split(";", 1)[0]
    if "=" not in pair:
        return None, None
    k, v = pair.split("=", 1)
    return k.strip(), v.strip()


_QR_RE = re.compile(r"ptuiCB\((.*?)\)", re.S)


class QQMusic:
    def __init__(self):
        self.cookies = {}
        self.nickname = ""
        self._qrsig = ""
        self._lock = threading.RLock()
        self._load()

    # ---------------- 会话与持久化
    def _load(self):
        try:
            raw = AUTH_FILE.read_text("utf-8")
            data = json.loads(decrypt(raw.strip()))
            if isinstance(data, dict):
                self.cookies = dict(data.get("cookies") or {})
                self.nickname = str(data.get("nickname") or "")
        except Exception:
            pass

    def save(self):
        try:
            payload = json.dumps({"cookies": self.cookies, "nickname": self.nickname},
                                 ensure_ascii=False)
            AUTH_FILE.write_text(encrypt(payload), "utf-8")
        except Exception:
            pass

    def logout(self):
        self.cookies = {}
        self.nickname = ""
        try:
            if AUTH_FILE.exists():
                AUTH_FILE.unlink()
        except Exception:
            pass

    def _cookie_header(self):
        if not self.cookies:
            return ""
        return "; ".join(f"{k}={v}" for k, v in self.cookies.items())

    def _request(self, url, headers=None, timeout=15):
        hdr = {"User-Agent": UA, "Accept": "*/*",
               "Accept-Language": "zh-CN,zh;q=0.9"}
        if headers:
            hdr.update(headers)
        with self._lock:
            ck = self._cookie_header()
        if ck:
            hdr["Cookie"] = ck
        req = urllib.request.Request(url, headers=hdr)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            with self._lock:
                for line in (resp.headers.get_all("Set-Cookie") or []):
                    k, v = _parse_cookie_line(line)
                    if k:
                        self.cookies[k] = v
            return resp.getcode(), resp.read()

    # ---------------- 登录状态
    @property
    def logged_in(self) -> bool:
        return bool(self.cookies.get("qqmusic_key") or self.cookies.get("qm_keyst"))

    @property
    def uin(self) -> str:
        u = str(self.cookies.get("uin") or "")
        return u[1:] if u.startswith("o") else u

    def display_name(self) -> str:
        if self.logged_in:
            return self.nickname or (f"QQ {self.uin}" if self.uin else "已登录")
        return "未登录"

    # ---------------- 扫码登录
    def fetch_qr(self) -> bytes:
        _, body = self._request(
            QR_URL.format(t="%.6f" % time.time()),
            headers={"Referer": "https://xui.ptlogin2.qq.com/"})
        self._qrsig = self.cookies.get("qrsig") or ""
        return body

    def poll(self):
        """返回 (状态码, 跳转地址, 提示)。66 未扫 / 67 待确认 / 65 失效 / 0 成功。"""
        if not self._qrsig:
            return "65", "", "二维码已失效"
        url = POLL_URL.format(token=hash33(self._qrsig), t2=int(time.time() * 1000))
        try:
            _, body = self._request(url, headers={"Referer": "https://xui.ptlogin2.qq.com/"})
        except Exception as e:  # noqa: BLE001
            return "-1", "", f"网络异常：{e}"
        text = body.decode("utf-8", "ignore")
        m = _QR_RE.search(text)
        if not m:
            return "-1", "", "无法解析登录响应"
        parts = [p.strip().strip("'") for p in m.group(1).split(",")]
        code = parts[0] if parts else "-1"
        target = parts[2] if len(parts) > 2 else ""
        msg = parts[4] if len(parts) > 4 else ""
        if code == "0" and target:
            self._finish_login(target)
            if len(parts) > 5:
                self.nickname = parts[5]
            self.save()
        return code, target, msg

    def _finish_login(self, target):
        """落地 Cookie：跳转一次拿 p_skey，再进 QQ 音乐首页换 qqmusic_key。"""
        try:
            self._request(target, headers={"Referer": "https://xui.ptlogin2.qq.com/"})
        except Exception:
            pass
        for url in ("https://y.qq.com/portal/profile.html",
                    "https://y.qq.com/",
                    "https://u.y.qq.com/cgi-bin/musicu.fcg?format=json&data=%7B%22comm%22%3A%7B%22uin%22%3A%220%22%2C%22format%22%3A%22json%22%7D%7D"):
            try:
                self._request(url, headers={"Referer": "https://y.qq.com/"})
            except Exception:
                continue

    # ---------------- 搜索
    def search(self, keyword: str, limit: int = 30) -> list:
        q = urllib.parse.urlencode({"w": keyword, "format": "json", "n": limit,
                                    "p": 1, "cr": 1, "t": 0, "new_json": 0,
                                    "platform": "yqq.json", "needNewCode": 0})
        body = b""
        for base in ("https://c.y.qq.com/soso/fcgi-bin/search_for_qq_cp?",
                     "https://c.y.qq.com/soso/fcgi-bin/client_search_cp?"):
            for attempt in range(3):
                try:
                    _, body = self._request(base + q, headers={"Referer": "https://y.qq.com/"})
                    break
                except Exception:
                    body = b""
                    time.sleep(0.3 + 0.2 * attempt)
            if body:
                break
        if not body:
            return []
        try:
            data = json.loads(body.decode("utf-8", "ignore"))
        except Exception:
            return []
        songs = (data.get("data") or {}).get("song") or {}
        out = []
        for item in songs.get("list") or []:
            singers = " / ".join((s or {}).get("name", "") for s in (item.get("singer") or []))
            pay = item.get("pay") or {}
            mid = item.get("songmid") or item.get("mid") or ""
            name = item.get("songname") or item.get("title") or item.get("name") or ""
            payplay = pay.get("payplay", pay.get("pay_play", 0))
            album = item.get("albumname") or ""
            albummid = item.get("albummid") or ""
            if isinstance(item.get("album"), dict):
                album = item["album"].get("name") or album
                albummid = item["album"].get("mid") or albummid
            out.append({
                "mid": mid,
                "name": name.strip(),
                "singer": singers,
                "album": album,
                "albummid": albummid,
                "seconds": int(item.get("interval") or 0),
                "vip": bool(payplay or pay.get("price") or pay.get("price_track")),
            })
        return out

    # ---------------- 推荐（热歌榜，进音乐页自动加载）
    def recommend(self, limit: int = 30) -> list:
        url = ("https://c.y.qq.com/v8/fcg-bin/fcg_v8_toplist_cp.fcg?topid=26"
               "&format=json&page=detail&tpl=3&type=top&song_begin=0"
               f"&song_num={int(limit)}&inCharset=utf8&outCharset=utf-8")
        try:
            _, body = self._request(url, headers={"Referer": "https://y.qq.com/"})
            data = json.loads(body.decode("utf-8", "ignore"))
        except Exception:
            return []
        out = []
        for row in data.get("songlist") or []:
            it = row.get("data") or row
            if not isinstance(it, dict):
                continue
            mid = it.get("songmid") or ""
            if not mid:
                continue
            singers = " / ".join((s or {}).get("name", "") for s in (it.get("singer") or []))
            out.append({
                "mid": mid,
                "name": (it.get("songname") or "").strip(),
                "singer": singers,
                "album": it.get("albumname") or "",
                "albummid": it.get("albummid") or "",
                "seconds": int(it.get("interval") or 0),
                "vip": False,
            })
        return out

    # ---------------- 账号「我喜欢」歌单（需登录）
    def _user_diss(self, size=120) -> list:
        uin = self.uin
        q = urllib.parse.urlencode({
            "hostuin": uin, "uin": uin, "g_tk": 5381, "format": "json",
            "inCharset": "utf8", "outCharset": "utf-8", "notice": 0,
            "platform": "yqq.json", "needNewCode": 1, "sin": 0, "size": size,
            "new_format": 1,
        })
        _, body = self._request(
            "https://c.y.qq.com/rsc/fcgi-bin/fcg_user_created_diss?" + q,
            headers={"Referer": "https://y.qq.com/"})
        data = json.loads(body.decode("utf-8", "ignore"))
        if isinstance(data, dict):
            if isinstance(data.get("disslist"), list):
                return data["disslist"]
            inner = data.get("data") or {}
            if isinstance(inner, dict) and isinstance(inner.get("disslist"), list):
                return inner["disslist"]
        return []

    def _diss_songs(self, dissid, limit=300) -> list:
        q = urllib.parse.urlencode({
            "type": 1, "json": 1, "utf8": 1, "onlysong": 0, "new_format": 1,
            "disstid": dissid, "g_tk": 5381, "loginUin": self.uin, "hostUin": 0,
            "format": "json", "inCharset": "utf8", "outCharset": "utf-8",
            "notice": 0, "platform": "yqq.json", "needNewCode": 0,
        })
        _, body = self._request(
            "https://c.y.qq.com/qzone/fcg-bin/fcg_ucc_getcdinfo_byids_cp.fcg?" + q,
            headers={"Referer": "https://y.qq.com/"})
        data = json.loads(body.decode("utf-8", "ignore"))
        cdlist = (data.get("cdlist") if isinstance(data, dict) else None) or []
        out = []
        for cd in cdlist[:1]:
            for it in (cd.get("songlist") or [])[:limit]:
                mid = it.get("songmid") or it.get("mid") or ""
                if not mid:
                    continue
                singers = " / ".join((s or {}).get("name", "")
                                     for s in (it.get("singer") or []))
                album = it.get("albumname") or ""
                albummid = it.get("albummid") or ""
                if isinstance(it.get("album"), dict):
                    album = it["album"].get("name") or album
                    albummid = it["album"].get("mid") or albummid
                out.append({
                    "mid": mid,
                    "name": (it.get("name") or it.get("songname") or "").strip(),
                    "singer": singers,
                    "album": album,
                    "albummid": albummid,
                    "seconds": int(it.get("interval") or 0),
                    "vip": False,
                })
        return out

    def liked_songs(self, limit=300) -> list:
        """同步账号里的「我喜欢」歌单；找不到歌单返回空列表。"""
        if not self.logged_in:
            raise RuntimeError("还没登录 QQ 音乐")
        dissid = ""
        for d in self._user_diss():
            name = str(d.get("diss_name") or d.get("dissname") or "").strip()
            if name == "我喜欢" or "喜欢" in name:
                dissid = str(d.get("tid") or d.get("dissid") or "")
                break
        if not dissid:
            # 兜底：部分账号喜欢歌单固定 id 为 201
            dissid = "201"
        return self._diss_songs(dissid, limit)

    def playlists(self) -> list:
        """账号里能读的自建歌单（QZone 那个没有 tid，跳过）。"""
        out = []
        for d in self._user_diss():
            name = str(d.get("diss_name") or "").strip()
            tid = str(d.get("tid") or "")
            if not name or not tid or tid == "0":
                continue
            try:
                cnt = int(d.get("song_cnt") or 0)
            except Exception:
                cnt = 0
            out.append({"id": tid, "name": name, "count": cnt})
        return out

    def playlist_songs(self, dissid, limit=300) -> list:
        return self._diss_songs(str(dissid), limit)

    # ---------------- 歌词
    def lyric(self, songmid: str) -> str:
        """取 LRC 文本（免登录）。失败返回空串。"""
        if not songmid:
            return ""
        q = urllib.parse.urlencode({"songmid": songmid, "format": "json",
                                    "nobase64": 1, "g_tk": 5381,
                                    "loginUin": 0, "hostUin": 0,
                                    "inCharset": "utf8", "outCharset": "utf-8",
                                    "notice": 0, "platform": "yqq.json",
                                    "needNewCode": 0})
        try:
            _, body = self._request(
                "https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg?" + q,
                headers={"Referer": "https://y.qq.com/portal/player.html"})
        except Exception:
            return ""
        try:
            data = json.loads(body.decode("utf-8", "ignore"))
            text = data.get("lyric") or ""
        except Exception:
            return ""
        return html_unescape(text)

    # ---------------- 播放直链
    def song_url(self, songmid: str) -> str:
        if not songmid:
            return ""
        uin = self.uin or "0"
        guid = str(random.randint(10 ** 9, 10 ** 10 - 1))
        payload = {
            "req_0": {"module": "vkey.GetVkeyServer", "method": "CgiGetVkey",
                      "param": {"guid": guid, "songmid": [songmid], "songtype": [0],
                                "uin": uin, "loginflag": 1, "platform": "20"}},
            "comm": {"uin": int(uin) if uin.isdigit() else 0, "format": "json",
                     "ct": 24, "cv": 0},
        }
        url = ("https://u.y.qq.com/cgi-bin/musicu.fcg?data="
               + urllib.parse.quote(json.dumps(payload, separators=(",", ":"))))
        _, body = self._request(url, headers={"Referer": "https://y.qq.com/"})
        try:
            data = json.loads(body.decode("utf-8", "ignore"))
            info = ((data.get("req_0") or {}).get("data") or {}).get("midurlinfo") or []
            if not info:
                return ""
            purl = info[0].get("purl") or ""
            if not purl:
                return ""
            sip = ((data.get("req_0") or {}).get("data") or {}).get("sip") or []
            base = sip[0] if sip else "https://dl.stream.qqmusic.qq.com/"
            return base + purl
        except Exception:
            return ""
