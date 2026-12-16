"""沉浸式播放：盖住整个启动器窗口。

左边歌名 + 封面 + 进度，右边滚动歌词（当前句高亮并自动居中）。
"""
from PySide6.QtCore import QEvent, QRectF, Qt, QTimer
import math
import time
from PySide6.QtGui import (QColor, QFont, QFontMetrics, QImage, QPainter,
                           QPainterPath, QPixmap, QStaticText)
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                               QSlider, QVBoxLayout, QWidget)

# 歌词舞台：只显示当前句上下各 2 句，当前句逐字填充，字号比原来大一档
LINE_H = 84
ACTIVE_SIZE = 34
IDLE_SIZE = 24


def _blur(pm: QPixmap, radius: int = 44) -> QPixmap:
    """把封面糊成背景：用离屏场景渲染一次，之后每帧直接贴图，不重复模糊。"""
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


class LyricStage(QWidget):
    """歌词区：居中显示 5 行，当前句按播放进度逐字点亮。

    性能要点：文字排版（折行 / 字宽 / QStaticText）按「行号 + 宽度」缓存，
    每帧只做贴图 + drawStaticText；背景直接盖一张预先合成好的糊图，
    避免每次刷新都让父窗口重绘 + 重新缩放背景。
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.lines = []
        self.cur = -1
        self.progress = 0.0
        self._backdrop = None
        self._cache = {}
        self._cache_w = -1
        self._span = 4000
        # 向上滚动动画：显示位置 _disp 以行号为单位，在 cur 变化时缓动过去
        self._disp = 0.0
        self._anim_from = 0.0
        self._anim_t0 = 0.0
        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._anim_step)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.setMinimumHeight(360)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_backdrop(self, pm):
        self._backdrop = pm
        self.update()

    def set_lines(self, lines):
        self.lines = list(lines or [])
        self.cur = -1
        self.progress = 0.0
        self._disp = 0.0
        self._anim_timer.stop()
        self._cache.clear()
        self.update()

    def set_pos(self, pos):
        if not self.lines:
            return
        idx = -1
        for i, (ms, _t) in enumerate(self.lines):
            if ms <= pos:
                idx = i
            else:
                break
        if idx < 0:
            idx = 0
        start = self.lines[idx][0]
        end = self.lines[idx + 1][0] if idx + 1 < len(self.lines) else start + 4000
        span = max(1, end - start)
        prog = max(0.0, min(1.0, (pos - start) / span))
        changed = False
        if idx != self.cur:
            self._anim_from = self._disp
            self._anim_t0 = time.monotonic()
            self.cur = idx
            changed = True
            self._anim_timer.start()
        if changed or abs(prog - self.progress) >= 0.02:
            self.progress = prog
            self._span = span
            self.update()

    def _anim_step(self):
        d = self._display()
        self.update()
        if abs(d - self.cur) < 0.001:
            self._disp = float(self.cur)
            self._anim_timer.stop()

    def _display(self):
        if self.cur < 0:
            return 0.0
        t = (time.monotonic() - self._anim_t0) / 0.42
        if self._anim_timer.isActive() and t < 1.0:
            t = max(0.0, t)
            e = 1.0 - (1.0 - t) ** 3
            self._disp = self._anim_from + (self.cur - self._anim_from) * e
        else:
            self._disp = float(self.cur)
        return self._disp

    # ---------------------------------------------------------- 排版缓存
    def _entry(self, i, bucket):
        w = self.width()
        if w != self._cache_w:
            self._cache.clear()
            self._cache_w = w
        key = (i, bucket)
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        f = QFont(self.font())
        if bucket == 0:
            f.setPixelSize(ACTIVE_SIZE)
            f.setBold(True)
        else:
            f.setPixelSize(IDLE_SIZE if bucket == 1 else IDLE_SIZE - 2)
        fm = QFontMetrics(f)
        text = self.lines[i][1]
        parts = self._wrap(fm, text, w - 24)
        rows = len(parts)
        step = fm.height() + 6
        top = -step * rows // 2
        items = []
        total = sum(len(p) for p in parts)
        flat = []
        gi = 0
        for k, part in enumerate(parts):
            cum = [0]
            for ch in part:
                cum.append(cum[-1] + fm.horizontalAdvance(ch))
            y = top + k * step + fm.ascent()
            x0 = (w - cum[-1]) / 2
            items.append((QStaticText(part), cum, y))
            for ci, ch in enumerate(part):
                flat.append((QStaticText(ch), x0 + cum[ci], y,
                             gi / max(1, total)))
                gi += 1
        entry = (f, fm, items, rows, flat)
        self._cache[key] = entry
        # 缓存别无限长：一次最多 12 个键（5 行 × 新旧相邻）
        if len(self._cache) > 24:
            self._cache.clear()
            self._cache[key] = entry
        return entry

    @staticmethod
    def _lift(elapsed):
        """阻尼弹簧冲量：字被唱到时上弹 2px 再落回（参数取自 MuoniumPlayer）。"""
        if elapsed <= 0:
            return 0.0
        wd = 3.5
        w = 1.3233
        e = math.exp(-wd * elapsed)
        v = 1.0 - e * (math.cos(w * elapsed) + (wd / w) * math.sin(w * elapsed))
        return 2.0 * max(0.0, v)

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        # 背景：直接 blit 预先合成好的窗口糊图，几乎不耗时间
        if self._backdrop is not None and not self._backdrop.isNull():
            origin = self.mapTo(self.parentWidget(), self.rect().topLeft())
            painter.drawPixmap(0, 0, self._backdrop,
                               origin.x(), origin.y(),
                               self.width(), self.height())
        else:
            painter.fillRect(self.rect(), QColor(10, 14, 22))
        if not self.lines or self.cur < 0:
            painter.end()
            return
        painter.setRenderHint(QPainter.TextAntialiasing)
        cy = self.height() // 2
        d = self._display()
        lo = int(math.floor(d)) - 2
        hi = int(math.floor(d)) + 3
        for i in range(lo, hi + 1):
            if i < 0 or i >= len(self.lines):
                continue
            if not self.lines[i][1]:
                continue
            dy = i - d
            if abs(dy) > 2.7:
                continue
            bucket = 0 if i == self.cur else (1 if abs(dy) <= 1.35 else 2)
            f, fm, items, rows, flat = self._entry(i, bucket)
            painter.setFont(f)
            cy_i = cy + dy * LINE_H
            y0 = cy_i - fm.ascent()
            if bucket != 0:
                near = bucket == 1
                base_a = 120 if near else 58
                a = int(base_a * max(0.0, 1.0 - abs(dy) / 2.7))
                painter.setPen(QColor(255, 255, 255, max(0, a)))
                for st, cum, y in items:
                    painter.drawStaticText(int((self.width() - cum[-1]) / 2),
                                           int(y0 + y), st)
                continue
            # 当前句：逐字点亮（平顺过渡 + 逐字上弹）
            total = len(flat)
            p = self.progress * total
            step_ms = self._span / max(1, total) / 1000.0
            dim = QColor(255, 255, 255, 118)
            for k, (st, x, y, frac) in enumerate(flat):
                raw = p - k
                if raw <= 0:
                    painter.setPen(dim)
                    painter.drawStaticText(int(x), int(y0 + y), st)
                    continue
                a = min(1.0, raw)
                a = a * a * (3.0 - 2.0 * a)
                lift = self._lift(raw * step_ms)
                painter.setPen(dim)
                painter.drawStaticText(int(x), int(y0 + y), st)
                painter.setPen(QColor(255, 255, 255, int(255 * a)))
                painter.drawStaticText(int(x), int(y0 + y - lift), st)
        painter.end()

    @staticmethod
    def _wrap(fm, text, maxw):
        if maxw <= 40 or not text:
            return [text]
        if fm.horizontalAdvance(text) <= maxw:
            return [text]
        cut = 0
        cur = ""
        for idx, ch in enumerate(text):
            if fm.horizontalAdvance(cur + ch) <= maxw:
                cur += ch
                cut = idx
            else:
                break
        first = text[:cut + 1]
        rest = text[cut + 1:]
        if not rest:
            return [first]
        if fm.horizontalAdvance(rest) > maxw:
            rest = fm.elidedText(rest, Qt.ElideRight, maxw)
        return [first, rest]


try:
    from PySide6.QtMultimedia import QMediaPlayer
except Exception:
    QMediaPlayer = None

from . import theme as _theme
from .theme import PRIMARY, icon_button, make_icon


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
    return f"{s // 60}:{s % 60:02d}"


class ImmersivePlayer(QWidget):
    def __init__(self, win, page):
        # 用独立顶层窗口：避免被无边框 + 透明背景的主窗口裁剪 / 叠层压住，
        # 全屏（showFullScreen）在顶层窗上也更稳。
        super().__init__(win, Qt.Window)
        self.win = win
        self.page = page
        self.lyrics = []
        self._cur_line = -1
        self._dragging = False
        self._anim = None
        self.setObjectName("Immersive")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet(
            "#Immersive{background:transparent;}"
            "QLabel{color:#E9EEF6;}")
        self._bg_pm = None
        self._backdrop = None
        self._playing = None
        self._full = False

        root = QHBoxLayout(self)
        root.setContentsMargins(52, 36, 40, 32)
        root.setSpacing(34)

        # ---------------- 左：封面 + 信息
        left = QVBoxLayout()
        left.setSpacing(12)
        left.setAlignment(Qt.AlignVCenter)

        self.cover = QLabel()
        self.cover.setFixedSize(300, 300)
        self.cover.setAlignment(Qt.AlignCenter)
        self.cover.setStyleSheet("background:#20293A; border-radius:16px;")
        left.addWidget(self.cover)

        self.title = QLabel("未在播放")
        self.title.setStyleSheet("font-size:26px; font-weight:700; color:#FFFFFF;")
        self.title.setWordWrap(True)
        left.addWidget(self.title)

        self.meta = QLabel("")
        self.meta.setStyleSheet("font-size:13px; color:#96A3B8;")
        left.addWidget(self.meta)

        left.addSpacing(10)
        ctrl = QHBoxLayout()
        ctrl.setSpacing(14)
        self.prev_btn = icon_button("prev", "#FFFFFF", 18, "", "Soft")
        self.prev_btn.setFixedSize(44, 44)
        self.play_btn = icon_button("play", "#FFFFFF", 22, "", "Soft")
        self.play_btn.setFixedSize(58, 58)
        self.next_btn = icon_button("next", "#FFFFFF", 18, "", "Soft")
        self.next_btn.setFixedSize(44, 44)
        for b in (self.prev_btn, self.play_btn, self.next_btn):
            b.setStyleSheet("QPushButton{background:rgba(255,255,255,26);"
                            "border:none; border-radius:10px;}")
            ctrl.addWidget(b)
        self.mode_btn = QPushButton("列表循环")
        self.mode_btn.setCursor(Qt.PointingHandCursor)
        self.mode_btn.setStyleSheet(
            "QPushButton{color:#D8E1F0; background:rgba(255,255,255,16);"
            "border:none; border-radius:10px; padding:8px 12px; font-size:12px;}")
        ctrl.addWidget(self.mode_btn)
        ctrl.addStretch(1)
        left.addLayout(ctrl)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 1000)
        self.slider.setFixedHeight(18)
        left.addWidget(self.slider)

        trow = QHBoxLayout()
        self.t_cur = QLabel("0:00")
        self.t_dur = QLabel("0:00")
        for w in (self.t_cur, self.t_dur):
            w.setStyleSheet("font-size:11.5px; color:#8794A8;")
        trow.addWidget(self.t_cur)
        trow.addStretch(1)
        trow.addWidget(self.t_dur)
        left.addLayout(trow)

        holder = QWidget()
        holder.setLayout(left)
        holder.setFixedWidth(360)
        root.addWidget(holder)

        # ---------------- 右：歌词
        right = QVBoxLayout()
        right.setSpacing(8)
        head = QHBoxLayout()
        tip = QLabel("歌词")
        tip.setStyleSheet("font-size:12px; color:#7F8CA0; letter-spacing:2px;")
        head.addWidget(tip)
        head.addStretch(1)
        self.full_btn = icon_button("fullscreen", "#FFFFFF", 16, "", "Soft")
        self.full_btn.setFixedSize(32, 32)
        self.full_btn.setCursor(Qt.PointingHandCursor)
        self.full_btn.setToolTip("全屏显示歌词和封面")
        self.close_btn = QPushButton("×")
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setFixedSize(32, 32)
        self.close_btn.setStyleSheet(
            "QPushButton{color:#C6D0E0; background:rgba(255,255,255,14);"
            "border:none; border-radius:8px; font-size:18px;}")
        head.addWidget(self.full_btn)
        head.addWidget(self.close_btn)
        right.addLayout(head)

        self.stage = LyricStage()
        right.addWidget(self.stage, 1)
        root.addLayout(right, 1)
        self.timer = QTimer(self)
        self.timer.setInterval(60)
        self.timer.timeout.connect(self._tick)

        self.close_btn.clicked.connect(self.hide_me)
        self.full_btn.clicked.connect(self._toggle_fullscreen)
        self.play_btn.clicked.connect(self._toggle)
        self.prev_btn.clicked.connect(self._prev)
        self.next_btn.clicked.connect(self._next)
        self.mode_btn.clicked.connect(self._cycle_mode)
        self.slider.sliderPressed.connect(lambda: setattr(self, "_dragging", True))
        self.slider.sliderReleased.connect(self._seek)
        self.win.installEventFilter(self)
        self._apply_slider_qss()

    # ------------------------------------------------------------ 对外
    def open(self):
        try:
            self.setGeometry(self.win.rect())
            self._rebuild_backdrop()
            self.show()
            self.raise_()
            self.activateWindow()
            self.setFocus()
            self.refresh_song()
            self.timer.start()
        except Exception as e:
            try:
                self.win.show_toast("沉浸式打开失败", str(e)[:80], seconds=4)
            except Exception:
                pass

    def _toggle_fullscreen(self):
        if not self._full:
            self._full = True
            self.showFullScreen()
            self.setFocus()
        else:
            self._exit_fullscreen()

    def _exit_fullscreen(self):
        self._full = False
        self.showNormal()
        self.setGeometry(self.win.rect())

    def hide_me(self):
        self.timer.stop()
        if self._full:
            self._exit_fullscreen()
        self.hide()

    def refresh_song(self):
        page = self.page
        pl = getattr(page, "player", None)
        song = None
        if 0 <= page.index < len(page.songs):
            song = page.songs[page.index]
        if song:
            self.title.setText(song.get("name") or "-")
            self.meta.setText(f"{song.get('singer') or '未知'} · {song.get('album') or '-'}")
            page.load_cover(song.get("albummid", ""), 300, self._set_cover)
            page.load_cover(song.get("albummid", ""), 800, self._set_bg)
        else:
            self.title.setText("未在播放")
            self.meta.setText("")
            self.cover.setPixmap(QPixmap())
        self.mode_btn.setText(page.mode_text())
        self._load_lyric(song)
        if pl is not None:
            self.t_dur.setText(_fmt(pl.duration()))

    def _set_bg(self, pm):
        """背景单独用大图：拿不到就保留上一张，别把背景刷黑。"""
        if pm is None or pm.isNull():
            return
        try:
            self._bg_pm = _blur(pm, 46)
        except Exception:
            self._bg_pm = pm
        self._rebuild_backdrop()

    def _set_cover(self, pm):
        if pm is None or pm.isNull():
            self.cover.setText("无封面")
            return
        self.cover.setText("")
        self.cover.setPixmap(_rounded(pm.scaled(300, 300, Qt.KeepAspectRatio,
                                               Qt.SmoothTransformation), 16))

    def _rebuild_backdrop(self):
        """一次性把「放大 + 压暗」合成到窗口尺寸，之后每帧只贴图。"""
        if self.width() <= 0 or self.height() <= 0:
            return
        from PySide6.QtGui import QLinearGradient
        pm = QPixmap(self.size())
        pm.fill(QColor(14, 20, 32))
        if self._bg_pm is not None and not self._bg_pm.isNull():
            p = QPainter(pm)
            scaled = self._bg_pm.scaled(self.size(), Qt.KeepAspectRatioByExpanding,
                                        Qt.SmoothTransformation)
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            p.drawPixmap(x, y, scaled)
            # 压暗但要留住封面的颜色：上轻下重，保证歌词看得清
            g = QLinearGradient(0, 0, 0, self.height())
            g.setColorAt(0.0, QColor(8, 12, 20, 105))
            g.setColorAt(0.45, QColor(8, 12, 20, 140))
            g.setColorAt(1.0, QColor(8, 12, 20, 190))
            p.fillRect(pm.rect(), g)
            p.fillRect(pm.rect(), QColor(8, 12, 20, 25))
            p.end()
        self._backdrop = pm
        self.stage.set_backdrop(pm)
        self.update()

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._rebuild_backdrop()

    # ------------------------------------------------------------ 背景
    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        if self._backdrop is not None and not self._backdrop.isNull():
            painter.drawPixmap(0, 0, self._backdrop)
        else:
            painter.fillRect(self.rect(), QColor(14, 20, 32))
        painter.end()

    # ------------------------------------------------------------ 歌词
    def _load_lyric(self, song):
        self.lyrics = []
        self.stage.set_lines([])
        if not song:
            return
        mid = song.get("mid") or ""
        qq = self.page.qq
        from .workers import run_job

        job = run_job(lambda sig: qq.lyric(mid))
        job.signals.done.connect(self._on_lyric)
        job.signals.error.connect(lambda _e: None)

    def _on_lyric(self, text):
        if not text or not text.strip():
            return
        self.lyrics = parse_lrc(text)
        self.stage.set_lines(self.lyrics)

    def _tick(self):
        pl = getattr(self.page, "player", None)
        if pl is None:
            return
        pos, dur = pl.position(), pl.duration()
        if not self._dragging and dur > 0:
            self.slider.setValue(int(min(1000, pos * 1000 / dur)))
        self.t_cur.setText(_fmt(pos))
        self.t_dur.setText(_fmt(dur))
        playing = QMediaPlayer is not None and pl.playbackState() == QMediaPlayer.PlayingState
        if playing != self._playing:
            self._playing = playing
            self.play_btn.setIcon(make_icon("pause" if playing else "play",
                                            "#FFFFFF", 22))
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

    def _cycle_mode(self):
        self.page.cycle_mode()
        self.mode_btn.setText(self.page.mode_text())

    def _seek(self):
        self._dragging = False
        pl = getattr(self.page, "player", None)
        if pl is None:
            return
        dur = pl.duration()
        if dur > 0:
            pl.setPosition(int(self.slider.value() * dur / 1000))

    def _apply_slider_qss(self):
        self.slider.setStyleSheet(
            f"QSlider{{min-height:18px;max-height:18px;background:transparent;}}"
            f"QSlider::groove:horizontal{{height:4px;background:#2A3446;border-radius:2px;}}"
            f"QSlider::sub-page:horizontal{{background:{PRIMARY};border-radius:2px;}}"
            f"QSlider::handle:horizontal{{width:12px;height:12px;margin:-4px 0;"
            f"border-radius:6px;background:#FFFFFF;border:2px solid {PRIMARY};}}")

    def keyPressEvent(self, event):  # noqa: N802
        if event.key() == Qt.Key_Escape:
            if self._full:
                self._exit_fullscreen()
            else:
                self.hide_me()
            return
        if event.key() == Qt.Key_Space:
            self._toggle()
            return
        super().keyPressEvent(event)

    def eventFilter(self, obj, event):  # noqa: N802
        if obj is self.win and event.type() in (QEvent.Resize, QEvent.Move):
            if self.isVisible() and not self._full:
                self.setGeometry(self.win.rect())
        return super().eventFilter(obj, event)


def parse_lrc(text):
    """把 LRC 文本拆成 [(毫秒, 歌词)]，去掉元信息与空行。"""
    import re

    out = []
    tag = re.compile(r"\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]")
    meta = re.compile(r"^\[[a-zA-Z]+:")
    staff = re.compile(r"^(作词|作曲|编曲|词|曲|演唱|制作人|监制|出品|录音|混音|"
                       r"和声|吉他|贝斯|鼓|弦乐|统筹|企划|发行|OP|SP|母带|文案)\s*[：:]")
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or meta.match(line):
            continue
        if staff.match(tag.sub("", line).strip()):
            continue
        stamps = list(tag.finditer(line))
        content = tag.sub("", line).strip()
        if not stamps:
            continue
        for m in stamps:
            mm = int(m.group(1))
            ss = int(m.group(2))
            frac = m.group(3) or "0"
            ms = int(frac.ljust(3, "0")[:3])
            out.append((mm * 60000 + ss * 1000 + ms, content))
    out.sort(key=lambda x: x[0])
    return out
