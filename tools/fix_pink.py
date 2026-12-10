import pathlib
p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\main_window.py")
s = p.read_text("utf-8")
old = 'f"font-size:17px; font-weight:800; color:{PRIMARY}; letter-spacing:0.5px;"'
new = '"font-size:17px; font-weight:800; color:#E9558A; letter-spacing:0.5px;"'
assert s.count(old) == 1
p.write_text(s.replace(old, new), "utf-8")
print("fixed pink ok")