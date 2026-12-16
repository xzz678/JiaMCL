"""主窗口：无边框圆角、侧边栏导航、页面栈。"""
import os
import sys

from PySide6.QtCore import (QEvent, QEasingCurve, QPoint, QPointF,
                            QPropertyAnimation, QRectF, Qt, QTimer)
from PySide6.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath,
                           QPixmap, QRadialGradient)
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout,
                               QGraphicsOpacityEffect, QLabel, QPushButton,
                               QStackedWidget, QVBoxLayout, QWidget)

from core import meta
from core.plat import IS_MAC
from core.config import APP_TITLE, VERSION, cfg

from .pages import DownloadPage, HomePage, ModsPage, MorePage, SettingsPage
from .pages_extra import ContentPage, OnlinePage, SkinPage
from .minimal import MinimalWindow
from .music_native import NativeQQPage
from . import theme as _theme
from .theme import (BORDER, INK, MUTED, PAGE_BG, PRIMARY, PRIMARY_DARK, Avatar,
                    Card, make_icon, with_shadow)
from .workers import run_job


def asset_path(name: str) -> str:
    base = getattr(sys, "_MEIPASS", None)
    if not base:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", name)


def logo_pixmap(size: int) -> QPixmap:
    pm = QPixmap(asset_path("logo.png"))
    if pm.isNull():
        pm = QPixmap(size, size)
        pm.fill(QColor(PRIMARY))
        return pm
    return pm.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


class Root(QWidget):
    """背景层已交给主窗口绘制壁纸，Root 自身保持透明。"""

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.fillRect(self.rect(), Qt.transparent)
        p.end()


class TitleBar(QWidget):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self._drag = None
        self.setFixedHeight(46)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(22, 0, 12, 0)
        lay.setSpacing(6)
        title = QLabel("JiaMCL  ·  MINECRAFT LAUNCHER")
        title.setStyleSheet("color:rgba(255,255,255,180); font-size:10.5px; letter-spacing:1.5px;")
        lay.addWidget(title)
        lay.addStretch(1)
        self.account_btn = QPushButton("  登录")
        self.account_btn.setCursor(Qt.PointingHandCursor)
        self.account_btn.setIcon(make_icon("user", "#FFFFFF", 14))
        self.account_btn.setFixedHeight(28)
        self.account_btn.setToolTip("登录 / 注册 JiaMC 账号")
        self.account_btn.setStyleSheet(
            "QPushButton{color:rgba(255,255,255,210); background:rgba(255,255,255,14);"
            "border:none; border-radius:10px;}")
        self.account_btn.clicked.connect(win.open_account)
        lay.addWidget(self.account_btn)
        self.ai_btn = QPushButton("  AI 助手")
        self.ai_btn.setCursor(Qt.PointingHandCursor)
        self.ai_btn.setIcon(make_icon("ai", "#FFFFFF", 14))
        self.ai_btn.setFixedHeight(28)
        self.ai_btn.setToolTip("内置 AI：聊天 / 翻译模组英文 / 启动排错（不用填 Key）")
        self.ai_btn.setStyleSheet(
            "QPushButton{color:rgba(255,255,255,210); background:rgba(255,255,255,14);"
            "border:none; border-radius:10px;}")
        self.ai_btn.clicked.connect(win.open_ai)
        lay.addWidget(self.ai_btn)
        lay.addSpacing(4)
        lay.addSpacing(4)
        if not IS_MAC:  # macOS 交给系统标题栏的红绿灯
            self.btn_min = self._win_button("min")
            self.btn_close = self._win_button("close")
            self.btn_min.clicked.connect(win.showMinimized)
            self.btn_close.clicked.connect(win.close)
            lay.addWidget(self.btn_min)
            lay.addWidget(self.btn_close)

    def _win_button(self, name):
        b = QPushButton()
        b.setFixedSize(30, 30)
        b.setCursor(Qt.PointingHandCursor)
        b.setIcon(make_icon(name, "#98A2B3", 14))
        b.setStyleSheet(
            "QPushButton{background:transparent; border-radius:15px;}"
            "QPushButton:hover{background:#F1F3F7;}"
        )
        return b

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            self._drag = event.globalPosition().toPoint() - self.win.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):  # noqa: N802
        if self._drag is not None and event.buttons() & Qt.LeftButton:
            self.win.move(event.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, event):  # noqa: N802
        self._drag = None


