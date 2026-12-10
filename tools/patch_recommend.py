import io

# ---------------- 1) core：推荐（热歌榜）
p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\qqmusic.py"
src = io.open(p, encoding="utf-8").read()
old = '''    # ---------------- 歌词'''
new = '''    # ---------------- 推荐（热歌榜，进音乐页自动加载）
    def recommend(self, limit: int = 30) -> list:
        url = ("https://c.y.qq.com/v8/fcg-bin/fcg_v8_toplist_cp.fcg?topid=26"
               "&format=json&page=detail&tpl=3&type=top&song_begin=0"
               f"&song_num={int(limit)}&inCharset=utf8&outCharset=utf-8")
        try:
            _, body = self._request(url, headers={"Referer": "https://y.qq.com/"})
            data = json.loads(body.decode("utf-8", "ignore"))
        except Exception:
            return []
        out = []
        for row in data.get("songlist") or []:
            it = row.get("data") or row
            if not isinstance(it, dict):
                continue
            mid = it.get("songmid") or ""
            if not mid:
                continue
            singers = " / ".join((s or {}).get("name", "") for s in (it.get("singer") or []))
            out.append({
                "mid": mid,
                "name": (it.get("songname") or "").strip(),
                "singer": singers,
                "album": it.get("albumname") or "",
                "albummid": it.get("albummid") or "",
                "seconds": int(it.get("interval") or 0),
                "vip": False,
            })
        return out

    # ---------------- 歌词'''
assert old in src
src = src.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("qqmusic recommend ok")

# ---------------- 2) music_native：推荐页 + 推荐按钮
q = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music_native.py"
src = io.open(q, encoding="utf-8").read()

old = '''    def _fill(self, rows, keyword):'''
new = '''    def load_recommend(self):
        """进音乐页时先给一屏推荐（热歌榜）。"""
        if self._loading_recommend:
            return
        self._loading_recommend = True
        self.hint.setText("正在加载推荐…")
        qq = self.qq
        job = run_job(lambda sig: qq.recommend(30))
        job.signals.done.connect(self._on_recommend)
        job.signals.error.connect(self._on_recommend)

    def _on_recommend(self, rows=None):
        self._loading_recommend = False
        if not rows:
            self.hint.setText("推荐没加载出来，直接搜歌吧")
            return
        self._fill(rows, None)

    def _fill(self, rows, keyword):'''
assert old in src
src = src.replace(old, new)

old = '''        if self.songs:
            self.hint.setText(f"「{keyword}」共 {len(self.songs)} 条结果，点「播放」开始听")
        else:
            self.hint.setText("没搜到结果，换个关键词试试")'''
new = '''        if self.songs:
            if keyword:
                self.hint.setText(f"「{keyword}」共 {len(self.songs)} 条结果，点「播放」开始听")
            else:
                self.hint.setText(f"推荐 · 热歌榜 {len(self.songs)} 首，点「播放」开始听")
        else:
            self.hint.setText("没搜到结果，换个关键词试试")'''
assert old in src
src = src.replace(old, new)

old = '''        self._cover_cache = {}
        self.mode = "loop"'''
new = '''        self._cover_cache = {}
        self._loading_recommend = False
        self.mode = "loop"'''
assert old in src
src = src.replace(old, new)

# refresh：第一次进来加载推荐
old = '''    def refresh(self):
        logged = self.qq.logged_in'''
new = '''    def refresh(self):
        if not self.songs and not self._loading_recommend:
            self.load_recommend()
        logged = self.qq.logged_in'''
assert old in src
src = src.replace(old, new)

# 顶栏加「推荐」按钮
old = '''        search_btn = QPushButton("搜索")'''
new = '''        reco_btn = QPushButton("推荐")
        reco_btn.setObjectName("Ghost")
        reco_btn.setCursor(Qt.PointingHandCursor)
        reco_btn.setToolTip("回到热歌榜推荐")
        reco_btn.clicked.connect(self.load_recommend)
        bl.addWidget(reco_btn)

        search_btn = QPushButton("搜索")'''
assert old in src
src = src.replace(old, new)
io.open(q, "w", encoding="utf-8", newline="\n").write(src)
print("music_native recommend ok")
