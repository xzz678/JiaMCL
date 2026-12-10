import io

ROOT = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"
p = ROOT + r"\ui\main_window.py"
s = io.open(p, encoding="utf-8").read()

s = s.replace("from core import meta\n", "from core import meta\nfrom core.plat import IS_MAC\n", 1)

# 标题栏按钮：macOS 用系统红绿灯
s = s.replace('''        lay.addWidget(title)
        lay.addStretch(1)
        self.btn_min = self._win_button("min")
        self.btn_close = self._win_button("close")
        self.btn_min.clicked.connect(win.showMinimized)
        self.btn_close.clicked.connect(win.close)
        lay.addWidget(self.btn_min)
        lay.addWidget(self.btn_close)''',
'''        lay.addWidget(title)
        lay.addStretch(1)
        if not IS_MAC:  # macOS 交给系统标题栏的红绿灯
            self.btn_min = self._win_button("min")
            self.btn_close = self._win_button("close")
            self.btn_min.clicked.connect(win.showMinimized)
            self.btn_close.clicked.connect(win.close)
            lay.addWidget(self.btn_min)
            lay.addWidget(self.btn_close)''', 1)

# 窗口标志：macOS 用原生窗口（有红绿灯、可全屏）
s = s.replace('''        self.setWindowTitle(APP_TITLE)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground)''',
'''        self.setWindowTitle(APP_TITLE)
        if IS_MAC:
            # macOS：保留系统标题栏，红绿灯 / 全屏都走原生
            self.setWindowFlags(Qt.Window)
        else:
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
            self.setAttribute(Qt.WA_TranslucentBackground)''', 1)

# 外边距：macOS 不需要给阴影留空
s = s.replace('''        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 14, 14, 14)''',
'''        outer = QVBoxLayout(self)
        if IS_MAC:
            outer.setContentsMargins(0, 0, 0, 0)
        else:
            outer.setContentsMargins(14, 14, 14, 14)''', 1)

# 最小尺寸：macOS 屏幕逻辑分辨率较小
s = s.replace('        self.setMinimumSize(1080, 700)',
              '        self.setMinimumSize(980, 640) if IS_MAC else self.setMinimumSize(1080, 700)', 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("window ok")
