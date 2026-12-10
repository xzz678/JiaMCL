from pathlib import Path

p = Path(__file__).resolve().parent.parent / "ui" / "music_163.py"
t = p.read_text("utf-8")

# 1) 不再自建 like_btn（父类有了），云端收藏不走本地心形
old = '''class NeteasePage(NativeQQPage):
    def __init__(self, win):'''
new = '''class NeteasePage(NativeQQPage):
    local_like = False     # 网易云的心形在手机端，这里不显示收藏按钮

    def __init__(self, win):'''
assert old in t
t = t.replace(old, new, 1)

old = '''        bar = self.login_btn.parentWidget()
        bl = bar.layout() if bar is not None else None
        self.like_btn = QPushButton("  我喜欢")
        self.like_btn.setObjectName("Ghost")
        self.like_btn.setCursor(Qt.PointingHandCursor)
        self.like_btn.setToolTip("同步手机网易云的「我喜欢的音乐」")
        self.like_btn.clicked.connect(self.load_like)
        if bl is not None:
            bl.insertWidget(max(1, bl.indexOf(self.login_btn) - 1), self.like_btn)
        self.like_btn.setVisible(True)

        self.login_btn.setText("  网易云登录")'''
new = '''        bar = self.login_btn.parentWidget()
        bl = bar.layout() if bar is not None else None
        self.like_btn.setToolTip("同步手机网易云的「我喜欢的音乐」")
        self.login_btn.setText("  网易云登录")'''
assert old in t
t = t.replace(old, new, 1)

# 2) refresh 里按钮文案固定
old = '''        if hasattr(self, "like_btn"):
            self.like_btn.setVisible(True)
            self.like_btn.setToolTip("同步手机网易云的「我喜欢的音乐」" if self.qq.logged_in
                                     else "先登录网易云再同步")'''
new = '''        if hasattr(self, "like_btn"):
            self.like_btn.setVisible(True)
            self.like_btn.setText("  我喜欢")
            self.like_btn.setToolTip("同步手机网易云的「我喜欢的音乐」" if self.qq.logged_in
                                     else "先登录网易云再同步")'''
assert old in t
t = t.replace(old, new, 1)

# 3) 云端歌单数量展示
old = '''    # ---------------- 歌曲封面'''
new = '''    def update_like_button(self):
        try:
            self.like_btn.setText("  我喜欢")
        except Exception:
            pass

    # ---------------- 歌曲封面'''
assert old in t
t = t.replace(old, new, 1)

p.write_text(t, "utf-8")
print("music_163.py patched")
