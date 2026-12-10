import io

# 1) music_native：去掉微信登录按钮
p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music_native.py"
src = io.open(p, encoding="utf-8").read()
old = '''
        self.wx_btn = QPushButton("  微信登录")
        self.wx_btn.setObjectName("Ghost")
        self.wx_btn.setIcon(make_icon("user", PRIMARY_DARK, 15))
        self.wx_btn.setCursor(Qt.PointingHandCursor)
        self.wx_btn.clicked.connect(self.open_wx_login)
        bl.addWidget(self.wx_btn)
'''
assert old in src
src = src.replace(old, "")

old = '''        self.login_btn.setVisible(not logged)
        self.wx_btn.setVisible(not logged)'''
assert old in src
src = src.replace(old, "        self.login_btn.setVisible(not logged)")

old = '''    def open_login(self):
        self._open_qr("qq")

    def open_wx_login(self):
        self._open_qr("wx")

    def _open_qr(self, mode):
        from .qqmusic_dialog import QRLoginDialog

        dlg = QRLoginDialog(self.win, self.qq, mode)'''
new = '''    def open_login(self):
        from .qqmusic_dialog import QRLoginDialog

        dlg = QRLoginDialog(self.win, self.qq)'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)

# 2) 对话框回到单一 QQ 扫码
q = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\qqmusic_dialog.py"
src = io.open(q, encoding="utf-8").read()

old = '''        tabs = QHBoxLayout()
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
src = src.replace(old, "")

old = '''        self.tab_qq.clicked.connect(lambda: self.set_mode("qq"))
        self.tab_wx.clicked.connect(lambda: self.set_mode("wx"))
        (self.tab_wx if mode == "wx" else self.tab_qq).setChecked(True)
        self.start()'''
new = '''        self.start()'''
assert old in src
src = src.replace(old, new)

old = '''    def make_driver(self):
        if self.mode == "wx":
            from core.wechat import WeChatLogin

            return WeChatLogin(self.qq)
        return self.qq

    def set_mode(self, mode):
        if mode == self.mode:
            return
        self.mode = mode
        self.sub.setText(SUBTITLES.get(mode, SUBTITLES["qq"]))
        self.state_label.setText("正在获取二维码…")
        self.start()

'''
assert old in src
src = src.replace(old, "    def make_driver(self):\n        return self.qq\n\n")

src = src.replace('''        texts = {"66": "等待扫码…", "67": "已扫码，请在手机上点确认",
                 "0": "登录成功", "65": "二维码已失效，请刷新",
                 "-2": msg or "微信已授权，但没拿到 QQ 音乐登录态，请改用 QQ 扫码"}''',
                  '''        texts = {"66": "等待扫码…", "67": "已扫码，请在手机上点确认",
                 "0": "登录成功", "65": "二维码已失效，请刷新"}''')
src = src.replace("from PySide6.QtWidgets import (QButtonGroup, QDialog, QHBoxLayout, QLabel,\n"
                  "                               QPushButton, QVBoxLayout)",
                  "from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel,\n"
                  "                               QPushButton, QVBoxLayout)")
io.open(q, "w", encoding="utf-8", newline="\n").write(src)
print("wechat entry removed")
