import io
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import UA  # noqa: E402

base = "https://y.gtimg.cn/music/wkframe/js/common/map.js"
raw = urllib.request.urlopen(urllib.request.Request(base, headers={"User-Agent": UA}),
                             timeout=15).read().decode("utf-8", "ignore")
m = re.search(r"require\.resourceMap\((.*)\)", raw, re.S)
data = json.loads(m.group(1))
res = data.get("res", {})
print("modules", len(res))
cands = [k for k in res if re.search(r"(player|login|music|user)", k, re.I)]
print("cands", len(cands))
for k in cands[:40]:
    print("  ", k)

outdir = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\js"
os.makedirs(outdir, exist_ok=True)
for k in cands:
    u = "https:" + res[k]["url"] if res[k]["url"].startswith("//") else res[k]["url"]
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}),
                                   timeout=15).read().decode("utf-8", "ignore")
    except Exception as e:  # noqa: BLE001
        continue
    if "wxLogin" in b or "wxlogin" in b or "LoginCgi" in b:
        name = re.sub(r"[^A-Za-z0-9_.-]", "_", k)
        io.open(os.path.join(outdir, name), "w", encoding="utf-8").write(b)
        print("HIT", k, len(b))
        for mm in re.finditer(r"wxLogin", b):
            print("   >>>", b[max(0, mm.start() - 200): mm.start() + 700].replace("\n", " ")[:900])
            break
