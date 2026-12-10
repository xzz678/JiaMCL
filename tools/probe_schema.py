import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402

qq = QQMusic()
for nj in (0, 1):
    q = urllib.parse.urlencode({"w": "起风了", "format": "json", "n": 5, "p": 1,
                                "cr": 1, "t": 0, "new_json": nj,
                                "platform": "yqq.json", "needNewCode": 0})
    _, b = qq._request("https://c.y.qq.com/soso/fcgi-bin/client_search_cp?" + q,
                       headers={"Referer": "https://y.qq.com/n/ryqq/search"})
    d = json.loads(b.decode("utf-8", "ignore"))
    lst = d["data"]["song"]["list"]
    print("new_json", nj, "keys:", list(lst[0].keys())[:20])
    for x in lst[:2]:
        print("   ", {k: x.get(k) for k in ("songmid", "mid", "name", "title",
                                            "songname", "singer", "pay", "interval")})
