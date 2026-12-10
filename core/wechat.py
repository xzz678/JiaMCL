"""微信扫码登录 QQ 音乐（网页版 wx_redirect 通道）。

流程：
1. open.weixin.qq.com/connect/qrconnect 取 uuid → 换二维码图片
2. 长轮询 lp.open.weixin.qq.com/connect/l/qrconnect
   408 未扫 / 404 已扫待确认 / 405 已确认（带回 wx_code） / 402 失效
3. 拿 wx_code 调 musicu.fcg 的 music.login.LoginServer / Login
   （param: strAppid + code），返回里直接带 musickey / musicid，
   同时响应 Set-Cookie 里也有 qqmusic_key / qm_keyst。
"""
import json
import re
import time
import urllib.request

from .qqmusic import UA

APPID = "wx48db31d50e334801"
REDIRECT = ("https://y.qq.com/portal/wx_redirect.html?login_type=2"
            "&surl=https://y.qq.com/")
CSS = "https://y.qq.com/mediastyle/music_v17/src/css/popup_wechat.css#wechat_redirect"

LOGIN_API = "https://u.y.qq.com/cgi-bin/musicu.fcg"
LOGIN_API_BACKUPS = ("https://szu.y.qq.com/cgi-bin/musicu.fcg",
                     "https://shu.y.qq.com/cgi-bin/musicu.fcg")

_UUID_RES = (re.compile(r"connect/l/qrconnect\?uuid=([A-Za-z0-9_-]+)"),
             re.compile(r"window\.QRLogin\.uuid\s*=\s*[\"']([^\"']+)"),
             re.compile(r"uuid\s*[:=]\s*[\"']([\w-]{8,})[\"']"),
             re.compile(r"/connect/qrcode/([A-Za-z0-9_-]+)"),
             re.compile(r"uuid=([\w-]{8,})"))
_ERR_RE = re.compile(r"wx_errcode\s*=\s*'?([0-9]+)'?")
_CODE_RE = re.compile(r"wx_code\s*=\s*[\"']([^\"']*)[\"']")


def _cookie_pairs(set_cookie_list):
    out = {}
    for line in set_cookie_list or []:
        pair = (line or "").split(";", 1)[0]
        if "=" in pair:
            k, v = pair.split("=", 1)
            if k.strip():
                out[k.strip()] = v.strip()
    return out


def _pick(data, *keys):
    for k in keys:
        v = data.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
        if isinstance(v, (int, float)) and v:
            return str(int(v))
    return ""


