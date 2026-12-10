import json
import os
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402

qq = QQMusic()

# A: musicu 搜索
payload = {
    "comm": {"ct": 24, "cv": 0},
    "req_0": {"module": "music.search.SearchCgiService",
              "method": "DoSearchForQQMusicDesktop",
              "param": {"num_per_page": 20, "page_num": 1, "query": "起风了",
                        "search_type": 0}},
}
url = "https://u.y.qq.com/cgi-bin/musicu.fcg?format=json&data=" + urllib.parse.quote(
    json.dumps(payload, separators=(",", ":")))
try:
    _, body = qq._request(url, headers={"Referer": "https://y.qq.com/"})
    d = json.loads(body.decode("utf-8", "ignore"))
    body_list = (((d.get("req_0") or {}).get("data") or {}).get("body") or {}).get("song") or {}
    lst = body_list.get("list") or []
    print("musicu search n =", len(lst))
    for x in lst[:5]:
        print("  ", x.get("mid"), x.get("name"), "|", (x.get("singer") or [{}])[0].get("name"))
except Exception as e:
    print("musicu fail", e)

# B: 老接口加平台参数
q = urllib.parse.urlencode({"w": "起风了", "format": "json", "n": 10, "p": 1,
                            "cr": 1, "t": 0, "platform": "yqq.json",
                            "needNewCode": 0, "new_json": 1})
u = "https://c.y.qq.com/soso/fcgi-bin/client_search_cp?" + q
ok = 0
for i in range(5):
    try:
        _, b = qq._request(u, headers={"Referer": "https://y.qq.com/n/ryqq/search"})
        d = json.loads(b.decode("utf-8", "ignore"))
        lst = d.get("data", {}).get("song", {}).get("list", [])
        ok = len(lst)
        print("legacy try", i, "n", ok)
        if ok:
            break
    except Exception as e:
        print("legacy err", i, e)