class Sidebar(QWidget):
    ITEMS = [("启动", "play"), ("版本", "download"),
             ("资源", "mods"), ("音乐", "music"),
             ("联机", "globe"), ("皮肤", "user"), ("更多", "pack"),
             ("设置", "settings")]

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setFixedWidth(72)
        self.setObjectName("Sidebar")
        self.setStyleSheet("#Sidebar{background:transparent;}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 18, 14, 14)
        lay.setSpacing(10)

        # 顶部头像（点开账号）
        self.avatar = Avatar("S", 42)
        self.avatar.setCursor(Qt.PointingHandCursor)
        self.avatar.setToolTip("账号")
        self.avatar.installEventFilter(self)
        lay.addWidget(self.avatar, 0, Qt.AlignHCenter)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons = []
        for idx, (text, icon) in enumerate(self.ITEMS):
            b = QPushButton()
            b.setObjectName("NavItem")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedSize(44, 44)
            b.setToolTip(text)
            b.setIcon(make_icon(icon, "#FFFFFF", 19))
            b.setStyleSheet(self._nav_qss(False))
            b.clicked.connect(lambda _=False, i=idx: self.win.goto_page(i))
            b.toggled.connect(
                lambda checked, bb=b, ic=icon: (
                    bb.setIcon(make_icon(ic, "#FFFFFF", 19)),
                    bb.setStyleSheet(self._nav_qss(checked))))
            _theme.add_press_bounce(b)
            self.group.addButton(b, idx)
            lay.addWidget(b, 0, Qt.AlignHCenter)
            self.buttons.append(b)
        self.buttons[0].setChecked(True)

        lay.addStretch(1)
        self.user_label = QLabel("")
        self.mode_label = QLabel("")
        ver = QLabel(f"v{VERSION}")
        ver.setAlignment(Qt.AlignCenter)
        ver.setStyleSheet("color:rgba(255,255,255,150); font-size:9px;")
        lay.addWidget(ver)

    @staticmethod
    def _nav_qss(checked):
        bg = "rgba(255,255,255,32)" if checked else "rgba(255,255,255,12)"
        return ("QPushButton{background:%s; border:none; border-radius:14px;}"
                "QPushButton:hover{background:rgba(255,255,255,26);}" % bg)

    def eventFilter(self, obj, event):
        if obj is self.avatar and event.type() == QEvent.MouseButtonRelease:
            self.win.open_account()
        return super().eventFilter(obj, event)

    def refresh_user(self):
        acc = cfg.get("account") or {}
        if acc.get("access_token") and acc.get("uuid"):
            name = acc.get("name") or "Player"
            if (acc.get("type") or "").lower() == "authlib":
                self.mode_label.setText(f"{acc.get('server') or '外置登录'} 正版")
            else:
                self.mode_label.setText("微软正版")
        else:
            name = cfg.get("username") or "Steve"
            self.mode_label.setText("离线登录")
        self.user_label.setText(name)
        self.avatar.setText_initial(name)
        self._load_skin(acc)

    def _load_skin(self, acc):
        uuid = (acc or {}).get("uuid") or ""
        if not (acc or {}).get("access_token") or not uuid:
            self.avatar.clear_pixmap()
            return
        from core import skin as skin_api

        job = run_job(lambda sig: skin_api.ensure_head(
            uuid, acc.get("name") or "", acc.get("skin") or "",
            api_root=acc.get("api_root") or ""))
        job.signals.done.connect(lambda p: self.avatar.set_pixmap_path(p) if p else None)
        job.signals.error.connect(lambda _e: None)

    def retint(self):
        for b in self.buttons:
            b.setStyleSheet(self._nav_qss(b.isChecked()))

    def select(self, index):
        if 0 <= index < len(self.buttons):
            self.buttons[index].setChecked(True)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        if IS_MAC:
            # macOS：保留系统标题栏，红绿灯 / 全屏都走原生
            self.setWindowFlags(Qt.Window)
        else:
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
            self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(850, 540)
        self.setMinimumSize(850, 540)
        scr = QApplication.primaryScreen()
        if scr is not None:
            g = scr.availableGeometry()
            w = max(self.minimumWidth(), min(850, g.width() - 80))
            h = max(self.minimumHeight(), min(540, g.height() - 80))
            self.resize(w, h)
            self.move(g.x() + (g.width() - w) // 2, g.y() + (g.height() - h) // 2)

        self.manifest = None
        self._toasts = []
        self._progress_toasts = {}
        self._manifest_loading = False
        self._manifest_cbs = []
        self._wallpaper_pm = None
        self._wallpaper_path = ""

        outer = QVBoxLayout(self)
        self._outer = outer
        outer.setContentsMargins(0, 0, 0, 0)
        self.root = Root()
        outer.addWidget(self.root)

        # 灵动视效的漂移光斑，垫在所有内容下面
        self.blobs = _theme.GlassBlobs(self.root)
        self.blobs.setGeometry(self.root.rect())
        self.blobs.lower()

        v = QVBoxLayout(self.root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.titlebar = TitleBar(self)
        v.addWidget(self.titlebar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        v.addLayout(body, 1)

        self.sidebar = Sidebar(self)
        body.addWidget(self.sidebar)

        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(22, 6, 22, 18)
        cl.setSpacing(0)
        body.addWidget(content, 1)

        self.stack = QStackedWidget()
        cl.addWidget(self.stack)

        self.home = HomePage(self)
        self.download = DownloadPage(self)
        self.content = ContentPage(self)
        self.music_page = NativeQQPage(self)
        from .music_163 import NeteasePage
        self.netease_page = NeteasePage(self)
        from .music_hub import MusicHub
        self.music_hub = MusicHub(self, self.music_page, self.netease_page)
        self.online = OnlinePage(self)
        self.skin = SkinPage(self)
        self.more = MorePage(self)
        self.settings = SettingsPage(self)
        for page in (self.home, self.download, self.content,
                     self.music_hub, self.online, self.skin, self.more,
                     self.settings):
            self.stack.addWidget(page)

        # 极简首页：独立无边框窗口，进入极简时把整个主窗口藏起来（不再叠在主界面上）
        self._content_box = content
        self._content_lay = cl
        self.min_win = None
        self._minimal_on = False

        self.sidebar.refresh_user()
        self.refresh_site_account()
        self.ensure_manifest()
        self._init_music()
        self.reload_wallpaper()
        # 启动 2 秒后静默查一次新版本（设置过服务器地址才查）
        self._updating = False
        self._upd_job = None
        QTimer.singleShot(2000, lambda: self.check_update(silent=True))
        if cfg.get("minimal_home"):
            QTimer.singleShot(0, lambda: self.set_minimal(True))

    def showEvent(self, event):  # noqa: N802
        # 无边框 + 透明背景的窗首次布局可能塌到内容 sizeHint，这里在真正
        # 显示后再强制一次 850×540 居中，避免「刚打开偏小、点一下才变大」。
        super().showEvent(event)
        if not getattr(self, "_size_locked", False):
            self._size_locked = True
            scr = QApplication.primaryScreen()
            if scr is not None:
                g = scr.availableGeometry()
                w = max(self.minimumWidth(), min(850, g.width() - 80))
                h = max(self.minimumHeight(), min(540, g.height() - 80))
                self.resize(w, h)
                self.move(g.x() + (g.width() - w) // 2,
                          g.y() + (g.height() - h) // 2)

    # ---------- 壁纸 ----------
    def reload_wallpaper(self):
        path = str(cfg.get("wallpaper") or "")
        pm = None
        if path and os.path.exists(path):
            loaded = QPixmap(path)
            if not loaded.isNull():
                pm = loaded
        self._wallpaper_pm = pm
        self._wallpaper_path = path
        self.update()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()
        # 窗口自身外角裁成圆角：壁纸/渐变/压暗层都只画在圆角路径内，
        # 四个外角保持透明透出桌面，不再是硬直角矩形。
        win_path = QPainterPath()
        win_path.addRoundedRect(QRectF(rect), 18, 18)
        p.setClipPath(win_path)
        pm = self._wallpaper_pm
        if pm is not None and not pm.isNull():
            scaled = pm.scaled(rect.size(), Qt.KeepAspectRatioByExpanding,
                               Qt.SmoothTransformation)
            x = (rect.width() - scaled.width()) // 2
            y = (rect.height() - scaled.height()) // 2
            p.drawPixmap(x, y, scaled)
        else:
            top, mid, bottom = _theme.bg_colors()
            g = QLinearGradient(0, 0, 0, rect.height())
            g.setColorAt(0.0, QColor(top))
            g.setColorAt(0.55, QColor(mid))
            g.setColorAt(1.0, QColor(bottom))
            p.fillRect(rect, g)
        # 压暗一层，保证白字看得清
        p.fillRect(rect, QColor(8, 18, 30, 55))
        p.end()

    # ---------- 本地音乐浮标 ----------
    def _init_music(self):
        from .music import MusicDot, ensure_music_dir

        self.music = MusicDot(self)
        self.music.hide()
        self._place_music()
        # 在线音乐接到浮标：进度环 / 左键暂停 / 右键下一首共用
        for pg in (self.music_page, getattr(self, 'netease_page', None)):
            try:
                self.music.attach_online(pg)
            except Exception:
                pass

        # 右下角 AI 悬浮按钮（头像图标，可拖动，单击开 AI 页）
        try:
            from .ai_dot import AIDot
            self.ai_dot = AIDot(self)
            self.ai_dot.place_default()
            self.ai_dot.raise_()
        except Exception:
            self.ai_dot = None

        # 第一次启动就把目录建出来（默认 C:\\JiaMC音乐），用户自己改过的目录优先
        folder = ensure_music_dir()
        if cfg.get("music_enabled"):
            if self.music.start(folder):
                self.music.raise_()

    # ---------- 账号 / 更新 ----------
    def refresh_site_account(self):
        from core import account as _acc
        if _acc.is_logged_in():
            self.titlebar.account_btn.setText("  " + str(_acc.current().get("username")))
        else:
            self.titlebar.account_btn.setText("  登录")

    def apply_visual_fx(self):
        """玻璃开关 / 光斑动画开关同步到背景层。"""
        blobs = getattr(self, "blobs", None)
        if blobs is None:
            return
        blobs.set_active(bool(getattr(_theme, "GLASS", False)))
        blobs.setGeometry(self.root.rect())
        blobs.lower()
        self.root.update()

    def open_ai(self, seed_text=""):
        """打开内置 AI 助手。"""
        from .ai_dialog import AIAssistantDialog
        dlg = AIAssistantDialog(self, seed_text=seed_text)
        dlg.exec()

    def open_account(self):
        from .account_dialog import SiteAccountDialog
        dlg = SiteAccountDialog(self)
        if dlg.exec():
            self.refresh_site_account()
            self.show_toast("账号登录成功")

    def check_update(self, silent=False):
        base = cfg.get("server_base") or ""
        if not base:
            if not silent:
                self.show_toast("先去 设置 → 服务器与服务 填服务器地址")
            return
        if getattr(self, "_updating", False):
            return
        self._updating = True

        from core.update import check
        job = run_job(lambda _sig: check(base))
        self._upd_job = job

        def done(res):
            self._updating = False
            res = res or {}
            if not res.get("ok"):
                if not silent:
                    self.show_toast("检查更新失败：" + str(res.get("error")))
                return
            if not res.get("need"):
                if not silent:
                    self.show_toast(f"已是最新版本 v{res.get('current')}")
                return
            if cfg.get("update_skip") == res.get("version"):
                return
            from .update_dialog import UpdateDialog
            dlg = UpdateDialog(self, res)
            if not dlg.exec():
                cfg["update_skip"] = res.get("version")
                cfg.save()

        def fail(msg):
            self._updating = False
            if not silent:
                self.show_toast("检查更新失败：" + str(msg))

        job.signals.done.connect(done)
        job.signals.error.connect(fail)

    def _place_music(self):
        if not hasattr(self, "music"):
            return
        extra = 0
        try:
            cur = self.stack.currentWidget()
            if cur in (getattr(self, "music_hub", None), getattr(self, "music_page", None),
                       getattr(self, "netease_page", None)):
                extra = 88   # 播放条在底部，浮标往上让开
        except Exception:
            extra = 0
        self.music.move(self.width() - self.music.width() - 34,
                        self.height() - self.music.height() - 34 - extra)

    def music_toggle(self, enabled, folder=None):
        """设置页调用：开 / 关本地音乐。目录留空就用默认目录。"""
        from .music import ensure_music_dir

        folder = (folder or "").strip() or ensure_music_dir()
        if enabled:
            if self.music.start(folder):
                self._place_music()
                self.music.raise_()
                return True
            return False
        self.music.stop()
        return False

    # ---------- 右下角提示 ----------
    def show_toast(self, title, text="", seconds=4):
        from .toast import Toast
        try:
            t = Toast(self, title, text, seconds=seconds)
        except Exception:
            return
        self._toasts.append(t)
        self._layout_toasts()
        t.show()
        t.raise_()

    def progress_toast(self, key, title, text="0%"):
        """右下角常驻进度提示，同一个 key 复用同一个浮层。"""
        from .toast import Toast
        t = self._progress_toasts.get(key)
        if t is not None:
            t.update_text(text)
            return t
        try:
            t = Toast(self, title, text, seconds=3600)
        except Exception:
            return None
        self._progress_toasts[key] = t
        self._toasts.append(t)
        self._layout_toasts()
        t.show()
        t.raise_()
        return t

    def finish_progress(self, key, text="", seconds=4):
        """把进度浮层转成完成提示，若干秒后消失。"""
        from PySide6.QtCore import QTimer
        t = self._progress_toasts.pop(key, None)
        if t is None:
            self.show_toast("下载完成", text, seconds=seconds)
            return
        t.update_text(text)
        t.show()
        QTimer.singleShot(max(800, int(seconds * 1000)), t._fade_out)

    def _drop_toast(self, t):
        try:
            self._toasts.remove(t)
        except ValueError:
            pass
        for k, v in list(self._progress_toasts.items()):
            if v is t:
                self._progress_toasts.pop(k, None)
        self._layout_toasts()

    def _layout_toasts(self):
        w = self.width()
        h = self.height()
        y = h - 26
        for t in reversed(self._toasts):
            try:
                t.adjustSize()
            except Exception:
                pass
            x = w - t.width() - 30
            y -= t.height()
            t.move(max(10, x), max(10, y))
            y -= 10

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        blobs = getattr(self, "blobs", None)
        if blobs is not None:
            blobs.setGeometry(self.root.rect())
            blobs.lower()
        if self._toasts:
            self._layout_toasts()
        self._place_music()
        dot = getattr(self, 'ai_dot', None)
        if dot is not None:
            dot.move(dot._clamp(dot.pos()))
            dot.raise_()

    # ---------- 目录切换 ----------
    def refresh_all(self):
        try:
            self.home.refresh()
        except Exception:
            pass
        for page in (self.download, self.content, self.online, self.skin, self.more):
            try:
                if hasattr(page, "reload"):
                    page.reload()
                else:
                    page.refresh()
            except Exception:
                pass

    # ---------- 页面切换 ----------
    def retheme(self):
        if hasattr(self, "sidebar"):
            self.sidebar.retint()
        for page in ("home", "settings", "music_page"):
            obj = getattr(self, page, None)
            if obj is not None and hasattr(obj, "retheme"):
                try:
                    obj.retheme()
                except Exception:
                    pass
        if hasattr(self, "music"):
            self.music.update()   # 浮标配色跟着主题走
        # 极简窗可能正开着，主题色也得跟着换，否则切回去还是旧配色
        try:
            if self.min_win is not None:
                self.min_win.page.apply_theme()
        except Exception:
            pass
        for w in self.findChildren(Card):
            w.update()
        self.update()

    def _fade_in(self, page):
        """切页淡入：轻量、不与布局打架，避免整页 offscreen 重绘造成卡顿。"""
        if page is None:
            return
        try:
            # 上一轮动画还在跑就先停掉，避免叠加
            for attr in ("_fade_anim",):
                old = getattr(page, attr, None)
                if old is not None:
                    try:
                        old.stop()
                    except Exception:
                        pass
            eff = QGraphicsOpacityEffect(page)
            page.setGraphicsEffect(eff)
            anim = QPropertyAnimation(eff, b"opacity", page)
            anim.setDuration(170)
            anim.setStartValue(0.35)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.finished.connect(lambda: page.setGraphicsEffect(None))
            page._fade_anim = anim
            anim.start()
        except Exception:
            pass

    # ================= AI 操作层：让 AI 能直接驱动启动器 =================
    AI_PAGES = {"首页": 0, "启动": 0, "版本": 1, "下载": 1,
                "资源": 2, "模组": 2, "音乐": 3, "联机": 4, "皮肤": 5,
                "更多": 6, "设置": 7}

    def ai_help(self) -> str:
        return ("我能直接操作启动器：\n"
                "· 打开/切到某页（首页、版本、资源、音乐、联机、皮肤、更多、设置）\n"
                "· 启动游戏 / 关掉游戏\n"
                "· 搜模组 xxx、下一首、暂停 / 继续播放\n"
                "· 换主题（樱粉/雾蓝/薄荷/暖沙）、开/关灵动视效\n"
                "· 检查更新、打开官网、打开音乐目录\n"
                "· 切 QQ 音乐 / 网易云音乐、同步我喜欢")

    def ai_action(self, text: str):
        """返回 (是否已处理, 回复文本)。"""
        q = (text or "").strip()
        low = q.lower()
        if not q:
            return False, ""
        if any(k in q for k in ("你能做什么", "会什么", "能干什么", "帮助", "help")):
            return True, self.ai_help()

        # 页面跳转
        for name, idx in self.AI_PAGES.items():
            if ("打开" in q or "进入" in q or "切到" in q or "去" in q
                    or "回到" in q) and name.lower() in low:
                self.goto_page(idx)
                return True, "已切到「%s」页。" % name

        if any(k in q for k in ("启动游戏", "开游戏", "开始游戏", "进游戏")):
            self.goto_page(0)
            self.home.on_launch()
            return True, "已开始启动游戏，进度看首页的进度条。"

        if any(k in q for k in ("关闭游戏", "关掉游戏", "结束游戏", "杀进程")):
            self.home.kill_game()
            return True, "已尝试结束游戏进程。"

        if "下一首" in q or "next" in low:
            self.music_page.next_track()
            return True, "已切到下一首。"

        if "暂停" in q or "暂" == q:
            self.music_page.toggle_play()
            return True, "已切换播放/暂停。"

        if "继续播放" in q or "播放" in q and "音乐" in q:
            self.goto_page(4)
            return True, "已切到音乐页。"

        if "qq音乐" in low or "QQ音乐" in q:
            self.goto_page(4)
            self.music_hub.show_tab(0)
            return True, "已切到 QQ 音乐。"
        if "网易云" in q:
            self.goto_page(4)
            self.music_hub.show_tab(1)
            return True, "已切到网易云音乐。"

        if "我喜欢" in q or "同步" in q and "红心" in q:
            self.goto_page(4)
            self.music_hub.show_tab(1)
            self.netease_page.load_like()
            return True, "正在同步「我喜欢」歌单。"

        for key, name in (("樱粉", "sakura"), ("雾蓝", "mist"),
                          ("薄荷", "mint"), ("暖沙", "dune")):
            if key in q or name in low:
                self.settings.apply_theme(name)
                return True, "配色已换成%s。" % key

        if "灵动视效" in q or "玻璃" in q:
            on = not ("关" in q or "off" in low)
            _theme.set_glass(on)
            cfg["glass"] = bool(on)
            cfg.save()
            if hasattr(self.settings, "_sync_glass_btn"):
                self.settings._sync_glass_btn()
            return True, "灵动视效已%s。" % ("开启" if on else "关闭")

        if "检查更新" in q or "更新" in q and "检查" in q:
            self.settings.check_update_now()
            return True, "已开始检查新版本。"

        if "官网" in q:
            self.settings.open_website()
            return True, "已打开官网。"

        if "音乐目录" in q:
            self.settings.open_music_dir()
            return True, "已打开本地音乐目录。"

        # 搜模组 / 版本
        for pre in ("搜模组", "搜索模组", "找模组", "搜资源"):
            if pre in q:
                kw = q.split(pre, 1)[1].strip(" ：:，,")
                if kw:
                    self.goto_page(3)
                    self.content.search.setText(kw)
                    self.content.do_search()
                    return True, "已在资源页搜索「%s」。" % kw
                self.goto_page(3)
                return True, "已打开资源页，直接输入关键词搜吧。"

        if "安装" in q and ("版本" in q or "forge" in low or "fabric" in low):
            self.goto_page(2)
            return True, "已打开版本页，选好版本点「安装」。" 

        return False, ""

    def set_minimal(self, on=True, persist=False):
        """极简模式：开一个新的无边框极简窗口，然后把主窗口整个藏起来。"""
        on = bool(on)
        if persist:
            cfg["minimal_home"] = on
            cfg.save()
        if on:
            if getattr(self, "_minimal_on", False) and self.min_win is not None:
                # 已经在极简里了：只把窗口提到前面，别重复建窗/重复隐藏
                self.min_win.show()
                self.min_win.raise_()
                self.min_win.activateWindow()
                return
            self._open_minimal()
        else:
            if not getattr(self, "_minimal_on", False):
                # 已经回到完整界面：只把主窗口提到前面，别再把边距/布局重置一遍
                self.show()
                self.raise_()
                self.activateWindow()
                return
            self._close_minimal()

    @property
    def minimal(self):
        """兼容旧引用：返回极简页本身（未创建过就是 None）。"""
        return self.min_win.page if self.min_win is not None else None

    def exit_minimal(self):
        self.set_minimal(False)

    def exit_minimal_and_goto(self, page):
        """退出极简窗口并跳到主界面某一页（设置这类页只在主界面里有）。"""
        self.set_minimal(False)
        QTimer.singleShot(0, lambda: self.goto_page(page))

    def _open_minimal(self):
        if self.min_win is None:
            self.min_win = MinimalWindow(self)
        self._minimal_on = True
        try:
            self.min_win.setGeometry(self.geometry())
            if self.isMaximized():
                self.min_win.showMaximized()
            else:
                self.min_win.show()
            self.min_win.page.refresh()
            # 悬浮按钮跟着搬到极简窗，别留在一个已经藏起来的窗口上
            self._reparent_dots(self.min_win)
            self._place_dots_on(self.min_win)
        except Exception:
            pass
        # 主窗口的流光动画停掉，省得藏在后台还在定时重绘
        try:
            self.blobs.set_active(False)
        except Exception:
            pass
        self.hide()

    def _close_minimal(self):
        self._minimal_on = False
        try:
            if self.min_win is not None:
                self.min_win.hide()
        except Exception:
            pass
        self.show()
        try:
            self.titlebar.setVisible(True)
            self.sidebar.setVisible(True)
            self.stack.setVisible(True)
            self.root.flat = False
            self.root.update()
            if not IS_MAC:
                self._outer.setContentsMargins(14, 14, 14, 14)
            self._content_lay.setContentsMargins(22, 6, 22, 18)
            self._reparent_dots(self)
            self._place_music()
        except Exception:
            pass
        try:
            self.apply_visual_fx()
        except Exception:
            pass
        self.raise_()
        self.activateWindow()

    def _reparent_dots(self, target):
        """音乐浮标 / AI 头像在两个窗口间搬家。"""
        for name in ("music", "ai_dot"):
            d = getattr(self, name, None)
            if d is None:
                continue
            try:
                was = d.isVisible()
                d.setParent(target)
                if was or name == "music":
                    d.show()
                d.raise_()
            except Exception:
                pass

    def _place_dots_on(self, window):
        if window is None:
            return
        for name in ("music", "ai_dot"):
            d = getattr(self, name, None)
            if d is None:
                continue
            try:
                if d.parentWidget() is window:
                    d.move(max(0, window.width() - d.width() - 34),
                           max(0, window.height() - d.height() - 34))
                    d.raise_()
            except Exception:
                pass

    def goto_page(self, index):
        if index < 0 or index >= self.stack.count():
            return
        if getattr(self, "_minimal_on", False):
            self.set_minimal(False)
        self.stack.setCurrentIndex(index)
        self.sidebar.select(index)
        self._fade_in(self.stack.widget(index))
        self._place_music()
        page = self.stack.widget(index)

        def _refresh():
            try:
                if page is self.home:
                    self.home.refresh()
                elif page is self.download:
                    if not self.manifest:
                        self.ensure_manifest(lambda _: self.download.rebuild())
                elif page is self.content:
                    self.content.refresh()
                elif page is self.music_hub:
                    self.music_hub.refresh()
                elif page is self.online:
                    self.online.refresh()
                elif page is self.skin:
                    self.skin.refresh()
                elif page is self.more:
                    self.more.refresh()
            except Exception:
                pass

        # 刷新推迟到下一帧：先把页面切换和动画画出来，避免主线程被磁盘/网络 IO 卡住
        QTimer.singleShot(0, _refresh)

    # ---------- 版本清单 ----------
    def ensure_manifest(self, callback=None):
        if self.manifest:
            if callback:
                callback(self.manifest)
            return
        if callback:
            self._manifest_cbs.append(callback)
        if self._manifest_loading:
            return
        self._manifest_loading = True
        use_mirror = bool(cfg.get("use_mirror", True))

        def work(sig):
            return meta.fetch_manifest(use_mirror=use_mirror)

        job = run_job(work)
        job.signals.done.connect(self._manifest_ok)
        job.signals.error.connect(self._manifest_fail)

    def _manifest_ok(self, data):
        self.manifest = data
        self._manifest_loading = False
        cbs, self._manifest_cbs = self._manifest_cbs, []
        for cb in cbs:
            try:
                cb(data)
            except Exception:
                pass

    def _manifest_fail(self, msg):
        self._manifest_loading = False
        self.home.append_log("[版本列表] " + msg)
        cbs, self._manifest_cbs = self._manifest_cbs, []
        for cb in cbs:
            try:
                cb(None)
            except Exception:
                pass

    def closeEvent(self, event):  # noqa: N802
        cfg.save()
        super().closeEvent(event)