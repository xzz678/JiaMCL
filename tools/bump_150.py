import io
import re

ROOT = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"
p = ROOT + r"\core\config.py"
s = io.open(p, encoding="utf-8").read()
s = re.sub(r'VERSION = "[^"]+"', 'VERSION = "1.5.0"', s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

p = ROOT + r"\main.py"
s = io.open(p, encoding="utf-8").read()
s = re.sub(r"JiaMCL\.\d+\.\d+\.\d+", "JiaMCL.1.5.0", s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("bump 1.5.0 ok")
