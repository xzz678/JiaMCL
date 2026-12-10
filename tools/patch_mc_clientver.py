from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "ui" / "pages_extra.py"
t = P.read_text("utf-8")

old = '''        cands = [str(meta.get("inheritsFrom") or ""), str(meta.get("jar") or ""),
                 str(meta.get("id") or ""), str(folder)]'''
new = '''        # clientVersion 是 Mojang 新版 json 里的真实游戏版本（如 26.2），
        # PCL 改过名的版本 json 里 id 会被改成自定义名，所以它排得比 id 前
        cands = [str(meta.get("inheritsFrom") or ""), str(meta.get("clientVersion") or ""),
                 str(meta.get("jar") or ""), str(meta.get("id") or ""), str(folder)]'''
assert old in t
t = t.replace(old, new, 1)
P.write_text(t, "utf-8")

# 版本号
for rel, a, b in (("core/config.py", 'VERSION = "1.8.6"', 'VERSION = "1.8.7"'),
                  ("main.py", '"JiaMCL.1.8.6"', '"JiaMCL.1.8.7"')):
    p = ROOT / rel
    s = p.read_text("utf-8")
    assert a in s, rel
    p.write_text(s.replace(a, b), "utf-8")

import json
v = ROOT / "server" / "version.json"
d = json.loads(v.read_text("utf-8"))
d["version"] = "1.8.7"
d["url"] = "http://m.jiamc.cc:35164/JiaMCL-1.8.7.exe"
d["notes"] = "修：改过名的版本（如 Roooooo）读 clientVersion 识别真实 MC 版本（26.2）；老版本落到 mods 目录"
v.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8")
print("patched mc version detection + bump 1.8.7")
