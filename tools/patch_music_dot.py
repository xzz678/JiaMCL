import io
import re

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music.py"
src = io.open(p, encoding="utf-8").read()

# 1) 属性
old = "    def __init__(self, win):\n        super().__init__(win)\n        self.win = win\n"
new = ("    def __init__(self, win):\n        super().__init__(win)\n        self.win = win\n"
       "        self.online_page = None\n")
assert old in src
src = src.replace(old, new)

# 2) 在线页面接入 / 让开本地播放
anchor = "    # ------------------------------------------------------------ 播放控制\n"
assert anchor in src
extra = '''    # ------------------------------------------------------------ 在线音乐接入
    def attach_online(self, page):
        """把 QQ 音乐在线播放页接进来：共用进度环、左键暂停、右键下一首。"""
        self.online_page = page
        pl = getattr(page, "player", None)
        if pl is None:
            return
        pl.positionChanged.connect(self._on_pos)
        pl.durationChanged.connect(self._on_dur)
        pl.playbackStateChanged.connect(lambda *_a: self.update())

    def _online_player(self):
        page = self.online_page
        pl = getattr(page, "player", None) if page is not None else None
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

    def on_online_start(self):
        """在线歌开始播：本地音乐立刻停，浮标亮起来显示在线进度。"""
        if self.player is not None:
            try:
                self.player.stop()
            except Exception:
                pass
        self._pos = self._dur = 0
        page = self.online_page
        name = ""
        try:
            idx = page.index
            if 0 <= idx < len(page.songs):
                s = page.songs[idx]
                name = f"{s.get('name', '')} - {s.get('singer', '')}"
        except Exception:
            name = ""
        self.setToolTip(f"{name}\\n左键 暂停 / 继续　右键 下一首")
        self.show()
        self.raise_()
        self.update()

'''
src = src.replace(anchor, extra + anchor)

# 3) toggle：在线优先
old = '''    def toggle(self):
        if self.player is None or not self.tracks:
            return
        if self.player.playbackState() == QMediaPlayer.PlayingState:'''
new = '''    def toggle(self):
        page = self.online_page
        online = self._online_player()
        if online is not None and page is not None:
            page.toggle_play()
            self.update()
            return
        if self.player is None or not self.tracks:
            return
        if self.player.playbackState() == QMediaPlayer.PlayingState:'''
assert old in src
src = src.replace(old, new)

# 4) next_track：在线优先
old = '''    def next_track(self, auto=False):
        if not self.tracks:
            return'''
new = '''    def next_track(self, auto=False):
        page = self.online_page
        if page is not None and (auto or self._online_player() is not None):
            page.next_track(False)
            self.update()
            return
        if not self.tracks:
            return'''
assert old in src
src = src.replace(old, new)

# 5) 本地开播时停掉在线
old = '''        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.play()
        self._volume()'''
new = '''        page = self.online_page
        if page is not None and getattr(page, "player", None) is not None:
            try:
                page.player.stop()
            except Exception:
                pass
        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.play()
        self._volume()'''
assert old in src
src = src.replace(old, new)

# 6) 进度环用当前在响的那个播放器
old = '''        if self._dur > 0:
            p.setPen(QPen(_dim(base, 215), 3, Qt.SolidLine, Qt.RoundCap))
            span = int(-360 * 16 * min(1.0, self._pos / self._dur))
            p.drawArc(r, 90 * 16, span)

        playing = (self.player is not None
                   and self.player.playbackState() == QMediaPlayer.PlayingState)'''
new = '''        online = self._online_player()
        pos, dur = self._pos, self._dur
        active = online or self.player
        if online is not None:
            try:
                pos, dur = online.position(), online.duration()
            except Exception:
                pos, dur = self._pos, self._dur
        if dur > 0:
            p.setPen(QPen(_dim(base, 215), 3, Qt.SolidLine, Qt.RoundCap))
            span = int(-360 * 16 * min(1.0, pos / dur))
            p.drawArc(r, 90 * 16, span)

        playing = (active is not None
                   and active.playbackState() == QMediaPlayer.PlayingState)'''
assert old in src
src = src.replace(old, new)

io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("music.py patched")
