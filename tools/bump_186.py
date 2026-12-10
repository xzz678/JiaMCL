import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def bump(old, new):
    for rel, subs in (
        ("core/config.py", ('VERSION = "%s"' % old, 'VERSION = "%s"' % new)),
        ("main.py", ('"JiaMCL.%s"' % old, '"JiaMCL.%s"' % new)),
    ):
        p = ROOT / rel
        t = p.read_text("utf-8")
        assert subs[0] in t, rel
        p.write_text(t.replace(subs[0], subs[1]), "utf-8")
    v = ROOT / "server" / "version.json"
    d = json.loads(v.read_text("utf-8"))
    d["version"] = new
    d["url"] = "http://m.jiamc.cc:35164/JiaMCL-%s.exe" % new
    d["notes"] = ("1. 联机页 e4mc 版本下拉：按游戏目录 versions 列版本，装到所选版本的 mods\n"
                  "2. 新增「mod 版本」下拉：按加载器分组，每个文件标出支持的 MC 版本范围，可选具体文件\n"
                  "3. 光斑加强，并与「灵动视效」合成一个开关")
    v.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8")
    print("bumped to", new)


bump("1.8.5", "1.8.6")
