import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import QQMusic  # noqa: E402

qq = QQMusic()
for topid in (26, 27, 4):
    try:
        _, body = qq._request(
            f"https://c.y.qq.com/v8/fcg-bin/fcg_v8_toplist_cp.fcg?topid={topid}"
            "&format=json&page=detail&tpl=3&type=top&song_begin=0&song_num=30&inCharset=utf8",
            headers={"Referer": "https://y.qq.com/"})
        import json

        d = json.loads(body.decode("utf-8", "ignore"))
        sl = d.get("songlist") or []
        print(topid, "count", len(sl))
        if sl:
            it = sl[0]["data"]
            print("  keys", list(it.keys())[:12])
            print("  ", it.get("songname"), it.get("songmid"), it.get("albummid"),
                  [s.get("name") for s in it.get("singer") or []])
    except Exception as e:  # noqa: BLE001
        print(topid, "ERR", e)
