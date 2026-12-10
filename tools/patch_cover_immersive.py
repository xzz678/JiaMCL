import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music_native.py"
src = io.open(p, encoding="utf-8").read()

# ---------------- imports
old = '''import os
import urllib.request
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QFont
'''
new = '''import os
import random
import urllib.request
from pathlib import Path

from PySide6.QtCore import QRectF, Qt, QUrl, Signal
from PySide6.QtGui import QFont, QPainter, QPainterPath, QPixmap
'''
assert old in src
src = src.replace(old, new)

# ---------------- 可点击的标签
old = '''class Row(QWidget):'''
new = '''class ClickLabel(QLabel):
    """点一下就能触发（用来点歌名开沉浸式播放）。"""

    clicked = Signal()

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class Row(QWidget):'''
assert old in src
src = src.replace(old, new)

# ---------------- 行内：编号换成封面
old = '''        num = QLabel(str(idx + 1))
        num.setFixedWidth(26)
        num.setAlignment(Qt.AlignCenter)
        num.setStyleSheet("color:#98A2B3; font-size:12px;")
        lay.addWidget(num)
'''
new = '''        self.cover = QLabel(str(idx + 1))
        self.cover.setFixedSize(46, 46)
        self.cover.setAlignment(Qt.AlignCenter)
        self.cover.setStyleSheet(
            "background:#F1F3F7; border-radius:8px; color:#A9B2BF; font-size:11px;")
        lay.addWidget(self.cover)
        self.page.load_cover(song.get("albummid", ""), 46, self._set_cover)
'''
assert old in src
src = src.replace(old, new)

old = '''    def enterEvent(self, event):  # noqa: N802
        self.setStyleSheet("background:#FAFBFC; border-radius:8px;")'''
new = '''    def _set_cover(self, pm):
        if pm is None or pm.isNull():
            return
        self.cover.setText("")
        self.cover.setPixmap(_round_pixmap(
            pm.scaled(46, 46, Qt.KeepAspectRatio, Qt.SmoothTransformation), 8))

    def enterEvent(self, event):  # noqa: N802
        self.setStyleSheet("background:#FAFBFC; border-radius:8px;")'''
assert old in src
src = src.replace(old, new)

# ---------------- 圆角工具函数
old = '''def _fmt(ms) -> str:'''
new = '''def _round_pixmap(pm: QPixmap, radius: int) -> QPixmap:
    if pm.isNull():
        return pm
    out = QPixmap(pm.size())
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(out.rect()), radius, radius)
    p.setClipPath(path)
    p.drawPixmap(0, 0, pm)
    p.end()
    return out


def _fmt(ms) -> str:'''
assert old in src
src = src.replace(old, new)

# ---------------- 页面状态字段
old = '''        self._current_url = ""
        self._local_fallback = False'''
new = '''        self._current_url = ""
        self._local_fallback = False
        self._cover_cache = {}
        self.mode = "loop"
        self.immersive = None'''
assert old in src
src = src.replace(old, new)

# ---------------- 底部条：模式按钮
old = '''        prev = icon_button("prev", PRIMARY_DARK, 14, "", "Soft", "上一首")
        prev.clicked.connect(self.prev_track)'''
new = '''        self.mode_btn = QPushButton("列表循环")
        self.mode_btn.setObjectName("Ghost")
        self.mode_btn.setCursor(Qt.PointingHandCursor)
        self.mode_btn.setToolTip("点击切换：列表循环 / 单曲循环 / 随机播放")
        self.mode_btn.clicked.connect(self.cycle_mode)
        pl.addWidget(self.mode_btn)

        prev = icon_button("prev", PRIMARY_DARK, 14, "", "Soft", "上一首")
        prev.clicked.connect(self.prev_track)'''
assert old in src
src = src.replace(old, new)

# ---------------- 歌名可点击
old = '''        self.now_title = QLabel("未在播放")
        self.now_title.setStyleSheet("font-size:12.5px; font-weight:600;")'''
new = '''        self.now_title = ClickLabel("未在播放")
        self.now_title.setCursor(Qt.PointingHandCursor)
        self.now_title.setToolTip("点歌名进入沉浸式播放")
        self.now_title.clicked.connect(self.open_immersive)
        self.now_title.setStyleSheet("font-size:12.5px; font-weight:600;")'''
