import io
p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\pages_extra.py"
s = io.open(p, encoding="utf-8").read()
s = s.replace("t_lbl.setMaximumWidth(430)", "t_lbl.setMaximumWidth(300)", 1)
s = s.replace('"quilt")][:3]', '"quilt")][:2]', 1)
assert "setMaximumWidth(300)" in s and "][:2]" in s
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("narrow ok")
