"""把侧栏 logo 换成 assets/logo.png 图片。"""
from pathlib import Path

p = Path("ui/main_window.py")
s = p.read_text("utf-8")

if "logo_pixmap" in s:
    print("already patched")
    raise SystemExit

def rep(old, new):
    global s
    if old not in s:
        print("MISS:", old.splitlines()[0][:60])
        return
    s = s.replace(old, new, 1)

rep('"""主窗口：无边框圆角、侧边栏导航、页面栈。"""\nimport os\n',
    '"""主窗口：无边框圆角、侧边栏导航、页面栈。"""\nimport os\nimport sys\n')

rep("from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath\n",
    "from PySide6.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath,\n"
    "                           QPixmap)\n")

rep("from .workers import run_job\n",
    '''from .workers import run_job


def asset_path(name: str) -> str:
    base = getattr(sys, "_MEIPASS", None)
    if not base:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", name)


def logo_pixmap(size: int) -> QPixmap:
    pm = QPixmap(asset_path("logo.png"))
    if pm.isNull():
        pm = QPixmap(size, size)
        pm.fill(QColor(PRIMARY))
        return pm
    return pm.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
''')

rep('''        logo = QLabel("J")
        logo.setFixedSize(38, 38)
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet(
            f"background:{PRIMARY};"
            "border-radius:11px; color:#FFFFFF; font-size:18px; font-weight:800;"
        )''',
'''        logo = QLabel()
        logo.setFixedSize(38, 38)
        logo.setAlignment(Qt.AlignCenter)
        logo.setPixmap(logo_pixmap(38))
        logo.setStyleSheet("background:transparent;")''')

p.write_text(s, "utf-8")
print("logo patched")