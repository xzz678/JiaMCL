from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---------- 1. minimal.py：去掉退出按钮，加窗口控制 + 顶栏可拖动
M = ROOT / "ui" / "minimal.py"
t = M.read_text("utf-8")

old_nav_cls = '''NAV = [("启动", "play", None), ("下载", "download", 2),
       ("设置", "settings", 7), ("工具", "mods", 3)]'''
new_nav_cls = '''NAV = [("启动", "play", None), ("下载", "download", 2),
       ("设置", "settings", 7), ("工具", "mods", 3)]


class MinNav(QWidget):
    """顶栏：无边框窗口下负责拖动 / 双击最大化。"""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self._drag = None

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            self._drag = event.globalPosition().toPoint() - self.win.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):  # noqa: N802
        if self._drag is not None and event.buttons() & Qt.LeftButton:
            self.win.move(event.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, event):  # noqa: N802
        self._drag = None

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        if self.win.isMaximized():
            self.win.showNormal()
        else:
            self.win.showMaximized()'''
assert old_nav_cls in t
t = t.replace(old_nav_cls, new_nav_cls, 1)

old_nav = '''        nav = QWidget()
        nav.setObjectName("MinNav")'''
new_nav = '''        nav = MinNav(win)
        nav.setObjectName("MinNav")'''
assert old_nav in t
t = t.replace(old_nav, new_nav, 1)

# 退出按钮整段替换成窗口控制
old_exit = '''        nl.addStretch(1)
        exit_btn = QPushButton("  退出极简")
        exit_btn.setCursor(Qt.PointingHandCursor)
        exit_btn.setFlat(True)
        exit_btn.setIcon(make_icon("close", "#B9C0CC", 13))
        exit_btn.setStyleSheet(
            "QPushButton{background:transparent; color:#B9C0CC; border:none;"
            "font-size:12px; padding:6px 10px;}"
            "QPushButton:hover{color:#FFFFFF; background:rgba(255,255,255,0.08);"
            " border-radius:6px;}")
        exit_btn.clicked.connect(self.exit_minimal)
        nl.addWidget(exit_btn)
        root.addWidget(nav)'''
new_exit = '''        nl.addStretch(1)
        for text, slot in (("－", lambda: self.win.showMinimized()),
                           ("□", self._toggle_max), ("✕", lambda: self.win.close())):
            b = QPushButton(text)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedSize(38, 30)
            b.setStyleSheet(
                "QPushButton{background:transparent; color:#C3CAD6; border:none;"
                "font-size:14px;}"
                "QPushButton:hover{background:rgba(255,255,255,0.14); color:#FFFFFF;"
                " border-radius:6px;}"
                "QPushButton#MinClose:hover{background:#E0483C; color:#FFFFFF;}")
            if text == "✕":
                b.setObjectName("MinClose")
            b.clicked.connect(slot)
            nl.addWidget(b)
        root.addWidget(nav)'''
assert old_exit in t
t = t.replace(old_exit, new_exit, 1)

# 加最大化切换方法 + 去掉 exit_minimal
old_end = '''    def exit_minimal(self):
        self.win.set_minimal(False, persist=True)'''
new_end = '''    def _toggle_max(self):
        if self.win.isMaximized():
            self.win.showNormal()
        else:
            self.win.showMaximized()'''
assert old_end in t
t = t.replace(old_end, new_end, 1)
M.write_text(t, "utf-8")
print("minimal.py updated")

# ---------- 2. main_window：整窗极简（隐藏标题栏 / 去外边距 / 方角深色底）
W = ROOT / "ui" / "main_window.py"
s = W.read_text("utf-8")

old_root = '''        rect = self.rect().adjusted(0, 0, -1, -1)
        path = QPainterPath()'''
new_root = '''        rect = self.rect().adjusted(0, 0, -1, -1)
        if getattr(self, "flat", False):
            p.fillRect(self.rect(), QColor("#12141A"))
            p.end()
            return
        path = QPainterPath()'''
assert old_root in s
s = s.replace(old_root, new_root, 1)

old_outer = '''        outer = QVBoxLayout(self)
        if IS_MAC:'''
new_outer = '''        outer = QVBoxLayout(self)
        self._outer = outer
        if IS_MAC:'''
assert old_outer in s
s = s.replace(old_outer, new_outer, 1)

old_set_min = '''            self.sidebar.setVisible(not on)
            self.stack.setVisible(not on)
            self.minimal.setVisible(on)'''
new_set_min = '''            self.titlebar.setVisible(not on)
            self.sidebar.setVisible(not on)
            self.stack.setVisible(not on)
            self.minimal.setVisible(on)
            self.root.flat = on
            self.root.update()
            if IS_MAC:
                pass
            else:
                m = 0 if on else 14
                self._outer.setContentsMargins(m, m, m, m)'''
assert old_set_min in s
s = s.replace(old_set_min, new_set_min, 1)
W.write_text(s, "utf-8")
print("main_window.py updated")

# ---------- 3. 版本 1.8.9
import json
import re
C = ROOT / "core" / "config.py"
cs = C.read_text("utf-8")
cs = re.sub(r'VERSION\s*=\s*"[^"]*"', 'VERSION = "1.8.9"', cs, count=1)
C.write_text(cs, "utf-8")
Mn = ROOT / "main.py"
ms = Mn.read_text("utf-8")
ms = re.sub(r'"JiaMCL\.[^"]*"', '"JiaMCL.1.8.9"', ms, count=1)
Mn.write_text(ms, "utf-8")
V = ROOT / "server" / "version.json"
d = json.loads(V.read_text("utf-8"))
d["version"] = "1.8.9"
d["url"] = "http://m.jiamc.cc:35164/JiaMCL-1.8.9.exe"
d["notes"] = "极简模式整窗化：隐藏标题栏与白边、去掉退出按钮（改窗口控制），顶栏可拖动"
V.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8")
print("bumped 1.8.9")
