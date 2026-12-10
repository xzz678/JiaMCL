import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402

qq = QQMusic()
songs = qq.search("起风了", 10)
for s in songs[:5]:
    print(s["mid"], s["name"], "|", s["singer"], "| vip", s["vip"], "| url", qq.song_url(s["mid"]))

print("-" * 40)
mid = songs[0]["mid"]
payload = {
    "comm": {"uin": 0, "format": "json", "ct": 24, "cv": 0},
    "req_0": {"module": "vkey.GetVkeyServer", "method": "CgiGetVkey",
              "param": {"guid": "10000", "songmid": [mid], "songtype": [0],
                        "uin": "0", "loginflag": 1, "platform": "20"}},
}
url = "https://u.y.qq.com/cgi-bin/musicu.fcg?format=json&data=" + urllib.parse.quote(
    json.dumps(payload, separators=(",", ":")))
_, body = qq._request(url, headers={"Referer": "https://y.qq.com/"})
d = json.loads(body.decode("utf-8", "ignore"))
r = d.get("req_0") or {}
info = ((r.get("data") or {}).get("midurlinfo") or [])
print("code", r.get("code"), "sip", ((r.get("data") or {}).get("sip") or [])[:1])
print(json.dumps(info[:1], ensure_ascii=False)[:600])
