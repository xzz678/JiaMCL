from pathlib import Path

p = Path(__file__).resolve().parent.parent / "ui" / "music_native.py"
t = p.read_text("utf-8")

old = '''        self.play_btn = icon_button("play", PRIMARY_DARK, 16, "", "Soft", "播放 / 暂停")
        self.play_btn.setFixedSize(34, 34)
        self.play_btn.clicked.connect(self.toggle_play)
        pl.addWidget(self.play_btn)

        info = QVBoxLayout()'''
new = '''        # 左侧改为专辑封面：点一下进全屏歌词
        self.bar_cover = ClickLabel()
        self.bar_cover.setFixedSize(44, 44)
        self.bar_cover.setAlignment(Qt.AlignCenter)
        self.bar_cover.setText("♪")
        self.bar_cover.setCursor(Qt.PointingHandCursor)
        self.bar_cover.setToolTip("点封面进入全屏歌词")
        self.bar_cover.setStyleSheet(
            "background:#F1F3F7; border-radius:10px; color:#A9B2BF; font-size:15px;")
        self.bar_cover.clicked.connect(self.open_immersive)
        pl.addWidget(self.bar_cover)

        # 播放 / 暂停挪到右边，和上一首 / 下一首排在一起
        self.play_btn = icon_button("play", PRIMARY_DARK, 16, "", "Soft", "播放 / 暂停")
        self.play_btn.setFixedSize(34, 34)
        self.play_btn.clicked.connect(self.toggle_play)

        info = QVBoxLayout()'''
assert old in t
t = t.replace(old, new, 1)

old = '''        prev = icon_button("prev", PRIMARY_DARK, 14, "", "Soft", "上一首")
        prev.clicked.connect(self.prev_track)
        pl.addWidget(prev)
        nxt = icon_button("next", PRIMARY_DARK, 14, "", "Soft", "下一首")'''
new = '''        prev = icon_button("prev", PRIMARY_DARK, 14, "", "Soft", "上一首")
        prev.clicked.connect(self.prev_track)
        pl.addWidget(prev)
        pl.addWidget(self.play_btn)
        nxt = icon_button("next", PRIMARY_DARK, 14, "", "Soft", "下一首")'''
assert old in t
t = t.replace(old, new, 1)

# 封面更新
old = '''    # ---------------- 播放
    # ---------------- 封面'''
new = '''    # ---------------- 播放条封面
    def set_bar_cover(self, song):
        mid = (song or {}).get("albummid") or ""
        if not mid:
            self.bar_cover.setPixmap(QPixmap())
            self.bar_cover.setText("♪")
            return
        self.load_cover(mid, 44, self._set_bar_cover)

    def _set_bar_cover(self, pm):
        if pm is None or pm.isNull():
            return
        self.bar_cover.setText("")
        self.bar_cover.setPixmap(_round_pixmap(
            pm.scaled(44, 44, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation), 10))

    # ---------------- 封面'''
assert old in t
t = t.replace(old, new, 1)

# play_index 里更新封面
old = '''        self.now_title.setText(song["name"])
        self.now_meta.setText(f"{song['singer']} · 正在获取播放地址…")'''
new = '''        self.now_title.setText(song["name"])
        self.now_meta.setText(f"{song['singer']} · 正在获取播放地址…")
        self.set_bar_cover(song)'''
assert old in t
t = t.replace(old, new, 1)

# refresh 里恢复封面
old = '''        logged = self.qq.logged_in
        self.state_badge.setText(self.qq.display_name() if logged else "未登录")'''
new = '''        if 0 <= self.index < len(self.songs):
            self.set_bar_cover(self.songs[self.index])
        logged = self.qq.logged_in
        self.state_badge.setText(self.qq.display_name() if logged else "未登录")'''
assert old in t
t = t.replace(old, new, 1)

p.write_text(t, "utf-8")
print("player bar patched")
