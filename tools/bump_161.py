import io

for p, a, b in (
    (r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\config.py",
     'VERSION = "1.6.0"', 'VERSION = "1.6.1"'),
    (r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\main.py",
     "JiaMCL.1.6.0", "JiaMCL.1.6.1"),
):
    src = io.open(p, encoding="utf-8").read()
    if a in src:
        io.open(p, "w", encoding="utf-8", newline="\n").write(src.replace(a, b))
        print("bumped", p)
    else:
        print("skip", p)
