import io

for p, olds in [
    (r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\config.py",
     [('VERSION = "1.6.2"', 'VERSION = "1.6.3"')]),
    (r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\main.py",
     [("JiaMCL.1.6.2", "JiaMCL.1.6.3")]),
]:
    src = io.open(p, encoding="utf-8").read()
    for a, b in olds:
        assert a in src, (p, a)
        src = src.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="\n").write(src)
    print("bumped", p)
