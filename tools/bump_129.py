import pathlib, re
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
c = root / "core/config.py"
s = c.read_text("utf-8")
s2 = re.sub(r'VERSION\s*=\s*"[^"]+"', 'VERSION = "1.2.9"', s, count=1)
c.write_text(s2, "utf-8")
m = root / "main.py"
t = m.read_text("utf-8")
t2 = re.sub(r'JiaMCL\.\d+\.\d+\.\d+', 'JiaMCL.1.2.9', t, count=1)
m.write_text(t2, "utf-8")
print(re.search(r'VERSION\s*=\s*"[^"]+"', s2).group(0), "|", re.search(r'JiaMCL\.\d+\.\d+\.\d+', t2).group(0))