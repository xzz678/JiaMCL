import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

C = ROOT / "core" / "config.py"
s = C.read_text("utf-8")
s = re.sub(r'VERSION\s*=\s*"[^"]*"', 'VERSION = "1.8.8"', s, count=1)
C.write_text(s, "utf-8")
print(re.search(r'VERSION\s*=\s*"[^"]*"', s).group(0))

M = ROOT / "main.py"
m = M.read_text("utf-8")
m = re.sub(r'"JiaMCL\.[0-9A-Za-z.\-]+"', '"JiaMCL.1.8.8"', m, count=1)
M.write_text(m, "utf-8")
print(re.search(r'"JiaMCL\.[^"]*"', m).group(0))

V = ROOT / "server" / "version.json"
d = json.loads(V.read_text("utf-8"))
d["version"] = "1.8.8"
d["url"] = "http://m.jiamc.cc:35164/JiaMCL-1.8.8.exe"
d["notes"] = ("1. 新增「极简首页」：单屏启动页（左侧账号 + 启动游戏 + 实例选择/设置，"
              "顶部导航 启动/下载/设置/工具），设置页可开关\n"
              "2. 修：改过名的版本用 clientVersion 识别真实 MC 版本（如 26.2）\n"
              "3. e4mc mod 版本下拉按加载器分组，标注支持哪些 MC 版本")
V.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8")
print(d["version"], d["url"])
