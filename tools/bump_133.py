import pathlib, re
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
c = root / "core/config.py"
s = c.read_text("utf-8")
s = re.sub(r'VERSION = "[^"]+"', 'VERSION = "1.3.3"', s, count=1)
c.write_text(s, "utf-8")
m = root / "main.py"
t = m.read_text("utf-8")
t = re.sub(r"JiaMCL\.\d+\.\d+\.\d+", "JiaMCL.1.3.3", t, count=1)
m.write_text(t, "utf-8")
print(re.search(r'VERSION = "[^"]+"', s).group(0), re.search(r"JiaMCL\.\d+\.\d+\.\d+", t).group(0))