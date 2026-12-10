import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402

qq = QQMusic()
mods = [
    ("music.login.LoginCgiService", "wxLogin", {"code": "test"}),
    ("music.login.LoginCgiService", "WxLogin", {"code": "test"}),
    ("music.login.LoginCgiService", "Login", {"code": "test"}),
    ("music.login.LoginCgiService", "wx_login", {"code": "test"}),
    ("music.login.LoginCgiService", "loginWithWx", {"code": "test"}),
]
for mod, meth, param in mods:
    payload = {"comm": {"ct": 24, "cv": 0, "uin": 0, "format": "json"},
               "req_0": {"module": mod, "method": meth, "param": param}}
    url = ("https://u.y.qq.com/cgi-bin/musicu.fcg?data="
           + urllib.parse.quote(json.dumps(payload, separators=(",", ":"))))
    try:
        _, b = qq._request(url, headers={"Referer": "https://y.qq.com/"})
        d = json.loads(b.decode("utf-8", "ignore"))
        r = d.get("req_0") or {}
        print(meth, "->", str(r)[:220])
    except Exception as e:  # noqa: BLE001
        print(meth, "ERR", e)
