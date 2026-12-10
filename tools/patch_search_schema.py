import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\qqmusic.py"
src = io.open(p, encoding="utf-8").read()

old_params = '"p": 1, "cr": 1, "t": 0, "new_json": 1,'
if old_params not in src:
    print("params already patched?")
else:
    src = src.replace(old_params, '"p": 1, "cr": 1, "t": 0, "new_json": 0,')

old_parse = '''        for item in songs.get("list") or []:
            singers = " / ".join((s or {}).get("name", "") for s in (item.get("singer") or []))
            pay = item.get("pay") or {}
            out.append({
                "mid": item.get("songmid") or "",
                "name": item.get("songname") or "",
                "singer": singers,
                "album": item.get("albumname") or "",
                "seconds": int(item.get("interval") or 0),
                "vip": bool(pay.get("payplay") or pay.get("price")),
            })'''

new_parse = '''        for item in songs.get("list") or []:
            singers = " / ".join((s or {}).get("name", "") for s in (item.get("singer") or []))
            pay = item.get("pay") or {}
            mid = item.get("songmid") or item.get("mid") or ""
            name = item.get("songname") or item.get("title") or item.get("name") or ""
            payplay = pay.get("payplay", pay.get("pay_play", 0))
            album = item.get("albumname") or ""
            if isinstance(item.get("album"), dict):
                album = item["album"].get("name") or album
            out.append({
                "mid": mid,
                "name": name.strip(),
                "singer": singers,
                "album": album,
                "seconds": int(item.get("interval") or 0),
                "vip": bool(payplay or pay.get("price") or pay.get("price_track")),
            })'''

if old_parse in src:
    src = src.replace(old_parse, new_parse)
else:
    print("parse block not found")

io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("patched ok")
