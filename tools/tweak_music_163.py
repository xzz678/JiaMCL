from pathlib import Path

p = Path(__file__).resolve().parent.parent / "ui" / "music_163.py"
t = p.read_text("utf-8")

old = '''        self.like_btn.setVisible(False)

        self.login_btn.setText("  网易云登录")'''
new = '''        self.like_btn.setVisible(True)

        self.login_btn.setText("  网易云登录")

        # 全屏歌词按钮（父类靠点歌名进沉浸式，这里给一个显式入口）
        self.immersive_btn = QPushButton("  全屏歌词")
        self.immersive_btn.setObjectName("Ghost")
        self.immersive_btn.setCursor(Qt.PointingHandCursor)
        self.immersive_btn.clicked.connect(self.open_immersive)
        if bl is not None:
            bl.insertWidget(bl.count() - 1, self.immersive_btn)'''
assert old in t, "anchor 1"
t = t.replace(old, new, 1)

old2 = '''    def refresh(self):
        super().refresh()
        if hasattr(self, "like_btn"):
            self.like_btn.setVisible(self.qq.logged_in)'''
new2 = '''    def refresh(self):
        super().refresh()
        self.wx_btn.hide()
        if hasattr(self, "like_btn"):
            self.like_btn.setVisible(True)
            self.like_btn.setToolTip("同步手机网易云的「我喜欢的音乐」" if self.qq.logged_in
                                     else "先登录网易云再同步")'''
assert old2 in t, "anchor 2"
t = t.replace(old2, new2, 1)
p.write_text(t, "utf-8")
print("music_163 tweaked")
