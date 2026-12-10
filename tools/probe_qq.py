import http.cookiejar
import json
import os
import time
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
opener.addheaders = [("User-Agent", UA), ("Referer", "https://y.qq.com/")]

qr_url = ("https://ssl.ptlogin2.qq.com/ptqrshow?appid=716027609&e=2&l=M&s=3&d=72"
          "&v=4&t=" + ("%.6f" % time.time()) +
          "&daid=383&pt_3rd_aid=100497308&ptlang=2052"
          "&js_ver=10233&js_type=1&login_sig="
          "&u1=https%3A%2F%2Fgraph.qq.com%2Foauth2.0%2Flogin")
with opener.open(qr_url, timeout=15) as r:
    body = r.read()
    print("qr", r.status, r.headers.get("Content-Type"), len(body))
print("cookies:", [c.name for c in jar])
open(os.path.join(os.path.dirname(__file__), "qr_probe.png"), "wb").write(body)

q = {"w": "起风了", "format": "json", "n": 3, "p": 1, "cr": 1, "t": 0}
u = "https://c.y.qq.com/soso/fcgi-bin/client_search_cp?" + urllib.parse.urlencode(q)
with opener.open(u, timeout=15) as r:
    txt = r.read().decode("utf-8", "ignore")
print("search len", len(txt))
try:
    d = json.loads(txt)
    lst = d.get("data", {}).get("song", {}).get("list", [])
    print("n", len(lst))
    for x in lst:
        print("  ", x.get("songmid"), x.get("songname"), "|", x.get("albumname"))
    mid = lst[0].get("songmid") if lst else ""
except Exception as e:
    print("parse fail", e, txt[:200])
    mid = ""

payload = {
    "req_0": {"module": "vkey.GetVkeyServer", "method": "CgiGetVkey",
              "param": {"guid": "10000", "songmid": [mid], "songtype": [0],
                        "uin": "0", "loginflag": 1, "platform": "20"}},
    "comm": {"uin": 0, "format": "json", "ct": 24, "cv": 0},
}
u3 = "https://u.y.qq.com/cgi-bin/musicu.fcg?data=" + urllib.parse.quote(json.dumps(payload))
with opener.open(u3, timeout=15) as r:
    print("vkey", r.status, r.read().decode("utf-8", "ignore")[:600])
