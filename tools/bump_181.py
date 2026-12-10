from pathlib import Path
import json

root = Path(__file__).resolve().parent.parent
c = root / "core" / "config.py"
c.write_text(c.read_text("utf-8").replace('VERSION = "1.8.0"', 'VERSION = "1.8.1"'), "utf-8")
m = root / "main.py"
m.write_text(m.read_text("utf-8").replace('"JiaMCL.1.8.0"', '"JiaMCL.1.8.1"'), "utf-8")

v = root / "server" / "version.json"
d = json.loads(v.read_text("utf-8"))
d["version"] = "1.8.1"
d["url"] = "http://m.jiamc.cc:35164/JiaMCL-1.8.1.exe"
d["notes"] = ("1. 右下角音乐浮标与 QQ 音乐 / 网易云播放同步：进度环、暂停/继续、右键下一首都通用\n"
              "2. QQ 音乐新增「我喜欢」歌单：列表点心形收藏，可随时打开查看\n"
              "3. 灵动视效加强：背景渐变/光斑/反光更明显，卡片改为半透磨砂玻璃 + 白色光边\n"
              "4. 网易云页完整功能 + 我喜欢同步 + 登录后不再显示扫码卡\n"
              "5. AI 助手可直接操作启动器")
v.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8")
print("1.8.1")
