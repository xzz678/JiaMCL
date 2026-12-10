from pathlib import Path

p = Path(__file__).resolve().parent.parent / "ui" / "music.py"
t = p.read_text("utf-8")

# 1) 字段
old = """        self.online_page = None
        self.setFixedSize"""
new = """        self.online_page = None
        self.online_pages = []
        self.active_page = None
        self.setFixedSize"""
assert old in t
t = t.replace(old, new, 1)

# 2) attach_online + _online_player 整段
start = t.index("    # ------------------------------------------------------------ 在线音乐接入")
end = t.index("    # ------------------------------------------------------------ 播放控制")
new_block = '''    # ------------------------------------------------------------ 在线音乐接入
    def attach_online(self, page):
        """把在线音乐页接进来（QQ / 网易云各接一次）：共用进度环、左键暂停、右键下一首。"""
        if page is None or page in self.online_pages:
            return
        pl = getattr(page, "player", None)
        if pl is None:
            return
        self.online_pages.append(page)
        if self.active_page is None:
            self.active_page = page
            self.online_page = page
        pl.positionChanged.connect(self._on_pos)
        pl.durationChanged.connect(self._on_dur)
        pl.playbackStateChanged.connect(lambda *_a: self.update())

    def _live_page(self):
        """当前在放的在线页：优先最后一次点播的那一页。"""
        order = ([self.active_page] if self.active_page is not None else []) + self.online_pages
        for pg in order:
            pl = getattr(pg, "player", None) if pg is not None else None
            if pl is None:
                continue
            try:
                if (not pl.source().isEmpty()
                        and pl.playbackState() != QMediaPlayer.StoppedState):
                    return pg
            except Exception:
                continue
        return self.active_page

    def _online_player(self):
        pg = self._live_page()
        pl = getattr(pg, "player", None) if pg is not None else None
        if pl is None:
            return None
        try:
            if pl.source().isEmpty():
                return None
            if pl.playbackState() == QMediaPlayer.StoppedState:
                return None
        except Exception:
            return None
        return pl

    def on_online_start(self, page=None):
        """在线歌开始播：本地音乐让位，浮标同步显示这一页的进度与播放状态。"""
        if page is not None and page in self.online_pages:
            self.active_page = page
            self.online_page = page
        if self.player is not None:
            try:
                self.player.stop()
            except Exception:
                pass
        self._pos = self._dur = 0
        pg = self._live_page()
        name, src = "", ""
        try:
            idx = pg.index
            if 0 <= idx < len(pg.songs):
                s = pg.songs[idx]
                name = "%s - %s" % (s.get("name", ""), s.get("singer", ""))
            src = "网易云音乐" if "Netease" in type(pg).__name__ else "QQ 音乐"
        except Exception:
            name, src = "", ""
        self.setToolTip("%s　%s\\n左键 暂停 / 继续　右键 下一首" % (src, name))
        self.show()
        self.raise_()
        self.update()

'''
t = t[:start] + new_block + t[end:]

# 3) toggle / next 用 _live_page
t = t.replace("""        page = self.online_page
        online = self._online_player()
        if online is not None and page is not None:""",
              """        page = self._live_page()
        online = self._online_player()
        if online is not None and page is not None:""", 1)
t = t.replace("""        page = self.online_page
        if page is not None and (auto or self._online_player() is not None):""",
              """        page = self._live_page()
        if page is not None and (auto or self._online_player() is not None):""", 1)

p.write_text(t, "utf-8")
print("music.py patched")
