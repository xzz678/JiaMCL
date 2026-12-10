import io

# ---------- 1. 对话框：恢复 QQ / 微信 两页
q = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\qqmusic_dialog.py"
src = io.open(q, encoding="utf-8").read()

old = '''from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel,
                               QPushButton, QVBoxLayout)'''
new = '''from PySide6.QtWidgets import (QButtonGroup, QDialog, QHBoxLayout, QLabel,
                               QPushButton, QVBoxLayout)'''
assert old in src
src = src.replace(old, new)

old = '''        self.sub = label(SUBTITLES.get(mode, SUBTITLES["qq"]), "MutedSm", wrap=True)
        lay.addWidget(self.sub)
'''
new = '''        self.sub = label(SUBTITLES.get(mode, SUBTITLES["qq"]), "MutedSm", wrap=True)
        lay.addWidget(self.sub)

        tabs = QHBoxLayout()
        tabs.setSpacing(6)
        self.tabs = QButtonGroup(self)
        self.tabs.setExclusive(True)
        self.tab_qq = QPushButton("QQ 扫码")
        self.tab_wx = QPushButton("微信扫码")
        for i, b in enumerate((self.tab_qq, self.tab_wx)):
            b.setObjectName("Tab")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            self.tabs.addButton(b, i)
            tabs.addWidget(b)
        tabs.addStretch(1)
        lay.addLayout(tabs)
'''
assert old in src
src = src.replace(old, new)

old = '''        self.start()

    # ------------------------------------------------------------------
    def make_driver(self):
        return self.qq
'''
new = '''        self.tab_qq.clicked.connect(lambda: self.set_mode("qq"))
        self.tab_wx.clicked.connect(lambda: self.set_mode("wx"))
        (getattr(self, "tab_wx") if mode == "wx" else self.tab_qq).setChecked(True)
        self.start()

    # ------------------------------------------------------------------
    def make_driver(self):
        if self.mode == "wx":
            from core.wechat import WeChatLogin

            return WeChatLogin(self.qq)
        return self.qq

    def set_mode(self, mode):
        if mode == self.mode:
            return
        self.mode = mode
        self.sub.setText(SUBTITLES.get(mode, SUBTITLES["qq"]))
        self.start()
'''
assert old in src
src = src.replace(old, new)

old = '''        texts = {"66": "等待扫码…", "67": "已扫码，请在手机上点确认",
                 "0": "登录成功", "65": "二维码已失效，请刷新"}
        self.state_label.setText(texts.get(code, msg or code))'''
new = '''        texts = {"66": "等待扫码…", "67": "已扫码，请在手机上点确认",
                 "0": "登录成功", "65": "二维码已失效，请刷新"}
        self.state_label.setText(texts.get(code, msg or code))
        if code == "-2":
            self.state_label.setText(msg or "授权失败，请刷新重试")'''
assert old in src
src = src.replace(old, new)
io.open(q, "w", encoding="utf-8", newline="\n").write(src)
print("dialog ok")

# ---------- 2. 音乐页：恢复微信登录按钮
p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music_native.py"
src = io.open(p, encoding="utf-8").read()

old = '''        self.login_btn.setVisible(not logged)'''
new = '''        self.wx_btn = QPushButton("  微信登录")
        self.wx_btn.setObjectName("Ghost")
        self.wx_btn.setIcon(make_icon("user", PRIMARY_DARK, 15))
        self.wx_btn.setCursor(Qt.PointingHandCursor)
        self.wx_btn.clicked.connect(self.open_wx_login)
        bl.addWidget(self.wx_btn)
        self.login_btn.setVisible(not logged)
        self.wx_btn.setVisible(not logged)'''
assert old in src
src = src.replace(old, new, 1)

old = '''    def open_login(self):
        from .qqmusic_dialog import QRLoginDialog

        dlg = QRLoginDialog(self.win, self.qq)
'''
new = '''    def open_login(self):
        self._open_qr("qq")

    def open_wx_login(self):
        self._open_qr("wx")

    def _open_qr(self, mode):
        from .qqmusic_dialog import QRLoginDialog

        dlg = QRLoginDialog(self.win, self.qq, mode)
'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("music_native ok")
