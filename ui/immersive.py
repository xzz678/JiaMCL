"""沉浸式全屏歌词：封面 + 播放控制 + 连续滚动的逐字歌词。

重写重点：
- 歌词使用 16ms 帧计时 + 临界阻尼弹簧滚动，换句时速度连续，不跳变；
- 当前句按播放进度连续擦亮（裁切绘制，不再逐字做上百次 drawStaticText）；
- 每行排版结果按宽度/字号缓存，舞台只重画可见的 ±3 行；
- 全屏切换时不再反复生成长图，背景模糊图去抖缓存，切换和滚动都不卡；
- 支持 F11 / Esc / 空格 / 左右切歌 / 上下快进快退。
"""
import bisect
import math
import re
import time

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (QColor, QFont, QFontMetrics, QImage, QLinearGradient,
                           QPainter, QPainterPath, QPixmap, QStaticText)
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, \
    QSlider, QVBoxLayout, QWidget

from . import theme as _theme
from .theme import PRIMARY, icon_button, make_icon

try:
    from PySide6.QtMultimedia import QMediaPlayer
except Exception:
    QMediaPlayer = None


def _blur(pm: QPixmap, radius: int = 40) -> QPixmap:
    """把较低的封面副本糊成背景（只在新歌时做一次）。"""
    if pm.isNull():
        return pm
    from PySide6.QtWidgets import (QGraphicsBlurEffect, QGraphicsPixmapItem,
                                   QGraphicsScene)
    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(pm)
    eff = QGraphicsBlurEffect()
    eff.setBlurRadius(radius)
    item.setGraphicsEffect(eff)
    scene.addItem(item)
    out = QImage(pm.size(), QImage.Format_ARGB32)
    out.fill(Qt.transparent)
    p = QPainter(out)
    scene.render(p, QRectF(out.rect()), QRectF(pm.rect()))
    p.end()
    return QPixmap.fromImage(out)


def _rounded(pm: QPixmap, radius: int) -> QPixmap:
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


def _fmt(ms) -> str:
    try:
        s = int(ms) // 1000
    except Exception:
        s = 0
    if s < 0:
        s = 0
    return f"{s // 60}:{s % 60:02d}"


