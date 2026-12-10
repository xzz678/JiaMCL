"""多方案探测 netease weapi（cookie / X-Real-IP / api 路径）。"""
import json
import urllib.parse
import urllib.request

from core import netease

BODY = urllib.parse.urlencode(netease._weapi_params({"type": 1})).encode()


def call(url, headers):
    req = urllib.request.Request(url, data=BODY, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read().decode("utf-8", "ignore")
            return r.status, raw[:160]
    except Exception as e:
        return "ERR", str(e)[:120]


base = {"User-Agent": netease.UA, "Referer": "https://music.163.com/",
        "Content-Type": "application/x-www-form-urlencoded",
        "Cookie": "os=pc; appver=2.9.7; NMTID=xyz"}

print("A weapi+cookie:", call("https://music.163.com/weapi/login/qrcode/unikey?csrf_token=", base))
print("B weapi+RealIP:", call("https://music.163.com/weapi/login/qrcode/unikey?csrf_token=",
                              {**base, "X-Real-IP": "116.25.146.177", "X-Forwarded-For": "116.25.146.177"}))
print("C api 路径:", call("https://music.163.com/api/login/qrcode/unikey", base))
print("D 先取 cookie:")
try:
    with urllib.request.urlopen(urllib.request.Request(
            "https://music.163.com/", headers={"User-Agent": netease.UA}), timeout=20) as r:
        print("   首页", r.status, "cookie:", r.headers.get("Set-Cookie", "")[:80])
except Exception as e:
    print("   首页失败", e)
