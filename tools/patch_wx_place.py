import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music_native.py"
src = io.open(p, encoding="utf-8").read()

bad = '''        self.wx_btn = QPushButton("  微信登录")
        self.wx_btn.setObjectName("Ghost")
        self.wx_btn.setIcon(make_icon("user", PRIMARY_DARK, 15))
        self.wx_btn.setCursor(Qt.PointingHandCursor)
        self.wx_btn.clicked.connect(self.open_wx_login)
        bl.addWidget(self.wx_btn)
'''
assert bad in src
src = src.replace(bad, "", 1)

anchor = '''        self.login_btn.clicked.connect(self.open_login)
        bl.addWidget(self.login_btn)
'''
add = '''        self.login_btn.clicked.connect(self.open_login)
        bl.addWidget(self.login_btn)

        self.wx_btn = QPushButton("  微信登录")
        self.wx_btn.setObjectName("Ghost")
        self.wx_btn.setIcon(make_icon("user", PRIMARY_DARK, 15))
        self.wx_btn.setCursor(Qt.PointingHandCursor)
        self.wx_btn.clicked.connect(self.open_wx_login)
        bl.addWidget(self.wx_btn)
'''
assert anchor in src
src = src.replace(anchor, add, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("fixed wx button placement")
