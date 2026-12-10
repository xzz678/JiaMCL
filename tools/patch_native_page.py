import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music_native.py"
src = io.open(p, encoding="utf-8").read()

# 1) 页面浅色底
old = '''    def __init__(self, win):
        super().__init__()
        self.win = win'''
new = '''    def __init__(self, win):
        super().__init__()
        self.win = win
        self.setObjectName("MusicPage")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(self._bg_qss())'''
assert old in src
src = src.replace(old, new)

# 2) 列表套一层卡片，整体落在浅色页面上
old = '''        # ---------------- 列表
        scroll = QScrollArea()'''
new = '''        # ---------------- 列表（卡片包一层，浅色页面里不悬空）
        list_card = Card()
        cl = QVBoxLayout(list_card)
        cl.setContentsMargins(10, 8, 10, 6)
        cl.setSpacing(4)
        scroll = QScrollArea()'''
assert old in src
src = src.replace(old, new)

old = '''        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)

        self.hint = label("搜索一首歌开始。游客可以直接听免费歌曲；"
                          "会员歌曲需要扫码登录有会员的账号。", "MutedSm", wrap=True)
        self.hint.setContentsMargins(6, 0, 6, 0)
        lay.addWidget(self.hint)'''
new = '''        scroll.setWidget(inner)
        cl.addWidget(scroll, 1)

        self.hint = label("搜索一首歌开始。游客可以直接听免费歌曲；"
                          "会员歌曲需要扫码登录有会员的账号。", "MutedSm", wrap=True)
        self.hint.setContentsMargins(6, 0, 6, 2)
        cl.addWidget(self.hint)
        lay.addWidget(list_card, 1)'''
assert old in src
src = src.replace(old, new)

# 3) 登录入口：QQ 扫码 + 微信扫码
old = '''        self.login_btn.clicked.connect(self.open_login)
        bl.addWidget(self.login_btn)
'''
new = '''        self.login_btn.clicked.connect(self.open_login)
        bl.addWidget(self.login_btn)

        self.wx_btn = QPushButton("  微信登录")
        self.wx_btn.setObjectName("Ghost")
        self.wx_btn.setIcon(make_icon("user", PRIMARY_DARK, 15))
        self.wx_btn.setCursor(Qt.PointingHandCursor)
        self.wx_btn.clicked.connect(self.open_wx_login)
        bl.addWidget(self.wx_btn)
'''
assert old in src
src = src.replace(old, new)

old = '''        self.login_btn.setVisible(not logged)
        self.logout_btn.setVisible(logged)'''
new = '''        self.login_btn.setVisible(not logged)
        self.wx_btn.setVisible(not logged)
        self.logout_btn.setVisible(logged)'''
assert old in src
src = src.replace(old, new)

old = '''    def open_login(self):
        from .qqmusic_dialog import QRLoginDialog

        dlg = QRLoginDialog(self.win, self.qq)
        if dlg.exec():'''
new = '''    def open_login(self):
        self._open_qr("qq")

    def open_wx_login(self):
        self._open_qr("wx")

    def _open_qr(self, mode):
        from .qqmusic_dialog import QRLoginDialog

        dlg = QRLoginDialog(self.win, self.qq, mode)
        if dlg.exec():'''
assert old in src
src = src.replace(old, new)

# 4) 在线开播：停本地、亮浮标
old = '''        if self.player is None:
            return
        self._current_url = url'''
new = '''        if self.player is None:
            return
        try:
            self.win.music.on_online_start()
        except Exception:
            pass
        self._current_url = url'''
assert old in src
src = src.replace(old, new)

# 5) 浅色底样式 + retheme 更新
old = '''    def _slider_qss(self):'''
new = '''    def _bg_qss(self):
        return (f"#MusicPage{{background:{_theme.PAGE_BG};"
                f"border-radius:16px;}}")

    def _slider_qss(self):'''
assert old in src
src = src.replace(old, new)

old = '''        if hasattr(self, "slider"):
            self.slider.setStyleSheet(self._slider_qss())'''
new = '''        self.setStyleSheet(self._bg_qss())
        if hasattr(self, "slider"):
            self.slider.setStyleSheet(self._slider_qss())'''
assert old in src
src = src.replace(old, new)

# 需要 _theme 动态取色
src = src.replace(
    "from .theme import (Badge, Card, PRIMARY, PRIMARY_DARK, icon_button, label,\n"
    "                    make_icon)",
    "from . import theme as _theme\n"
    "from .theme import (Badge, Card, PRIMARY, PRIMARY_DARK, icon_button, label,\n"
    "                    make_icon)")

io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("music_native patched")