class LyricStage(QWidget):
    """歌词画布：弹簧滚动 + 当前句连续擦亮 + 邻句淡出。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.lines = []
        self._times = []
        self.cur = -1
        self.progress = 0.0
        self._span = 4000
        self._placeholder = ""
        self._pos = 0.0
        self._vel = 0.0
        self._target = 0.0
        self._cache = {}
        self._cache_w = -1
        self._cache_h = -1
        self._scale = 1.0
        self._anim_timer = QTimer(self)
        self._anim_timer.setTimerType(Qt.PreciseTimer)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._anim_step)
        self._last_anim = time.monotonic()
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.setMinimumHeight(320)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    # -------- 外部接口
    def set_backdrop(self, pm):
        # 舞台使用自己的纯深色渐变底，避免每帧 blit 大图造成全屏卡顿
        self.update()

    def set_placeholder(self, text):
        self.lines = []
        self._times = []
        self.cur = -1
        self.progress = 0.0
        self._placeholder = str(text or "")
        self._anim_timer.stop()
        self._cache.clear()
        self.update()

    def set_lines(self, lines):
        self.lines = [(int(ms), str(text or "")) for ms, text in (lines or [])]
        self._times = [ms for ms, _text in self.lines]
        self.cur = -1
        self.progress = 0.0
        self._span = 4000
        self._pos = 0.0
        self._vel = 0.0
        self._target = 0.0
        self._placeholder = ""
        self._anim_timer.stop()
        self._cache.clear()
        self.update()

    def set_pos(self, pos):
        if not self.lines:
            return
        idx = bisect.bisect_right(self._times, int(pos)) - 1
        if idx < 0:
            idx = 0
        start = self.lines[idx][0]
        end = self._times[idx + 1] if idx + 1 < len(self._times) else start + 4000
        span = max(1, end - start)
        prog = max(0.0, min(1.0, (pos - start) / span))
        changed = False
        if idx != self.cur:
            first = self.cur < 0
            self.cur = idx
            if first:
                self._pos = float(idx)
                self._vel = 0.0
                self._target = float(idx)
            else:
                self._target = float(idx)
                if not self._anim_timer.isActive():
                    self._last_anim = time.monotonic()
                    self._anim_timer.start()
            changed = True
        if changed or abs(prog - self.progress) > 0.0004:
            self.progress = prog
            self._span = span
            self.update()

    # -------- 弹簧滚动
    def _anim_step(self):
        now = time.monotonic()
        dt = max(0.001, min(0.05, now - self._last_anim))
        self._last_anim = now
        # 临界阻尼弹簧（response=0.42s, damping=0.92）：速度连续，略带回弹
        steps = max(1, int(math.ceil(dt / 0.008)))
        h = dt / steps
        w = 2.0 * math.pi / 0.42
        k = w * w
        c = 2.0 * 0.92 * w
        for _ in range(steps):
            a = -k * (self._pos - self._target) - c * self._vel
            self._vel += a * h
            self._pos += self._vel * h
        if abs(self._pos - self._target) < 0.0008 and abs(self._vel) < 0.02:
            self._pos = self._target
            self._vel = 0.0
            self._anim_timer.stop()
        self.update()

    # -------- 排版缓存
    def _entry(self, i, bucket):
        w = self.width()
        if w != self._cache_w or self.height() != self._cache_h:
            self._cache.clear()
            self._cache_w = w
            self._cache_h = self.height()
            self._scale = max(1.0, min(1.35, self.height() / 640.0))
        key = (i, bucket)
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        active = bucket == 0
        f = QFont(self.font())
        f.setPixelSize(int(round((34 if active else (23 if bucket == 1 else 21))
                                 * self._scale)))
        f.setBold(active)
        fm = QFontMetrics(f)
        text = self.lines[i][1]
        parts = self._wrap(fm, text, max(80, w - 64))
        rows = len(parts)
        step_y = fm.height() + int(6 * self._scale)
        block_h = max(step_y, rows * step_y)
        top = -block_h / 2 + fm.ascent()
        items = []
        for k, part in enumerate(parts):
            width = fm.horizontalAdvance(part)
            items.append((QStaticText(part), (w - width) / 2,
                          top + k * step_y, width, max(1, len(part))))
        entry = (f, fm, items)
        self._cache[key] = entry
        if len(self._cache) > 48:
            self._cache.clear()
            self._cache[key] = entry
        return entry

    @staticmethod
    def _wrap(fm, text, maxw):
        if maxw <= 40 or not text:
            return [text]
        if fm.horizontalAdvance(text) <= maxw:
            return [text]
        parts = []
        rest = text
        while rest and len(parts) < 3:
            if fm.horizontalAdvance(rest) <= maxw:
                parts.append(rest)
                rest = ""
                break
            lo, hi = 1, len(rest)
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if fm.horizontalAdvance(rest[:mid]) <= maxw:
                    lo = mid
                else:
                    hi = mid - 1
            parts.append(rest[:lo])
            rest = rest[lo:]
        if rest:
            parts[-1] = fm.elidedText(parts[-1] + " " + rest, Qt.ElideRight, maxw)
        return parts

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._cache.clear()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        r = self.rect()
        bg = QLinearGradient(0, 0, 0, r.height())
        bg.setColorAt(0.0, QColor("#0C131D"))
        bg.setColorAt(0.5, QColor("#080D15"))
        bg.setColorAt(1.0, QColor("#05080E"))
        p.fillRect(r, bg)
        if not self.lines or self.cur < 0:
            if self._placeholder:
                f = QFont(self.font())
                f.setPixelSize(int(18 * max(1.0, min(1.35, r.height() / 640.0))))
                p.setFont(f)
                p.setPen(QColor("#738195"))
                p.drawText(r, Qt.AlignCenter, self._placeholder)
            p.end()
            return
        cy = r.height() * 0.5
        line_h = 88.0 * self._scale
        d = self._pos
        lo = int(math.floor(d)) - 3
        hi = int(math.floor(d)) + 3
        for i in range(lo, hi + 1):
            if i < 0 or i >= len(self.lines):
                continue
            if not self.lines[i][1]:
                continue
            dy = i - d
            if abs(dy) > 3.5:
                continue
            bucket = 0 if i == self.cur else (1 if abs(dy) <= 1.45 else 2)
            f, fm, items = self._entry(i, bucket)
            p.setFont(f)
            cy_i = cy + dy * line_h
            if bucket != 0:
                near = bucket == 1
                alpha = int((148 if near else 62) * max(0.0, 1.0 - abs(dy) / 3.5))
                p.setPen(QColor(232, 239, 248, max(0, alpha)))
                for st, x, y, _w, _n in items:
                    # QStaticText 的 y 是 top-left 坐标：entry 里的 y 带了 ascent，
                    # 这里先移到行框顶部再加回它，避免整行被向下多推一个 ascent。
                    p.drawStaticText(int(round(x)),
                                     int(round(cy_i - fm.ascent() + y)), st)
                continue
            # 当前句：整行画暗色底，再用裁切区域连续擦亮；没有逐字 draw 调用。
            total = sum(n for _st, _x, _y, _w, n in items)
            cut = self.progress * total
            used = 0
            dim = QColor(226, 233, 245, 104)
            bright = QColor(248, 251, 255)
            for st, x, y, width, n in items:
                xx, yy = int(round(x)), int(round(cy_i - fm.ascent() + y))
                p.setPen(dim)
                p.drawStaticText(xx, yy, st)
                take = max(0.0, min(float(n), cut - used))
                if take > 0:
                    frac = take / n
                    p.save()
                    # 裁切矩形与 QStaticText 的 top-left 绘制位置对齐，确保擦亮
                    # 部分和原文完全重合，不再出现「亮条浮在文字上方」的错位。
                    p.setClipRect(QRectF(x - 1, yy - 2,
                                         width * frac + 3, fm.height() + 8))
                    p.setPen(bright)
                    p.drawStaticText(xx, yy, st)
                    p.restore()
                used += n
        p.end()


class LyricsPanel(QWidget):
    """嵌入主程序音乐页的纯歌词视图（不是独立窗口，也没有单独的封面栏）。

    正常显示时只覆盖当前音乐页的内容区域，主窗口侧栏 / 标题栏仍属于主程序；
    返回后恢复原来的歌曲列表。歌词舞台填满整个面板，不再切出一个「歌词框」。
    """

    def __init__(self, win, page):
        super().__init__(page)
        self.win = win
        self.page = page
        self.lyrics = []
        self._song_gen = 0
        self._opened = False
        self._playing = None
        self._cover_src = QPixmap()
        self.setObjectName("LyricsPanel")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("#LyricsPanel{background:#070B12;}")
        self.setFocusPolicy(Qt.StrongFocus)

        self.stage = LyricStage(self)
        self.stage.setGeometry(self.rect())
        self.stage.lower()

        # 全屏时左侧的专辑封面；正常页内歌词模式下隐藏
        self.cover = QLabel(self)
        self.cover.setAlignment(Qt.AlignCenter)
        self.cover.setText("♪")
        self.cover.setStyleSheet(
            "QLabel{background:rgba(16,22,32,190); color:#7F8CA0;"
            " border:1px solid rgba(255,255,255,26); border-radius:22px;"
            " font-size:36px;}")
        self.cover.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.cover.hide()

        self.back_btn = QPushButton("← 返回音乐", self)
        self.back_btn.setCursor(Qt.PointingHandCursor)
        self.back_btn.setToolTip("返回歌曲列表 (Esc)")
        self.back_btn.setStyleSheet(
            "QPushButton{color:#DCE7F4; background:rgba(8,14,24,176);"
            " border:1px solid rgba(255,255,255,32); border-radius:15px;"
            " padding:5px 13px; font-size:12px;}"
            "QPushButton:hover{background:rgba(255,255,255,26); color:#FFFFFF;}")
        self.back_btn.clicked.connect(self.hide_me)

        self._is_fullscreen = False
        self.full_btn = QPushButton("  全屏", self)
        self.full_btn.setIcon(make_icon("fullscreen", "#DCE7F4", 14))
        self.full_btn.setCursor(Qt.PointingHandCursor)
        self.full_btn.setToolTip("整屏显示歌词 (F11)")
        self.full_btn.setStyleSheet(
            "QPushButton{color:#DCE7F4; background:rgba(8,14,24,176);"
            " border:1px solid rgba(255,255,255,32); border-radius:15px;"
            " padding:5px 13px; font-size:12px;}"
            "QPushButton:hover{background:rgba(255,255,255,26); color:#FFFFFF;}")
        self.full_btn.clicked.connect(self._toggle_fullscreen)

        self.hint = QLabel("Esc 返回  ·  空格 播放  ·  ←→ 切歌  ·  ↑↓ 快进快退  ·  F11 全屏", self)
        self.hint.setStyleSheet("color:rgba(182,196,216,150); font-size:11px;"
                                " background:transparent;")
        self.hint.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self._tick)

        page.installEventFilter(self)
        self.hide()
        self._place_overlays()

    def eventFilter(self, obj, event):  # noqa: N802
        if obj is self.page and event.type() == QEvent.Resize:
            self.setGeometry(self.page.rect())
            self._place_overlays()
        elif (obj is self.page and event.type() == QEvent.KeyPress
              and self.isVisible()):
            # 点击「歌词」按钮后按钮仍可能持有焦点，按键先由仍属于音乐页的
            # 事件过滤器转给歌词面板，避免 Esc / 空格失效。
            self.keyPressEvent(event)
            return True
        return super().eventFilter(obj, event)

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._place_overlays()

    def _layout_content(self):
        """全屏：左侧封面 + 右侧歌词；页内普通模式：歌词铺满整页。"""
        if self._is_fullscreen and self._opened:
            w, h = self.width(), self.height()
            if w < 10 or h < 10:
                return
            cover = min(460, max(220, min(int(h * 0.52), int(w * 0.30))))
            left_x = max(28, int((w * 0.30 - cover) / 2))
            top = (h - cover) // 2
            self.cover.setGeometry(left_x, top, cover, cover)
            # 封面裁切为圆角正方形（保持比例裁切，不拉伸）
            if not self._cover_src.isNull():
                src = self._cover_src.scaled(cover, cover, Qt.KeepAspectRatioByExpanding,
                                             Qt.SmoothTransformation)
                sw, sh = src.width(), src.height()
                x = max(0, (sw - cover) // 2)
                y = max(0, (sh - cover) // 2)
                pm = _rounded(src.copy(x, y, min(cover, sw), min(cover, sh)),
                              max(12, int(cover * 0.055)))
                self.cover.setPixmap(pm)
                self.cover.setText("")
            else:
                self.cover.setPixmap(QPixmap())
                self.cover.setText("♪")
            self.cover.show()
            self.cover.raise_()
            edge = min(w - 220, left_x + cover + max(28, int(w * 0.035)))
            self.stage.setGeometry(max(0, edge), 0, w - max(0, edge), h)
        else:
            self.cover.hide()
            self.stage.setGeometry(self.rect())

    def _place_overlays(self):
        self._layout_content()
        self.back_btn.adjustSize()
        self.back_btn.move(22, 16)
        self.full_btn.adjustSize()
        self.full_btn.move(max(22, self.width() - self.full_btn.width() - 22), 16)
        self.hint.adjustSize()
        x = max(16, (self.width() - self.hint.width()) // 2)
        y = max(16, self.height() - self.hint.height() - 14)
        self.hint.move(x, y)
        self.back_btn.raise_()
        self.full_btn.raise_()
        self.hint.raise_()

    # ------------------------------------------------------------ 对外
    def open(self):
        self._opened = True
        self.setGeometry(self.page.rect())
        self.stage.setGeometry(self.rect())
        self.show()
        self.raise_()
        self.setFocus()
        self._place_overlays()
        self.refresh_song()
        if not self.timer.isActive():
            self.timer.start()
        QTimer.singleShot(0, self.setFocus)

    def _toggle_fullscreen(self):
        self._set_fullscreen(not self._is_fullscreen)

    def _set_fullscreen(self, on):
        on = bool(on)
        if on == self._is_fullscreen:
            return
        fn = getattr(self.win, "set_lyrics_fullscreen", None)
        if fn is None:
            return
        try:
            fn(on)
        except Exception:
            return
        self._is_fullscreen = on
        self.full_btn.setText("  退出全屏" if on else "  全屏")
        self.full_btn.adjustSize()
        self._place_overlays()
        QTimer.singleShot(0, self.setFocus)

    def hide_me(self):
        if self._is_fullscreen:
            self._set_fullscreen(False)
        self._opened = False
        self.timer.stop()
        self.stage._anim_timer.stop()
        self.hide()
        try:
            self.page.setFocus()
        except Exception:
            pass

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        # 从别的页面切回音乐页时，如果歌词视图还开着，继续随时间滚动
        if self._opened and not self.timer.isActive():
            self.timer.start()

    def hideEvent(self, event):  # noqa: N802
        self.timer.stop()
        super().hideEvent(event)

    # ------------------------------------------------------------ 歌曲
    def refresh_song(self):
        self._song_gen += 1
        gen = self._song_gen
        page = self.page
        songs = getattr(page, "songs", [])
        idx = getattr(page, "index", -1)
        song = songs[idx] if 0 <= idx < len(songs) else None
        if song:
            self._load_lyric(song, gen)
            self._load_cover(song, gen)
        else:
            self.lyrics = []
            self.stage.set_placeholder("选择一首歌开始播放")
            self._cover_src = QPixmap()
            self._place_overlays()
        self._last_playing = None
        self.update()

    def _load_cover(self, song, gen):
        mid = song.get("albummid") or ""
        if not mid:
            self._cover_src = QPixmap()
            self._place_overlays()
            return

        def got(pm, g=gen):
            if g != self._song_gen:
                return
            self._cover_src = pm if (pm is not None and not pm.isNull()) else QPixmap()
            self._place_overlays()

        try:
            self.page.load_cover(mid, 800, got)
        except Exception:
            pass

    def _load_lyric(self, song, gen):
        self.lyrics = []
        self.stage.set_placeholder("正在加载歌词…")
        mid = song.get("mid") or ""
        if not mid:
            self.stage.set_placeholder("暂无歌词")
            return
        qq = self.page.qq
        from .workers import MEDIA_POOL, run_job

        job = run_job(lambda sig: qq.lyric(mid), pool=MEDIA_POOL)

        def done(text, g=gen):
            if g != self._song_gen:
                return
            self._on_lyric(text)

        def failed(_e, g=gen):
            if g == self._song_gen:
                self.stage.set_placeholder("歌词加载失败")

        job.signals.done.connect(done)
        job.signals.error.connect(failed)

    def _on_lyric(self, text):
        if not text or not str(text).strip():
            self.lyrics = []
            self.stage.set_placeholder("暂无歌词")
            return
        self.lyrics = parse_lrc(text)
        if not self.lyrics:
            self.stage.set_placeholder("暂无滚动歌词")
            return
        self.stage.set_lines(self.lyrics)
        pl = getattr(self.page, "player", None)
        if pl is not None:
            try:
                self._sync_lyric(pl.position())
            except Exception:
                pass

    def _tick(self):
        if not self.isVisible():
            self.timer.stop()
            return
        pl = getattr(self.page, "player", None)
        if pl is None:
            return
        try:
            pos = pl.position()
        except Exception:
            return
        self._sync_lyric(pos)

    def _sync_lyric(self, pos):
        self.stage.set_pos(pos)

    # ------------------------------------------------------------ 交互
    def _toggle(self):
        self.page.toggle_play()

    def _prev(self):
        self.page.prev_track()
        self.refresh_song()

    def _next(self):
        self.page.next_track(False)
        self.refresh_song()

    def _seek_by(self, delta):
        pl = getattr(self.page, "player", None)
        if pl is None:
            return
        try:
            pl.setPosition(max(0, min(pl.duration(), pl.position() + delta)))
        except Exception:
            pass

    def retheme(self):
        # 歌词面板只用中性白 / 灰文字，不持有强调色；主题切换后刷新舞台即可
        self.stage.update()

    def keyPressEvent(self, event):  # noqa: N802
        k = event.key()
        if k == Qt.Key_Escape:
            if self._is_fullscreen:
                self._set_fullscreen(False)
            else:
                self.hide_me()
            return
        if k == Qt.Key_F11:
            self._toggle_fullscreen()
            return
        if k == Qt.Key_Space:
            self._toggle()
            return
        if k == Qt.Key_Left:
            self._prev()
            return
        if k == Qt.Key_Right:
            self._next()
            return
        if k in (Qt.Key_Up, Qt.Key_Down):
            self._seek_by(5000 if k == Qt.Key_Up else -5000)
            return
        super().keyPressEvent(event)


# 兼容旧导入名；现在它只是一个嵌入音乐页的子控件，不再是独立窗口。
ImmersivePlayer = LyricsPanel


def parse_lrc(text):
    """把 LRC 文本拆成 [(毫秒, 歌词)]，支持 offset 与一行多个时间标签。"""
    out = []
    tag = re.compile(r"\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]")
    meta = re.compile(r"^\[[a-zA-Z]+:")
    staff = re.compile(r"^(作词|作曲|编曲|词|曲|演唱|制作人|监制|出品|录音|混音|"
                       r"和声|吉他|贝斯|鼓|弦乐|统筹|企划|发行|OP|SP|母带|文案)\s*[：:]")
    offset = 0
    raw_lines = (text or "").splitlines()
    # offset 可能出现在任意一行（通常文件末尾），先整体扫描再统一偏移
    for raw in raw_lines:
        moff = re.match(r"^\[offset\s*:\s*([+-]?\d+)\s*\]", raw.strip(), re.I)
        if moff:
            offset = int(moff.group(1))
            break
    for raw in raw_lines:
        line = raw.strip()
        if not line:
            continue
        if re.match(r"^\[offset\s*:", line, re.I):
            continue
        if meta.match(line):
            continue
        if staff.match(tag.sub("", line).strip()):
            continue
        stamps = list(tag.finditer(line))
        content = tag.sub("", line).strip()
        if not stamps or not content:
            continue
        for m in stamps:
            mm = int(m.group(1))
            ss = int(m.group(2))
            frac = m.group(3) or "0"
            ms = int(frac.ljust(3, "0")[:3])
            out.append((max(0, mm * 60000 + ss * 1000 + ms + offset), content))
    out.sort(key=lambda x: x[0])
    return out