class WeChatLogin:
    """和 QQMusic 共用一个 Cookie 罐，登录成功直接把 cookie 写回去。"""

    def __init__(self, qq):
        self.qq = qq
        self.uuid = ""
        self.state = ""

    # ------------------------------------------------------------ 二维码
    def fetch_qr(self) -> bytes:
        self.state = f"jiamc-{int(time.time() * 1000)}"
        import urllib.parse as up

        q = up.urlencode({"appid": APPID, "redirect_uri": REDIRECT,
                          "response_type": "code", "scope": "snsapi_login",
                          "state": self.state, "href": CSS})
        page = "https://open.weixin.qq.com/connect/qrconnect?" + q
        req = urllib.request.Request(page, headers={
            "User-Agent": UA, "Referer": "https://y.qq.com/"})
        text = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
        uid = ""
        for pat in _UUID_RES:
            m = pat.search(text)
            if m:
                uid = m.group(1)
                break
        if not uid:
            raise RuntimeError("没有从微信页面里拿到 uuid")
        self.uuid = uid
        req = urllib.request.Request(
            "https://open.weixin.qq.com/connect/qrcode/" + uid,
            headers={"User-Agent": UA, "Referer": "https://open.weixin.qq.com/"})
        return urllib.request.urlopen(req, timeout=20).read()

    # ------------------------------------------------------------ 轮询
    def poll(self):
        """返回 (状态码, 跳转地址, 提示)，66/67/65/0 与 QQ 扫码保持一致。"""
        if not self.uuid:
            return "65", "", "二维码已失效"
        url = (f"https://lp.open.weixin.qq.com/connect/l/qrconnect?uuid={self.uuid}"
               f"&_={int(time.time() * 1000)}")
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": UA, "Referer": "https://open.weixin.qq.com/"})
            text = urllib.request.urlopen(req, timeout=35).read().decode("utf-8", "ignore")
        except Exception as e:  # noqa: BLE001
            return "-1", "", f"网络异常：{e}"
        m = _ERR_RE.search(text)
        if not m:
            return "-1", "", "无法解析微信登录响应"
        err = m.group(1)
        if err == "408":
            return "66", "", "等待扫码"
        if err == "404":
            return "67", "", "已扫码，请在手机上确认"
        if err == "402":
            return "65", "", "二维码已失效"
        if err == "405":
            cm = _CODE_RE.search(text)
            code = cm.group(1) if cm else ""
            if not code:
                return "-1", "", "微信没有返回授权码"
            ok, msg = self.finish(code)
            return ("0", "", "登录成功") if ok else ("-2", "", msg)
        return "-1", "", f"未识别的状态：{err}"

    # ------------------------------------------------------------ 换登录态
    def finish(self, code: str):
        payload = {
            "comm": {"tmeAppID": "qqmusic", "tmeLoginType": "1", "g_tk": 5381,
                     "platform": "yqq", "ct": 24, "cv": 0},
            "req": {"module": "music.login.LoginServer", "method": "Login",
                    "param": {"strAppid": APPID, "code": code}},
        }
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        last = "接口没有返回"
        for api in (LOGIN_API,) + LOGIN_API_BACKUPS:
            try:
                req = urllib.request.Request(api, data=body, headers={
                    "User-Agent": UA, "Referer": REDIRECT,
                    "Origin": "https://y.qq.com", "Accept": "*/*",
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Cookie": "login_type=2"})
                resp = urllib.request.urlopen(req, timeout=25)
                text = resp.read().decode("utf-8", "ignore")
                jar = _cookie_pairs(resp.headers.get_all("Set-Cookie"))
            except Exception as e:  # noqa: BLE001
                last = f"{e}"
                continue
            try:
                data = json.loads(text)
            except Exception:
                last = "登录接口返回的不是 JSON"
                continue
            if data.get("code") or (data.get("req") or {}).get("code"):
                req_d = data.get("req") or {}
                last = (req_d.get("message") or req_d.get("msg")
                        or data.get("message") or data.get("msg")
                        or "QQ 音乐拒绝了这次授权")
                continue
            info = (data.get("req") or {}).get("data") or {}
            musicid = _pick(info, "musicid", "musicId", "userid", "user_id", "uin", "wxuin")
            musickey = _pick(info, "musickey", "music_key", "qqmusic_key",
                             "qm_keyst", "strMusicKey")
            openid = _pick(info, "openid", "openId", "wxopenid", "strOpenid")
            unionid = _pick(info, "unionid", "unionId", "wxunionid", "strUnionid")

            merged = dict(self.qq.cookies)
            merged.update(jar)
            if musicid:
                merged.setdefault("uin", musicid)
                merged["musicid"] = musicid
            if musickey:
                merged["qqmusic_key"] = musickey
                merged["qm_keyst"] = musickey
                merged["musickey"] = musickey
            if openid:
                merged["wxopenid"] = openid
                merged["openid"] = openid
            if unionid:
                merged["wxunionid"] = unionid
                merged["unionid"] = unionid
            merged.setdefault("login_type", "2")

            if not (merged.get("qqmusic_key") or merged.get("qm_keyst")
                    or merged.get("musickey")):
                last = "微信授权了，但没拿到 QQ 音乐登录态"
                continue

            self.qq.cookies = merged
            self.qq.save()
            try:
                self.qq.nickname = ""
            except Exception:
                pass
            return True, "登录成功"
        return False, last
