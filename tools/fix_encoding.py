import pathlib, re

root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
p = root / "core/config.py"
lines = p.read_text("utf-8").splitlines()
lines[0] = '"""全局配置与路径。"""'
for i, l in enumerate(lines):
    if l.startswith("# ") and "SakuraLauncher" in l:
        lines[i] = "# 从旧名字迁移配置（SakuraLauncher -> JiaMCL）"
p.write_text("\n".join(lines) + "\n", "utf-8")
print("config fixed")

m = root / "main.py"
txt = m.read_text("utf-8")
bad = [l for l in txt.splitlines() if "\ufffd" in l or re.search(r"[\u00b8\u00b0\u00e5\u00e6\u00e4\u00e7]{3,}", l)]
print("suspicious main.py lines:", len(bad))
for l in bad[:10]:
    print("  ", l)