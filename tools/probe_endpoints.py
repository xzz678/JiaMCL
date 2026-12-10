import json
import os
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402

qq = QQMusic()
kw = "起风了"


def try_url(tag, url, ref, parse):
    for i in range(2):
        try:
            code, body = qq._request(url, headers={"Referer": ref})
            d = json.loads(body.decode("utf-8", "ignore"))
            n = parse(d)
            print(f"{tag} try{i}: http {code} n={n}")
            if n:
                return True
        except Exception as e:  # noqa: BLE001
            print(f"{tag} try{i}: ERR {type(e).__name__} {e}")
        time.sleep(0.6)
    return False


def p_legacy(d):
    return len(((d.get("data") or {}).get("song") or {}).get("list") or [])


def p_cp(d):
    return len(((d.get("data") or {}).get("song") or {}).get("list") or [])


def p_smart(d):
    return len(((d.get("data") or {}).get("song") or {}).get("itemlist") or [])


u1 = "https://c.y.qq.com/soso/fcgi-bin/client_search_cp?" + urllib.parse.urlencode(
    {"w": kw, "format": "json", "n": 10, "p": 1, "cr": 1, "t": 0, "new_json": 0,
     "platform": "yqq.json", "needNewCode": 0})
try_url("A legacy", u1, "https://y.qq.com/n/ryqq/search", p_legacy)

u2 = "https://c.y.qq.com/soso/fcgi-bin/search_for_qq_cp?" + urllib.parse.urlencode(
    {"w": kw, "format": "json", "n": 10, "p": 1, "cr": 1, "t": 0, "new_json": 0})
try_url("B qq_cp", u2, "https://y.qq.com/", p_cp)

u3 = "https://c.y.qq.com/splcloud/fcgi-bin/smartbox_new.fcg?" + urllib.parse.urlencode(
    {"key": kw, "format": "json", "g_tk": 5381, "loginUin": 0, "hostUin": 0,
     "inCharset": "utf8", "outCharset": "utf-8", "notice": 0, "platform": "yqq",
     "needNewCode": 0})
try_url("C smartbox", u3, "https://y.qq.com/", p_smart)

u4 = "https://c.y.qq.com/soso/fcgi-bin/client_search_cp?" + urllib.parse.urlencode(
    {"w": kw, "format": "json", "n": 10, "p": 1, "cr": 1, "t": 0, "aggr": 1,
     "inCharset": "utf8", "outCharset": "utf-8", "notice": 0, "platform": "yqq",
     "needNewCode": 0, "hostUin": 0, "categoryId": 0, "sortId": 0, "sin": 0, "ein": 9})
try_url("D full", u4, "https://y.qq.com/", p_legacy)
