import io

root = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"

p = root + r"\core\config.py"
src = io.open(p, encoding="utf-8").read()
src = src.replace('VERSION = "1.6.3"', 'VERSION = "1.6.4"', 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)

p = root + r"\main.py"
src = io.open(p, encoding="utf-8").read()
src = src.replace("JiaMCL.1.6.3", "JiaMCL.1.6.4")
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("bumped to 1.6.4")
