"""试 /api 明文接口（不加密）。"""
import json
import urllib.request

from core import netease

HDR = {"User-Agent": netease.UA, "Referer": "https://music.163.com/",
       "Cookie": "os=pc; appver=2.9.7; NMTID=xyz"}


def show(name, req):
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            print(name, r.status, r.read().decode("utf-8", "ignore")[:200])
    except Exception as e:
        print(name, "ERR", str(e)[:120])


show("POST api unikey", urllib.request.Request(
    "https://music.163.com/api/login/qrcode/unikey", data=b"type=1", headers={
        **HDR, "Content-Type": "application/x-www-form-urlencoded"}))
show("GET api unikey", urllib.request.Request(
    "https://music.163.com/api/login/qrcode/unikey?type=1", headers=HDR))
show("GET api search", urllib.request.Request(
    "https://music.163.com/api/search/get/web?s=%E5%91%A8%E6%9D%B0%E4%BC%A6&type=1&limit=3", headers=HDR))
