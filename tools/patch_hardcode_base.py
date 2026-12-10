"""把官方服务器地址内置到 1.6.5，玩家无需手动填写。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "ui" / "pages.py"
text = PAGES.read_text("utf-8")

# 1) 导入常量
old = "from core.config import VERSION, cfg"
new = "from core.config import DEFAULT_SERVER_BASE, VERSION, cfg"
assert old in text, "import anchor missing"
text = text.replace(old, new, 1)

# 2) 卡片说明文案
old = (
    '        sv.addWidget(label(\n'
    '            "填你自己 VPS 的站点地址（放好 version.json 和 api/ 就行）："\n'
    '            "启动时自动比对版本弹更新提示，账号登录也走这个地址。", "MutedSm", wrap=True))'
)
new = (
    '        sv.addWidget(label(\n'
    '            "已内置官方服务器地址，一般不用改。启动时自动检查更新并提示，"\n'
    '            "账号登录也走这个地址。", "MutedSm", wrap=True))'
)
assert old in text, "desc anchor missing"
text = text.replace(old, new, 1)

# 3) 占位文字
old = 'self.server_base.setPlaceholderText("例如 https://mc.jia520.top")'
new = 'self.server_base.setPlaceholderText(DEFAULT_SERVER_BASE)'
assert old in text, "placeholder anchor missing"
text = text.replace(old, new, 1)

# 4) 检查更新时，空了就回落官方地址
old = (
    '        base = self.server_base.text().strip().rstrip("/")\n'
    '        if base != (cfg.get("server_base") or ""):'
)
new = (
    '        base = self.server_base.text().strip().rstrip("/") or DEFAULT_SERVER_BASE\n'
    '        if base != (cfg.get("server_base") or ""):'
)
assert old in text, "check_update anchor missing"
text = text.replace(old, new, 1)

# 5) 保存设置时同样回落
old = '        cfg["server_base"] = self.server_base.text().strip().rstrip("/")'
new = '        cfg["server_base"] = (self.server_base.text().strip().rstrip("/")\n                               or DEFAULT_SERVER_BASE)'
assert old in text, "save anchor missing"
text = text.replace(old, new, 1)

PAGES.write_text(text, "utf-8")

# 6) main.py 里的 AppUserModelID 跟着版本走
MAIN = ROOT / "main.py"
m = MAIN.read_text("utf-8")
m2 = m.replace("JiaMCL.1.6.4", "JiaMCL.1.6.5")
if m2 != m:
    MAIN.write_text(m2, "utf-8")
    print("main.py AppUserModelID -> 1.6.5")
else:
    print("main.py 无需改")

print("pages.py 已更新")
