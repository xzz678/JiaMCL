import io
import re

ROOT = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"


def edit(rel, pairs):
    p = ROOT + "\\" + rel
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        assert old in s, (rel, old[:60])
        s = s.replace(old, new, 1)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("ok", rel)


# ---------------- config.py：数据目录 / 默认游戏目录 ----------------
edit("core\\config.py", [
    ("import json\nimport os\nfrom pathlib import Path\n",
     "import json\nimport os\nfrom pathlib import Path\n\nfrom .plat import app_support_dir, home_minecraft_dir\n"),
    ('''def _appdata() -> Path:
    base = os.environ.get("APPDATA")
    if not base:
        base = str(Path.home() / "AppData" / "Roaming")
    p = Path(base) / APP_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p''',
     '''def _appdata() -> Path:
    p = Path(app_support_dir()) / APP_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p'''),
    ('DEFAULT_GAME_DIR = str(Path(os.environ.get("APPDATA", str(Path.home()))) / ".minecraft")',
     "DEFAULT_GAME_DIR = home_minecraft_dir()"),
])

# ---------------- theme.py：字体栈跟随平台 ----------------
edit("ui\\theme.py", [
    ("from core.config import DATA_DIR\n\nFONT = '\"Microsoft YaHei UI\",\"Microsoft YaHei\",\"Segoe UI\",sans-serif'",
     "from core.config import DATA_DIR\nfrom core.plat import font_stack_css, mono_stack_css, ui_font_name\n\nFONT = font_stack_css()"),
    ('    font-family: "Cascadia Mono","Consolas","Microsoft YaHei UI",monospace;',
     '    font-family: {MONO_FONT};'),
    ('        f = QFont("Microsoft YaHei UI")', "        f = QFont(ui_font_name())"),
])

# MONO_FONT 常量需要定义：插在 FONT 后面
p = ROOT + "\\ui\\theme.py"
s = io.open(p, encoding="utf-8").read()
s = s.replace("FONT = font_stack_css()\n",
              "FONT = font_stack_css()\nMONO_FONT = mono_stack_css()\n", 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# ---------------- main.py：字体 / 图标 ----------------
edit("main.py", [
    ("from PySide6.QtGui import QFont, QIcon\n    from PySide6.QtWidgets import QApplication\n",
     "from PySide6.QtGui import QFont, QIcon\n    from PySide6.QtWidgets import QApplication\n\n"
     "    from core.plat import IS_MAC, ui_font_name\n"),
    ('    font = QFont("Microsoft YaHei UI")\n    font.setPointSize(9)',
     '    font = QFont(ui_font_name())\n    font.setPointSize(9 if not IS_MAC else 12)'),
    ('    icon_file = resource_path(os.path.join("assets", "icon.ico"))\n'
     "    if os.path.exists(icon_file):\n"
     "        app.setWindowIcon(QIcon(icon_file))",
     '    icon_name = "icon.icns" if IS_MAC else "icon.ico"\n'
     '    icon_file = resource_path(os.path.join("assets", icon_name))\n'
     "    if not os.path.exists(icon_file):\n"
     '        icon_file = resource_path(os.path.join("assets", "icon.ico"))\n'
     "    if os.path.exists(icon_file):\n"
     "        app.setWindowIcon(QIcon(icon_file))"),
])

# ---------------- 打开目录：统一走 plat.open_path ----------------
for rel, pairs in {
    "ui\\pages.py": [("            os.startfile(str(cfg.game_dir))",
                      "            open_path(cfg.game_dir)")],
    "ui\\instance_page.py": [("            os.startfile(str(d))", "            open_path(d)")],
    "core\\crash.py": [("        os.startfile(str(d))", "        open_path(d)")],
    "core\\content.py": [("        os.startfile(str(d))", "        open_path(d)")],
    "core\\skins_lib.py": [("        os.startfile(path)", "        open_path(path)"),
                           ("        os.startfile(str(d))", "        open_path(d)")],
}.items():
    p = ROOT + "\\" + rel
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        assert old in s, (rel, old)
        s = s.replace(old, new, 1)
    # 补 import
    if "from core.plat import open_path" not in s and "from .plat import open_path" not in s:
        if rel.startswith("core\\"):
            s = s.replace('"""', '"""', 1)
            m = re.search(r"^(import [^\n]*\n|from [^\n]*\n)+", s, re.M)
            if m:
                s = s[:m.end()] + "\nfrom .plat import open_path\n" + s[m.end():]
            else:
                s = "from .plat import open_path\n\n" + s
        else:
            m = re.search(r"^from core[^\n]*\n", s, re.M)
            if m:
                s = s[:m.start()] + "from core.plat import open_path\n" + s[m.start():]
            else:
                s = "from core.plat import open_path\n" + s
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("ok", rel)

print("done")
