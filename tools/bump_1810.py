import io, json, re

def sub(path, pairs):
    s = io.open(path, encoding="utf-8").read()
    for a, b in pairs:
        assert a in s, (path, a)
        s = s.replace(a, b)
    io.open(path, "w", encoding="utf-8").write(s)
    print("ok", path)

sub("core/config.py", [('VERSION = "1.8.9"', 'VERSION = "1.8.10"')])
sub("main.py", [('"JiaMCL.1.8.9"', '"JiaMCL.1.8.10"')])

v = {
    "version": "1.8.10",
    "notes": "极简模式改成独立无边框窗口（主窗口整体隐藏，不再叠加），修掉残影与卡顿；悬浮按钮跟随搬窗",
    "url": "http://m.jiamc.cc:35164/JiaMCL-1.8.10.exe",
    "force": False,
}
io.open("server/version.json", "w", encoding="utf-8").write(
    json.dumps(v, ensure_ascii=False, indent=2))
print("version.json ->", v["version"])