assert old in src
src = src.replace(old, new)

# ---------------- 新增方法：封面 / 沉浸式 / 播放模式
old = '''    def play_index(self, idx):
        if not (0 <= idx < len(self.songs)):
            return'''
new = '''    # ---------------- 封面
    def load_cover(self, albummid, size, cb):
        if not albummid:
            cb(None)
            return
        key = (albummid, size)
        pm = self._cover_cache.get(key)
        if pm is not None:
            cb(pm)
            return
        path = Path(DATA_DIR) / "qqmusic_covers" / f"{albummid}_{size}.jpg"
        if path.exists():
            pm = QPixmap(str(path))
            if not pm.isNull():
                self._cover_cache[key] = pm
                cb(pm)
                return
        url = (f"https://y.gtimg.cn/music/photo_new/T002R{size}x{size}M000"
               f"{albummid}.jpg")

        def _cb(data):
            pm = QPixmap()
            if data and pm.loadFromData(data):
                self._cover_cache[key] = pm
                cb(pm)

        job = run_job(lambda sig: self._fetch_cover(url, path))
        job.signals.done.connect(_cb)

    def _fetch_cover(self, url, path):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = r.read()
            if data:
                path.write_bytes(data)
            return data
        except Exception:
            return b""

    # ---------------- 沉浸式播放
    def open_immersive(self):
        if not self.songs:
            self.win.show_toast("还没选歌", "先搜一首并点播放，再进沉浸式", seconds=3)
            return
        if self.immersive is None:
            from .immersive import ImmersivePlayer

            self.immersive = ImmersivePlayer(self.win, self)
        self.immersive.open()

    # ---------------- 播放模式
    def mode_text(self):
        return {"loop": "列表循环", "single": "单曲循环",
                "shuffle": "随机播放"}.get(self.mode, "列表循环")

    def cycle_mode(self):
        order = ("loop", "single", "shuffle")
        self.mode = order[(order.index(self.mode) + 1) % len(order)]
        self.mode_btn.setText(self.mode_text())
        self.win.show_toast("播放模式", self.mode_text(), seconds=2)

    def play_index(self, idx):
        if not (0 <= idx < len(self.songs)):
            return'''
assert old in src
src = src.replace(old, new)

# play_index 里同步沉浸式
old = '''        self.now_title.setText(song["name"])
        self.now_meta.setText(f"{song['singer']} · 正在获取播放地址…")'''
new = '''        self.now_title.setText(song["name"])
        self.now_meta.setText(f"{song['singer']} · 正在获取播放地址…")
        if self.immersive is not None and self.immersive.isVisible():
            self.immersive.refresh_song()'''
assert old in src
src = src.replace(old, new)

# ---------------- 自动切歌按模式
old = '''    def _on_status(self, status):
        if status == QMediaPlayer.EndOfMedia:
            self.next_track(auto=True)'''
new = '''    def _on_status(self, status):
        if status == QMediaPlayer.EndOfMedia:
            self._auto_advance()'''
assert old in src
src = src.replace(old, new)

old = '''    def prev_track(self):
        if not self.songs:
            return'''
new = '''    def _auto_advance(self):
        if not self.songs:
            return
        if self.mode == "single":
            self.play_index(self.index if self.index >= 0 else 0)
            return
        if self.mode == "shuffle" and len(self.songs) > 1:
            idx = self.index
            while idx == self.index:
                idx = random.randrange(len(self.songs))
            self.play_index(idx)
            return
        self.next_track(auto=True)

    def prev_track(self):
        if not self.songs:
            return'''
assert old in src
src = src.replace(old, new)

old = '''    def next_track(self, auto=False):
        if not self.songs:
            return
        self.play_index((self.index + 1) % len(self.songs))'''
new = '''    def next_track(self, auto=False):
        if not self.songs:
            return
        if self.mode == "shuffle" and len(self.songs) > 1:
            idx = self.index
            while idx == self.index:
                idx = random.randrange(len(self.songs))
            self.play_index(idx)
            return
        self.play_index((self.index + 1) % len(self.songs))'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("music_native patched")
