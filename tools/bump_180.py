from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent

c = ROOT / "core" / "config.py"
c.write_text(c.read_text("utf-8").replace('VERSION = "1.7.3"', 'VERSION = "1.8.0"'), "utf-8")

m = ROOT / "main.py"
m.write_text(m.read_text("utf-8").replace('"JiaMCL.1.7.3"', '"JiaMCL.1.8.0"'), "utf-8")

v = ROOT / "server" / "version.json"
d = json.loads(v.read_text("utf-8"))
d["version"] = "1.8.0"
d["url"] = "http://m.jiamc.cc:35164/JiaMCL-1.8.0.exe"
d["notes"] = ("1. 网易云页升级为完整音乐页：推荐热歌榜 / 搜索 / 封面列表 / 播放模式 / 音量 / 全屏歌词\n"
              "2. 新增「我喜欢」歌单，登录后与手机网易云红心歌单同步\n"
              "3. 网易云登录改为弹窗（扫码 + Cookie 两栏），登录后不再显示扫码卡\n"
              "4. AI 助手可直接操作启动器：切页、启动游戏、搜模组、下一首、换主题、开关灵动视效、检查更新等\n"
              "5. 设置里的「灵动视效」液态玻璃开关保留")
v.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8")
print("1.8.0 bumped")
