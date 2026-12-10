import pathlib

root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

# ---------------------------------------------------------------- 左上加「关于/官网」 + logo 文字居中
p = root / "ui/main_window.py"
s = p.read_text("utf-8")

old = '''        # Logo
        logo_row = QHBoxLayout()
        logo_row.setSpacing(11)
        logo = QLabel()
        logo.setFixedSize(38, 38)
        logo.setAlignment(Qt.AlignCenter)
        logo.setPixmap(logo_pixmap(38))
        logo.setStyleSheet("background:transparent;")
        logo_row.addWidget(logo)
        text_box = QVBoxLayout()
        text_box.setSpacing(0)
        name = QLabel(APP_TITLE)
        name.setStyleSheet("font-size:17px; font-weight:800; color:#3B2731; letter-spacing:0.5px;")
        sub = QLabel("MINECRAFT LAUNCHER")
        sub.setStyleSheet("font-size:8px; color:#A6AEBB; letter-spacing:1.2px;")
        text_box.addWidget(name)
        text_box.addWidget(sub)
        logo_row.addLayout(text_box)
        logo_row.addStretch(1)
        lay.addLayout(logo_row)'''
new = '''        # Logo（图标 + 两行文字整体居中，文字在自身块内居中）
        logo_row = QHBoxLayout()
        logo_row.setSpacing(11)
        logo_row.setContentsMargins(0, 0, 0, 0)
        logo = QLabel()
        logo.setFixedSize(38, 38)
        logo.setAlignment(Qt.AlignCenter)
        logo.setPixmap(logo_pixmap(38))
        logo.setStyleSheet("background:transparent;")
        logo_row.addWidget(logo, 0, Qt.AlignVCenter)
        text_box = QVBoxLayout()
        text_box.setSpacing(1)
        text_box.setContentsMargins(0, 0, 0, 0)
        name = QLabel(APP_TITLE)
        name.setAlignment(Qt.AlignCenter)
        name.setStyleSheet("font-size:17px; font-weight:800; color:#3B2731; letter-spacing:0.5px;")
        sub = QLabel("MINECRAFT LAUNCHER")
        sub.setAlignment(Qt.AlignCenter)
        sub.setStyleSheet("font-size:8px; color:#A6AEBB; letter-spacing:1.2px;")
        text_box.addWidget(name)
        text_box.addWidget(sub)
        logo_row.addLayout(text_box)
        logo_row.addStretch(1)
        lay.addLayout(logo_row)'''
assert s.count(old) == 1
s = s.replace(old, new)
p.write_text(s, "utf-8")
print("logo centered")

# ---------------------------------------------------------------- 设置页：跳转官网
p = root / "ui/pages.py"
s = p.read_text("utf-8")

old = '''        foot = QHBoxLayout()
        self.tip = label("", "MutedSm")'''
new = '''        about_card = Card()
        av = QVBoxLayout(about_card)
        av.setContentsMargins(20, 18, 20, 20)
        av.setSpacing(10)
        av.addWidget(label("关于 / 官网", "H2"))
        av.addWidget(label(f"JiaMCL v{VERSION} · 不分发任何 Minecraft 游戏文件", "MutedSm"))
        arow = QHBoxLayout()
        arow.setSpacing(10)
        site = QPushButton("  访问 JiaMCL 官网")
        site.setObjectName("Primary")
        site.setIcon(make_icon("globe", "#FFFFFF", 16))
        site.setCursor(Qt.PointingHandCursor)
        site.setMinimumHeight(36)
        site.setFixedWidth(190)
        site.clicked.connect(self.open_website)
        arow.addWidget(site)
        aurl = label("http://m.jiamc.cc:35164", "MutedSm")
        aurl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        arow.addWidget(aurl)
        arow.addStretch(1)
        av.addLayout(arow)
        lay.addWidget(about_card)

        foot = QHBoxLayout()
        self.tip = label("", "MutedSm")'''
assert s.count(old) == 1
s = s.replace(old, new)

old = '''    def browse_dir(self):'''
new = '''    WEBSITE = "http://m.jiamc.cc:35164"

    def open_website(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(self.WEBSITE))
        self.win.show_toast("已打开官网", self.WEBSITE, seconds=4)

    def browse_dir(self):'''
assert s.count(old) == 1
s = s.replace(old, new)

if "VERSION" not in s.split("class SettingsPage")[0]:
    s = s.replace("from core.config import cfg", "from core.config import VERSION, cfg", 1)
p.write_text(s, "utf-8")
print("website btn added:", "WEBSITE" in s)