import sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication, QPushButton, QLabel
app = QApplication([])

from ui import theme
theme.set_theme("sakura"); theme.set_glass(True); app.setStyleSheet(theme.QSS)
from ui.main_window import MainWindow
w = MainWindow(); w.resize(1200, 770); w.show(); app.processEvents()

ne = w.netease_page
print("netease buttons:", [b.text() for b in ne.findChildren(QPushButton) if b.text()][:12])
print("labels:", [l.text() for l in ne.findChildren(QLabel) if l.text()][:8])

rows = ne.qq.search("周杰伦", 10)
print("cover sample:", rows[0].get("albummid")[:60])

# 我喜欢 渲染
w.goto_page(4); app.processEvents()
w.music_hub.show_tab(1); app.processEvents()
ne.load_like()
for _ in range(80):
    app.processEvents(); time.sleep(0.05)
print("songs:", len(ne.songs), "hint:", ne.hint.text())
w.grab().save(str(ROOT / "tools" / "netease_like.png"))

# 全屏歌词
ne.open_immersive()
for _ in range(40):
    app.processEvents(); time.sleep(0.05)
print("immersive:", ne.immersive is not None and ne.immersive.isVisible())
w.grab().save(str(ROOT / "tools" / "netease_immersive.png"))

# AI 动作
for cmd in ("你能做什么", "打开设置", "换主题 雾蓝", "开启灵动视效", "切到网易云音乐"):
    print(cmd, "->", w.ai_action(cmd))
print("ok")
