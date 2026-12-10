import pathlib, re
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

# 1) 网格左对齐
p = root / "ui/pages_extra.py"
s = p.read_text("utf-8")
if "lib_grid.setAlignment" not in s:
    s = s.replace("        self.lib_grid.setSpacing(10)",
                  "        self.lib_grid.setSpacing(10)\n        self.lib_grid.setAlignment(Qt.AlignLeft | Qt.AlignTop)")
    s = s.replace("        self.shot_grid.setSpacing(8)",
                  "        self.shot_grid.setSpacing(8)\n        self.shot_grid.setAlignment(Qt.AlignLeft | Qt.AlignTop)")
    p.write_text(s, "utf-8")
print("grid:", "lib_grid.setAlignment" in s)

# 2) 版本 1.2.1
c = root / "core/config.py"
cs = c.read_text("utf-8")
cs2 = re.sub(r'VERSION = "1\.2\.0"', 'VERSION = "1.2.1"', cs)
c.write_text(cs2, "utf-8")
print("config version:", "1.2.1" in cs2)

m = root / "main.py"
ms = m.read_text("utf-8")
ms2 = ms.replace("JiaMCL.1.2", "JiaMCL.1.2.1")
m.write_text(ms2, "utf-8")
print("appid:", "JiaMCL.1.2.1" in ms2)