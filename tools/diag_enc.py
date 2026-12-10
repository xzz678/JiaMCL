import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\main_window.py"
raw = io.open(p, "rb").read()
print("head bytes", raw[:40])
s = raw.decode("utf-8", "replace")
i = s.find("锛")
print("first锛 at", i)
print("context repr:", repr(s[max(0, i - 40):i + 60]))

# 看这些怪异字符的码位
odd = sorted({c for c in s if ord(c) > 0xE000 and ord(c) < 0xF900})
print("pua chars", [(c, hex(ord(c))) for c in odd[:5]])
