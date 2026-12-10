import io

ROOT = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"


def edit(rel, pairs):
    p = ROOT + "\\" + rel
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        assert old in s, (rel, old[:70])
        s = s.replace(old, new, 1)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("ok", rel)


# ---------- 侧栏 logo 文字跟随主题 ----------
edit("ui\\main_window.py", [
    ("from .theme import (BORDER, INK, MUTED, PAGE_BG, PRIMARY, PRIMARY_DARK, Avatar,\n"
     "                    Card, make_icon, with_shadow)",
     "from . import theme as _theme\n"
     "from .theme import (BORDER, INK, MUTED, PAGE_BG, PRIMARY, PRIMARY_DARK, Avatar,\n"
     "                    Card, make_icon, with_shadow)"),
    ('        name = QLabel(APP_TITLE)\n'
     '        name.setStyleSheet("font-size:17px; font-weight:800; color:#E9558A; letter-spacing:0.5px;")',
     '        self.name_label = QLabel(APP_TITLE)\n'
     '        self.name_label.setStyleSheet(\n'
     '            f"font-size:17px; font-weight:800; color:{_theme.PRIMARY}; letter-spacing:0.5px;")'),
    ('        text_box.addWidget(name)', '        text_box.addWidget(self.name_label)'),
    ('''    def retint(self):
        for idx, (_, icon) in enumerate(self.ITEMS):''',
     '''    def retint(self):
        self.name_label.setStyleSheet(
            f"font-size:17px; font-weight:800; color:{_theme.PRIMARY}; letter-spacing:0.5px;")
        for idx, (_, icon) in enumerate(self.ITEMS):'''),
    ('''    def retheme(self):
        if hasattr(self, "sidebar"):
            self.sidebar.retint()
        for w in self.findChildren(Card):
            w.update()
        self.update()''',
     '''    def retheme(self):
        if hasattr(self, "sidebar"):
            self.sidebar.retint()
        for page in ("home", "settings"):
            obj = getattr(self, page, None)
            if obj is not None and hasattr(obj, "retheme"):
                try:
                    obj.retheme()
                except Exception:
                    pass
        if hasattr(self, "music"):
            self.music.update()   # 浮标配色跟着主题走
        for w in self.findChildren(Card):
            w.update()
        self.update()'''),
])

# ---------- 首页启动按钮 / 关闭按钮 / 进度条跟随主题 ----------
edit("ui\\pages.py", [
    ('''        self.launch_btn.setStyleSheet(
            "QPushButton{background:#E9558A; color:#FFFFFF; border-radius:10px;"
            "font-size:14px; font-weight:600; padding:0 26px;}"
            "QPushButton:hover{background:#EF6999;}"
            "QPushButton:pressed{background:#C33F6F;}"
            "QPushButton:disabled{background:#F3C9D8; color:#FFFFFF;}"
        )''',
     '''        self.launch_btn.setStyleSheet(self._launch_qss())'''),
    ('''        self.kill_btn.setStyleSheet(
            "QPushButton{background:#FFFFFF; color:#E9558A; border:1.5px solid #F3C9D8;"
            "border-radius:10px; font-size:13.5px; font-weight:600; padding:0 20px;}"
            "QPushButton:hover{background:#FFF4F8; border-color:#E9558A;}"
            "QPushButton:pressed{background:#FCE7EF;}"
        )''',
     '''        self.kill_btn.setStyleSheet(self._kill_qss())'''),
    ('''        self.bar.setStyleSheet(
            "QProgressBar{background:#EAEDF2; border:none; border-radius:4px;}"
            "QProgressBar::chunk{background:#E9558A; border-radius:4px;}"
        )''',
     '''        self.bar.setStyleSheet(self._bar_qss())'''),
])
