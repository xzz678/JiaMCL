import io, re

# build.py: 不移除多媒体模块（音乐功能需要）
p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\build.py"
s = io.open(p, encoding="utf-8").read()
s = s.replace('    "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets",\n', '')
s = s.replace('    "PySide6.QtCharts",', '    "PySide6.QtMultimediaWidgets",\n    "PySide6.QtCharts",')
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# 版本号 bump 1.3.3 -> 1.4.0
for path, subs in (
    (r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\config.py",
     [(r'VERSION = "[^"]+"', 'VERSION = "1.4.0"')]),
    (r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\main.py",
     [(r"JiaMCL\.\d+\.\d+\.\d+", "JiaMCL.1.4.0")]),
):
    t = io.open(path, encoding="utf-8").read()
    for pat, rep in subs:
        t = re.sub(pat, rep, t)
    io.open(path, "w", encoding="utf-8", newline="\n").write(t)
print("build/version ok")
