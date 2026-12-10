import pathlib

root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

# ---------------------------------------------------------------- main_window：toast + 底部版权
p = root / "ui/main_window.py"
s = p.read_text("utf-8")

s = s.replace('''        ver = QLabel(f"v{VERSION}")
        ver.setAlignment(Qt.AlignCenter)
        ver.setStyleSheet("color:#B6BEC9; font-size:9.5px;")
        lay.addWidget(ver)''',
'''        ver = QLabel(f"v{VERSION} · 不分发游戏文件")
        ver.setAlignment(Qt.AlignCenter)
        ver.setWordWrap(True)
        ver.setStyleSheet("color:#B6BEC9; font-size:9.5px;")
        lay.addWidget(ver)''')

s = s.replace('''        self.manifest = None
        self._manifest_loading = False''',
'''        self.manifest = None
        self._toasts = []
        self._manifest_loading = False''')

s = s.replace('''    # ---------- 目录切换 ----------''',
'''    # ---------- 右下角提示 ----------
    def show_toast(self, title, text="", seconds=4):
        from .toast import Toast
        try:
            t = Toast(self, title, text, seconds=seconds)
        except Exception:
            return
        self._toasts.append(t)
        self._layout_toasts()
        t.show()
        t.raise_()

    def _drop_toast(self, t):
        try:
            self._toasts.remove(t)
        except ValueError:
            pass
        self._layout_toasts()

    def _layout_toasts(self):
        w = self.width()
        h = self.height()
        y = h - 26
        for t in reversed(self._toasts):
            try:
                t.adjustSize()
            except Exception:
                pass
            x = w - t.width() - 30
            y -= t.height()
            t.move(max(10, x), max(10, y))
            y -= 10

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        if self._toasts:
            self._layout_toasts()

    # ---------- 目录切换 ----------''')
p.write_text(s, "utf-8")
print("main_window:", "show_toast" in s, "不分发" in s)

# ---------------------------------------------------------------- 首页 CPU/内存
p = root / "ui/pages.py"
s = p.read_text("utf-8")

s = s.replace('''from core.config import cfg''', '''from core import sysinfo
from core.config import cfg''')

s = s.replace('''        self.row_mem = self._stat_row(ev, "分配内存", "4 GB")
        ev.addWidget(HLine())''',
'''        self.row_mem = self._stat_row(ev, "分配内存", "4 GB")
        self.row_cpu = self._stat_row(ev, "CPU 占用", "—")
        self.row_ram = self._stat_row(ev, "内存占用", "—")
        ev.addWidget(HLine())''')

# 定时刷新 CPU / 内存
s = s.replace('''        self.kill_btn.clicked.connect(self.kill_game)''',
'''        self.kill_btn.clicked.connect(self.kill_game)''')

p.write_text(s, "utf-8")
print("pages rows:", "row_cpu" in s)