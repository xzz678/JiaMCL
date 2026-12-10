"""升到 1.6.6（含 AI 助手），同步 version.json。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

p = ROOT / "core" / "config.py"
t = p.read_text("utf-8")
t = t.replace('VERSION = "1.6.5"', 'VERSION = "1.6.6"')
p.write_text(t, "utf-8")

p = ROOT / "main.py"
t = p.read_text("utf-8")
t = t.replace('"JiaMCL.1.6.5"', '"JiaMCL.1.6.6"')
p.write_text(t, "utf-8")

vj = {
    "version": "1.6.6",
    "notes": "1. 新增内置 AI 助手（免 Key 聊天 / 翻译模组页英文 / 启动排错）\n"
             "2. 模组卡片新增「译」按钮，一键把英文简介翻成中文\n"
             "3. 内置官方服务器地址，不用再手动填写\n"
             "4. 启动自动检查更新，发现新版会提示",
    "url": "http://m.jiamc.cc:35164/JiaMCL-1.6.6.exe",
    "force": False,
}
(ROOT / "server" / "version.json").write_text(
    json.dumps(vj, ensure_ascii=False, indent=2), "utf-8")
print("版本 ->", "1.6.6")
print((ROOT / "server" / "version.json").read_text("utf-8"))
