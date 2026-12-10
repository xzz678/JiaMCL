from pathlib import Path

p = Path(__file__).resolve().parent.parent / "ui" / "music_native.py"
t = p.read_text("utf-8")

# ---- Row: 收藏小按钮
old = '''        dur = QLabel(_fmt((song.get("seconds") or 0) * 1000))
        dur.setStyleSheet("color:#98A2B3; font-size:11.5px;")
        lay.addWidget(dur)
'''
new = '''        dur = QLabel(_fmt((song.get("seconds") or 0) * 1000))
        dur.setStyleSheet("color:#98A2B3; font-size:11.5px;")
        lay.addWidget(dur)

        self.song = song
        self.heart = None
        if getattr(page, "local_like", False):
            self.heart = QPushButton("")
            self.heart.setObjectName("Heart")
            self.heart.setFixedSize(26, 26)
            self.heart.setFlat(True)
            self.heart.setCursor(Qt.PointingHandCursor)
            self.heart.setStyleSheet(
                "QPushButton{border:none; background:transparent; font-size:15px;"
                " color:%s;} QPushButton:hover{color:%s;}"
                % (_theme.MUTED, PRIMARY))
            self._sync_heart()
            self.heart.clicked.connect(lambda _=False, s=song: self.page.toggle_like_song(s))
            lay.addWidget(self.heart)
'''
assert old in t
t = t.replace(old, new, 1)

# ---- Row: _sync_heart 方法
old = '''        self.play.clicked.connect'''
# 插入到 _set_cover 之前更稳
anchor = '''    def _set_cover(self, pm):'''
new_m = '''    def _sync_heart(self):
        if self.heart is None:
            return
        liked = self.page.is_liked(self.song)
        self.heart.setText("\\u2665" if liked else "\\u2661")
        self.heart.setToolTip("取消收藏" if liked else "收藏到「我喜欢」")

    def _set_cover(self, pm):
'''
assert anchor in t
t = t.replace(anchor, new_m, 1)

# ---- NativeQQPage: class flag
old = '''class NativeQQPage(QWidget):
    def __init__(self, win):'''
new = '''class NativeQQPage(QWidget):
    local_like = True      # 心形收藏（本地「我喜欢」）

    def __init__(self, win):'''
assert old in t
t = t.replace(old, new, 1)

# ---- 顶栏加「我喜欢」按钮（放在 微信登录 与 退出登录 之间）
old = '''        self.logout_btn = QPushButton("退出登录")'''
new = '''        self.like_btn = QPushButton("  我喜欢")
        self.like_btn.setObjectName("Ghost")
        self.like_btn.setCursor(Qt.PointingHandCursor)
        self.like_btn.setToolTip("本地「我喜欢」歌单：在列表里点 ♡ 收藏")
        self.like_btn.clicked.connect(self.load_like)
        bl.addWidget(self.like_btn)

        self.logout_btn = QPushButton("退出登录")'''
assert old in t
t = t.replace(old, new, 1)

# ---- 播放时通知浮标（带上自己这页）
old = '''            self.win.music.on_online_start()'''
new = '''            self.win.music.on_online_start(self)'''
assert old in t
t = t.replace(old, new, 1)

# ---- 我喜欢：存取 + 收藏 + 列表
old = '''    # ---------------- 搜索
    def do_search(self):'''
new = '''    # ---------------- 我喜欢（本地收藏，QQ 音乐没有可用的云歌单接口）
    def _likes_path(self):
        return Path(DATA_DIR) / "qq_likes.json"

    def like_store(self):
        if getattr(self, "_likes_loaded", False):
            return self._likes
        self._likes = []
        try:
            import json
            raw = json.loads(self._likes_path().read_text("utf-8"))
            if isinstance(raw, list):
                self._likes = [r for r in raw if isinstance(r, dict) and r.get("mid")]
        except Exception:
            self._likes = []
        self._likes_loaded = True
        return self._likes

    def _save_likes(self):
        try:
            import json
            p = self._likes_path()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(self._likes, ensure_ascii=False, indent=1), "utf-8")
        except Exception:
            pass

    def is_liked(self, song):
        mid = (song or {}).get("mid") or ""
        if not mid:
            return False
        return any(r.get("mid") == mid for r in self.like_store())

    def toggle_like_song(self, song):
        mid = (song or {}).get("mid") or ""
        if not mid:
            return
        store = self.like_store()
        for i, r in enumerate(store):
            if r.get("mid") == mid:
                store.pop(i)
                self._save_likes()
                self._refresh_hearts()
                self.win.show_toast("已取消喜欢", song.get("name", ""), seconds=2)
                return
        store.append({k: song.get(k) for k in
                      ("mid", "name", "singer", "album", "albummid", "vip", "seconds")})
        self._save_likes()
        self._refresh_hearts()
        self.win.show_toast("已加入我喜欢", song.get("name", ""), seconds=2)

    def update_like_button(self):
        try:
            self.like_btn.setText("  我喜欢 %d" % len(self.like_store()))
        except Exception:
            pass

    def _refresh_hearts(self):
        self.update_like_button()
        for i in range(self.list_box.count()):
            w = self.list_box.itemAt(i).widget()
            if isinstance(w, Row):
                w._sync_heart()

    def load_like(self):
        rows = self.like_store()
        if not rows:
            self._fill([], "")
            self.hint.setText("「我喜欢」还没有歌：在列表里点 ♡ 收藏")
            return
        self._fill(rows, "")
        self.hint.setText("我喜欢 · 共 %d 首（本地收藏）" % len(rows))

    # ---------------- 搜索
    def do_search(self):'''
assert old in t
t = t.replace(old, new, 1)

# ---- 进页面顺手刷一下收藏数
old = '''    def refresh(self):
        if not self.songs and not self._loading_recommend:'''
new = '''    def refresh(self):
        try:
            self.update_like_button()
        except Exception:
            pass
        if not self.songs and not self._loading_recommend:'''
assert old in t
t = t.replace(old, new, 1)

p.write_text(t, "utf-8")
print("music_native.py patched")
