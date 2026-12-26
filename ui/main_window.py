"""主窗口：无边框圆角、侧边栏导航、页面栈。"""
import os
import sys

from PySide6.QtCore import (QEvent, QEasingCurve, QPoint, QPointF,
                            QPropertyAnimation, QRectF, QSize, Qt, QTimer,
                            QVariantAnimation)
from PySide6.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath,
                           QPen, QPixmap, QRadialGradient)
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout,
                               QGraphicsBlurEffect, QGraphicsPixmapItem,
                               QGraphicsScene, QLabel, QLayout, QPushButton,
                               QStackedWidget, QVBoxLayout, QWidget)

from core import meta
from core.plat import IS_MAC
from core.config import APP_TITLE, VERSION, cfg

from .pages import DownloadPage, HomePage, ModsPage, MorePage, SettingsPage
from .pages_extra import ContentPage, SkinPage
from .terracotta_page import OnlinePage
from .download_manager import DownloadManager, DownloadManagerPage
from .motion import MotionStack
from .instance_page import InstancePage
from .minimal import MinimalWindow
from .music_native import NativeQQPage
from . import theme as _theme
from .theme import (BORDER, GLASS_INDICATOR_BORDER, GLASS_INDICATOR_FILL,
                    GLASS_PAGE_BORDER, GLASS_PAGE_FILL, GLASS_PANEL_BORDER,
                    GLASS_PANEL_FILL, GLASS_RAIL_BORDER, GLASS_RAIL_FILL,
                    INK, MUTED, PAGE_BG, PRIMARY, PRIMARY_DARK, Avatar, Card,
                    GlassPanel, apply_accent, accent_from_pixmap, set_theme,
                    make_icon, with_shadow)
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
    """PCL Glass 风格的极简顶栏：只保留窗口控制按钮，品牌放在左侧导航轨。

    登录入口移到导航轨底部的账号头像，AI 入口保留右下角悬浮头像；
    account_btn / ai_btn 仍保留为隐藏控件，兼容旧的刷新逻辑。
    """

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self._drag = None
        self.setFixedHeight(30)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 8, 0)
        lay.setSpacing(6)
        lay.addStretch(1)

        self.account_btn = QPushButton()
        self.ai_btn = QPushButton()
        self.account_btn.hide()
        self.ai_btn.hide()
        self.account_btn.clicked.connect(win.open_account)
        self.ai_btn.clicked.connect(win.open_ai)
        lay.addWidget(self.account_btn)
        lay.addWidget(self.ai_btn)

        if not IS_MAC:  # macOS 交给系统标题栏的红绿灯
            controls = GlassPanel(self, radius=11, fill=QColor(255, 255, 255, 18),
                                  border=QColor(255, 255, 255, 38), highlight=0.18)
            controls.setFixedHeight(28)
            cl = QHBoxLayout(controls)
            cl.setContentsMargins(2, 2, 2, 2)
            cl.setSpacing(2)
            self.btn_min = self._win_button("min")
            self.btn_close = self._win_button("close")
            self.btn_min.clicked.connect(win.showMinimized)
            self.btn_close.clicked.connect(win.close)
            cl.addWidget(self.btn_min)
            cl.addWidget(self.btn_close)
            lay.addWidget(controls, 0, Qt.AlignVCenter)

    def _win_button(self, name):
        b = QPushButton()
        b.setFixedSize(24, 24)
        b.setCursor(Qt.PointingHandCursor)
        b.setIcon(make_icon(name, "#E8E8EC", 13))
        b.setStyleSheet(
            "QPushButton{background:transparent; border:none; border-radius:12px;}"
            "QPushButton:hover{background:rgba(255,255,255,40);}"
            "QPushButton:pressed{background:rgba(255,255,255,66);}"
        )
        return b

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            # 优先交给系统原生拖动：无边框透明窗手动计算锚点容易把窗口重新
            # 按内容 sizeHint 撑大；startSystemMove 只移动不缩放。
            handle = self.win.windowHandle()
            if handle is not None:
                handle.startSystemMove()
                self._drag = None
            else:
                self._drag = (event.globalPosition().toPoint()
                              - self.win.geometry().topLeft())
            event.accept()

    def mouseMoveEvent(self, event):  # noqa: N802
        if self._drag is not None and event.buttons() & Qt.LeftButton:
            self.win.move(event.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, event):  # noqa: N802
        self._drag = None


class Sidebar(GlassPanel):
    """PCL-Living-Fork 式左侧导航轨：图标模式 + 玻璃选中指示条。"""

    # (文案, 图标, 对应页面栈索引)
    ITEMS = [("启动", "play", 0), ("实例", "instance", 1),
             ("版本", "download", 2), ("资源", "mods", 3),
             ("音乐", "music", 4), ("联机", "globe", 5), ("皮肤", "user", 6),
             ("更多", "pack", 7), ("设置", "settings", 8),
             ("下载管理", "tasks", 9)]

    def __init__(self, win):
        # PCL-Living-Fork 深色导航轨：展开时显示图标 + 中文标签
        super().__init__(win, radius=12, fill=QColor(13, 15, 19, 230),
                         border=QColor(255, 255, 255, 22), highlight=0.04)
        self.win = win
        self.setFixedWidth(64)
        self._expanded = False
        self._indicator_y = 0.0
        self._indicator_button = None
        self._indicator_anim = None
        self._rail_anim = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(4)

        # 左上角的品牌图片已按用户要求移除：导航轨直接从功能图标开始。
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons = []
        self.labels = []  # 与 buttons 对应的页面名称（展开侧栏时显示）
        for idx, (text, icon, page) in enumerate(self.ITEMS):
            b = QPushButton()
            b.setObjectName("GlassNav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedSize(44, 42)
            b.setIconSize(QSize(20, 20))
            b.setToolTip(text)
            b.setAccessibleName(text)
            b.setIcon(make_icon(icon, "#9AA9A6", 19))
            b.setStyleSheet(self._nav_qss(False))
            b.clicked.connect(lambda _=False, p=page: self.win.goto_page(p))
            b.toggled.connect(
                lambda checked, bb=b, ic=icon: self._on_toggle(bb, ic, checked))
            _theme.add_press_bounce(b)
            self.group.addButton(b, page)
            lay.addWidget(b, 0, Qt.AlignHCenter)
            self.buttons.append(b)
            self.labels.append(text)
        self.buttons[0].setChecked(True)

        lay.addStretch(1)

        # 导航轨展开 / 收起（PCL 把它放在侧栏底部）
        self.toggle_btn = QPushButton()
        self.toggle_btn.setObjectName("GlassRailToggle")
        self.toggle_btn.setCursor(Qt.PointingHandCursor)
        self.toggle_btn.setFixedSize(34, 28)
        self.toggle_btn.setIconSize(QSize(16, 16))
        self.toggle_btn.setIcon(make_icon("chevron_right", "#9AA9A6", 16))
        self.toggle_btn.setToolTip("展开侧栏")
        self.toggle_btn.setStyleSheet(self._toggle_qss(False))
        self.toggle_btn.clicked.connect(self.toggle_rail)
        lay.addWidget(self.toggle_btn, 0, Qt.AlignHCenter)
        lay.addSpacing(4)

        # 账号入口：PCL 把它放在导航轨底部；展开时同卡片里显示名字与登录方式
        self.account_card = GlassPanel(self, radius=12, fill=QColor(255, 255, 255, 16),
                                       border=QColor(255, 255, 255, 28), highlight=0.0)
        self.account_card.setFixedSize(46, 46)
        self.account_card.setCursor(Qt.PointingHandCursor)
        al = QHBoxLayout(self.account_card)
        al.setContentsMargins(5, 5, 6, 5)
        al.setSpacing(8)
        self.avatar = Avatar("S", 36)
        self.avatar.setCursor(Qt.PointingHandCursor)
        self.avatar.setToolTip("账号")
        # 点击统一由外层账号卡捕捉，避免头像事件冒泡后重复弹出账号窗口
        self.avatar.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        al.addWidget(self.avatar, 0, Qt.AlignVCenter)
        at = QVBoxLayout()
        at.setSpacing(0)
        self.user_label = QLabel("")
        self.user_label.setStyleSheet("color:#EDF3F1; font-size:12px; font-weight:600;")
        self.mode_label = QLabel("")
        self.mode_label.setStyleSheet("color:#93A29F; font-size:10px;")
        at.addWidget(self.user_label)
        at.addWidget(self.mode_label)
        al.addLayout(at, 1)
        self.account_card.installEventFilter(self)
        lay.addWidget(self.account_card, 0, Qt.AlignHCenter)

        ver = QLabel(f"v{VERSION}")
        ver.setAlignment(Qt.AlignCenter)
        ver.setStyleSheet("color:#7F918D; font-size:9px;")
        lay.addWidget(ver)
        # 进入主界面默认展开 PCL-LF 式侧栏（仍可点「收起侧栏」）
        self.set_rail_expanded(True, animate=False)

    @staticmethod
    def _nav_qss(expanded=False):
        if expanded:
            return ("QPushButton#GlassNav{background:transparent; border:none;"
                    "border-radius:12px; padding:0 12px; text-align:left;"
                    "color:#DCE6E3; font-size:13px; font-weight:600;}"
                    "QPushButton#GlassNav:hover{background:rgba(255,255,255,18);}"
                    "QPushButton#GlassNav:pressed{background:rgba(255,255,255,30);}")
        return ("QPushButton#GlassNav{background:transparent; border:none;"
                "border-radius:12px; padding:0;}"
                "QPushButton#GlassNav:hover{background:rgba(255,255,255,18);}"
                "QPushButton#GlassNav:pressed{background:rgba(255,255,255,30);}")

    @staticmethod
    def _toggle_qss(expanded=False):
        if expanded:
            return ("QPushButton#GlassRailToggle{background:transparent; border:none;"
                    "border-radius:10px; color:#9FADA9; font-size:12px;"
                    "padding-left:12px; text-align:left;}"
                    "QPushButton#GlassRailToggle:hover{background:rgba(255,255,255,18);"
                    "color:#E1EAE7;}")
        return ("QPushButton#GlassRailToggle{background:transparent; border:none;"
                "border-radius:10px; padding:0;}"
                "QPushButton#GlassRailToggle:hover{background:rgba(255,255,255,18);}")

    def toggle_rail(self):
        self.set_rail_expanded(not self._expanded)

    def set_rail_expanded(self, on, animate=True):
        on = bool(on)
        self._expanded = on
        for b, (text, icon, _page) in zip(self.buttons, self.ITEMS):
            b.setText(text if on else "")
            b.setFixedSize(164 if on else 44, 42)
            b.setStyleSheet(self._nav_qss(on))
            b.setIcon(make_icon(icon, "#EEF4F2" if b.isChecked() else "#9AA9A6", 19))
        self.user_label.setVisible(on)
        self.mode_label.setVisible(on)
        self.account_card.setFixedSize(164 if on else 46, 46)
        self.toggle_btn.setText("收起侧栏" if on else "")
        self.toggle_btn.setIcon(make_icon("chevron_left" if on else "chevron_right",
                                          "#9AA9A6", 16))
        self.toggle_btn.setFixedSize(164 if on else 34, 28)
        self.toggle_btn.setStyleSheet(self._toggle_qss(on))
        self.toggle_btn.setToolTip("收起侧栏" if on else "展开侧栏")
        target = 180 if on else 64
        if animate and self.isVisible():
            if self._rail_anim is not None:
                try:
                    self._rail_anim.stop()
                except Exception:
                    pass
            anim = QVariantAnimation(self)
            anim.setStartValue(float(self.width()))
            anim.setEndValue(float(target))
            anim.setDuration(240)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.valueChanged.connect(lambda v: self.setFixedWidth(int(v)))
            anim.finished.connect(lambda: self.setFixedWidth(target))
            self._rail_anim = anim
            anim.start()
        else:
            self.setFixedWidth(target)
        self.updateGeometry()
        # 布局全部就位后重画选中滑块，并让二级侧栏里的 AI / 音乐浮标跟着挪
        QTimer.singleShot(260 if animate else 20, self._after_rail_layout)

    def _after_rail_layout(self):
        self._sync_indicator(False)
        try:
            self.win._place_music()
        except Exception:
            pass

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        if self._indicator_button is None:
            for b in self.buttons:
                if b.isChecked():
                    self._indicator_button = b
                    break
        QTimer.singleShot(0, lambda: self._sync_indicator(False))

    def _on_toggle(self, button, icon, checked):
        button.setIcon(make_icon(icon, "#EEF4F2" if checked else "#9AA9A6", 19))
        if checked:
            self._indicator_button = button
            self._sync_indicator(True)

    def _sync_indicator(self, animate=False):
        b = self._indicator_button
        if b is None:
            for item in self.buttons:
                if item.isChecked():
                    b = item
                    break
        if b is None:
            return
        self._indicator_button = b
        target = float(b.y())
        if not animate or abs(target - self._indicator_y) < 0.5:
            self._indicator_y = target
            self.update()
            return
        if self._indicator_anim is not None:
            try:
                self._indicator_anim.stop()
            except Exception:
                pass
        anim = QVariantAnimation(self)
        anim.setStartValue(float(self._indicator_y))
        anim.setEndValue(target)
        anim.setDuration(190)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.valueChanged.connect(self._indicator_step)
        self._indicator_anim = anim
        anim.start()

    def _indicator_step(self, value):
        try:
            self._indicator_y = float(value)
        except (TypeError, ValueError):
            return
        self.update()

    def paintEvent(self, event):  # noqa: N802
        super().paintEvent(event)
        b = self._indicator_button
        if b is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(float(b.x()), self._indicator_y, float(b.width()), float(b.height()))
        path = QPainterPath()
        path.addRoundedRect(rect, 12.0, 12.0)
        # 深色导航轨上的浅色选中胶囊（与 PCL-LF 的灰玻璃主调一致）
        p.fillPath(path, QColor(255, 255, 255, 22))
        p.setPen(QPen(QColor(255, 255, 255, 34), 1.0))
        p.drawPath(path)
        accent = QColor("#DCE7E4")
        p.setPen(Qt.NoPen)
        p.setBrush(accent)
        p.drawRoundedRect(QRectF(rect.x() + 3.0, rect.y() + 11.0, 2.4, rect.height() - 22.0),
                          1.2, 1.2)
        p.end()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.MouseButtonRelease and obj is getattr(
                self, "account_card", None):
            self.win.open_account()
            return True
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
        self.avatar.setToolTip(f"账号：{name}\n{self.mode_label.text()}（点击切换 / 登录）")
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
        for b, (_, icon, page) in zip(self.buttons, self.ITEMS):
            b.setIcon(make_icon(icon, "#EEF4F2" if b.isChecked() else "#9AA9A6", 19))
        self.update()

    def select(self, page):
        for b in self.buttons:
            b.setChecked(self.group.id(b) == page)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        # PCL 风格全局动效：滚轮平滑滚动 / 按钮回弹 / 弹窗淡入
        try:
            from .motion_fx import install_motion_fx
            install_motion_fx(QApplication.instance())
        except Exception:
            pass
        self.setWindowTitle(APP_TITLE)
        if IS_MAC:
            # macOS：保留系统标题栏，红绿灯 / 全屏都走原生
            self.setWindowFlags(Qt.Window)
        else:
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
            self.setAttribute(Qt.WA_TranslucentBackground)
        # PCL Glass 外壳：64px 导航轨 + 230px 二级启动侧栏 + 约 740px 页面区。
        # 二级侧栏里有启动按钮，不能为了页面宽度把它藏掉；小屏只缩窗口，不藏侧栏。
        self._W, self._H = 1100, 680
        scr = QApplication.primaryScreen()
        if scr is not None:
            g = scr.availableGeometry()
            self._W = max(900, min(1100, g.width() - 80))
            self._H = max(620, min(680, g.height() - 80))
        self.setMinimumSize(self._W, self._H)
        if not IS_MAC:
            # Windows：窗口尺寸彻底锁死。顶层布局按 sizeHint 重排时若不锁最大/
            # 固定尺寸，拖动标题栏（系统拖动触发重排）会把窗口撑大，这里用固定
            # 尺寸 + 覆盖 sizeHint 双保险。
            self.setFixedSize(self._W, self._H)
        self.resize(self._W, self._H)
        if scr is not None:
            g = scr.availableGeometry()
            self.move(g.x() + (g.width() - self._W) // 2,
                      g.y() + (g.height() - self._H) // 2)

        self.manifest = None
        self._toasts = []
        self._progress_toasts = {}
        self._manifest_loading = False
        self._manifest_cbs = []
        self._wallpaper_pm = None
        self._wallpaper_blur = None
        self._wallpaper_path = ""

        # 顶层窗口**不挂布局**：一旦顶层带布局，布局 sizeHint（约 1242×668）会在
        # 显示/系统拖动重排时把窗口撑大，固定尺寸在无边框透明窗 + 125% 缩放环境
        # 下夹不住。根部件 Root 作为直接子部件，几何由 resizeEvent 手动铺满。
        self.root = Root(self)
        self.root.setGeometry(self.rect())

        # 灵动视效的柔光背景，垫在所有内容下面（已改为静态缓存，避免持续重绘）
        self.blobs = _theme.GlassBlobs(self.root)
        self.blobs.setGeometry(self.root.rect())
        self.blobs.lower()

        v = QVBoxLayout(self.root)
        v.setSizeConstraint(QLayout.SetNoConstraint)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.titlebar = TitleBar(self)
        v.addWidget(self.titlebar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 12, 12)
        body.setSpacing(24)
        v.addLayout(body, 1)
        self._body_layout = body

        self.sidebar = Sidebar(self)
        body.addWidget(self.sidebar)

        # 二级侧栏：首页的深色 PCL-LF 启动卡片；其它页面隐藏，把宽度让给内容
        self.secondary = GlassPanel(self, radius=14, fill=QColor(21, 24, 29, 225),
                                    border=QColor(255, 255, 255, 22), highlight=0.04)
        self.secondary.setFixedWidth(230)
        self.secondary_lay = QVBoxLayout(self.secondary)
        self.secondary_lay.setContentsMargins(14, 16, 14, 16)
        self.secondary_lay.setSpacing(0)
        body.addWidget(self.secondary)

        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)
        body.addWidget(content, 1)

        # 页面底板：浅色玻璃，让旧页面在深色外壳里依然有统一的浅色阅读区
        # 不给整页容器挂 QGraphicsDropShadowEffect：那会让整页和所有子控件
        # 在每次重绘时离屏合成，切页/滚动会明显卡顿。保留白底和细边框即可。
        self.page_surface = GlassPanel(content, radius=14, fill=GLASS_PAGE_FILL,
                                       border=GLASS_PAGE_BORDER, highlight=0.0)
        ps_layout = QVBoxLayout(self.page_surface)
        ps_layout.setContentsMargins(18, 16, 18, 16)
        ps_layout.setSpacing(0)
        self.stack = MotionStack()
        ps_layout.addWidget(self.stack)
        cl.addWidget(self.page_surface)

        # 所有安装 / 下载入口共用的任务管理器；进度页自动打开，也可从导航进入
        self.downloads = DownloadManager(self)
        self.home = HomePage(self)
        self.downloads.log_sink = self.home.append_log
        self.instances = InstancePage(self)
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
        self.download_manager_page = DownloadManagerPage(self)
        # 首页的账号 / 版本 / 启动控件搬进二级侧栏，首页主体只放 Glass 仪表盘
        command_panel = getattr(self.home, "command_panel", None)
        if command_panel is not None:
            self.secondary_lay.addWidget(command_panel)
        self.secondary.setVisible(self.width() >= 900)
        for page in (self.home, self.instances, self.download, self.content,
                     self.music_hub, self.online, self.skin, self.more,
                     self.settings, self.download_manager_page):
            self.stack.addWidget(page)
        self._download_back_index = self.stack.indexOf(self.download)
        self.downloads.started.connect(self._on_download_started)

        # 极简首页：独立无边框窗口，进入极简时把整个主窗口藏起来（不再叠在主界面上）
        self._content_box = content
        self._content_lay = cl
        self.min_win = None
        self._minimal_on = False
        self._home_shell = True
        self._lyrics_fullscreen = False

        self.sidebar.refresh_user()
        self.refresh_site_account()
        self.ensure_manifest()
        self._init_music()
        self.reload_wallpaper()
        self._apply_home_shell(True)
        # 启动 2 秒后静默查一次新版本（设置过服务器地址才查）
        self._updating = False
        self._upd_job = None
        QTimer.singleShot(2000, lambda: self.check_update(silent=True))
        # 极简首页功能已删除，不再按旧配置自动进入。

    def sizeHint(self):  # noqa: N802
        # 覆盖顶层 sizeHint：子页面需求不一致，绝不能让布局据此把窗口撑大。
        return QSize(self._W, self._H)

    def showEvent(self, event):  # noqa: N802
        # 无边框 + 透明背景的窗首次布局可能塌到内容 sizeHint，这里在真正
        # 显示后再强制一次目标尺寸并居中，避免「刚打开偏小、点一下才变大」。
        super().showEvent(event)
        if not getattr(self, "_size_locked", False):
            self._size_locked = True
            if not IS_MAC:
                self.setFixedSize(self._W, self._H)
            self.resize(self._W, self._H)
            scr = QApplication.primaryScreen()
            if scr is not None:
                g = scr.availableGeometry()
                self.move(g.x() + (g.width() - self._W) // 2,
                          g.y() + (g.height() - self._H) // 2)
            self._sync_native_size()
        # 布局稳定后再把音乐 / AI 浮标放进二级侧栏留白
        QTimer.singleShot(0, self._place_music)
        # 首次启动：260ms 轻微淡入（PCL 启动动画的简化版，不改动尺寸与位置）
        if (not getattr(self, "_intro_fade_played", False)
                and os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"):
            self._intro_fade_played = True
            QTimer.singleShot(0, self._play_intro_fade)

    def _play_intro_fade(self):
        try:
            self.setWindowOpacity(0.0)
            anim = QPropertyAnimation(self, b"windowOpacity", self)
            anim.setDuration(260)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.start()
            self._intro_fade_anim = anim
        except Exception:
            try:
                self.setWindowOpacity(1.0)
            except Exception:
                pass

    def _fixed_physical(self):
        scale = self.devicePixelRatio() or 1.0
        return int(round(self._W * scale)), int(round(self._H * scale))

    def _sync_native_size(self):
        """把原生 HWND 尺寸同步回固定物理尺寸，消除 Qt 控件与原生窗口脱钩。"""
        if os.name != "nt" or IS_MAC or getattr(self, "_lyrics_fullscreen", False):
            return
        try:
            import ctypes
            hwnd = int(self.winId())
            px, py = self._fixed_physical()
            SWP_NOMOVE = 0x0002
            SWP_NOZORDER = 0x0004
            SWP_NOACTIVATE = 0x0010
            SWP_NOOWNERZORDER = 0x0200
            ctypes.windll.user32.SetWindowPos(
                hwnd, 0, 0, 0, px, py,
                SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_NOOWNERZORDER)
        except Exception:
            pass

    def nativeEvent(self, eventType, message):  # noqa: N802
        # 原生层拦截 WM_GETMINMAXINFO：把最大/最小跟踪尺寸都夹回固定物理尺寸，
        # 系统拖动或重排时 OS 也无法把窗口放大。
        if (os.name == "nt" and not IS_MAC
                and not getattr(self, "_lyrics_fullscreen", False)
                and isinstance(eventType, (bytes, bytearray, memoryview))):
            try:
                if bytes(eventType) == b"windows_generic_MSG":
                    import ctypes
                    from ctypes import wintypes
                    msg = wintypes.MSG.from_address(message)
                    if msg.message == 0x0024:  # WM_GETMINMAXINFO
                        class MINMAXINFO(ctypes.Structure):
                            _fields_ = [
                                ("ptReserved", wintypes.POINT),
                                ("ptMaxSize", wintypes.POINT),
                                ("ptMaxPosition", wintypes.POINT),
                                ("ptMinTrackSize", wintypes.POINT),
                                ("ptMaxTrackSize", wintypes.POINT),
                            ]
                        info = ctypes.cast(msg.lParam, ctypes.POINTER(MINMAXINFO)).contents
                        px, py = self._fixed_physical()
                        info.ptMaxSize.x = px
                        info.ptMaxSize.y = py
                        info.ptMaxTrackSize.x = px
                        info.ptMaxTrackSize.y = py
                        info.ptMinTrackSize.x = px
                        info.ptMinTrackSize.y = py
                        return True, 0
            except Exception:
                pass
        return super().nativeEvent(eventType, message)

    # ---------- 壁纸 ----------
    def reload_wallpaper(self):
        # 壁纸重新生效：铺在深色半透明面板后面；主题强调色仍严格跟随设置。
        path = str(cfg.get("wallpaper") or "")
        pm = None
        if path and os.path.exists(path):
            loaded = QPixmap(path)
            if not loaded.isNull():
                pm = loaded
        self._wallpaper_pm = pm
        self._wallpaper_blur = self._make_blur_backdrop(pm) if pm is not None else None
        self._wallpaper_path = path
        set_theme(cfg.get("theme") or "sakura")
        if hasattr(self, "instances") and hasattr(self, "music_hub"):
            try:
                self.retheme()
            except Exception:
                pass
        self.update()

    @staticmethod
    def _wallpaper_center_crop(pm, w, h):
        """按窗口比例等比放大（不拉伸），再从中心裁出 w×h 的壁纸。"""
        if pm is None or pm.isNull() or w <= 0 or h <= 0:
            return QPixmap()
        scaled = pm.scaled(w, h, Qt.KeepAspectRatioByExpanding,
                           Qt.SmoothTransformation)
        # KeepAspectRatioByExpanding 保证放大后两边都不小于目标尺寸；
        # 多出来的部分左右 / 上下对称裁掉，主体始终居中。
        sw, sh = scaled.width(), scaled.height()
        if sw < w or sh < h:
            # 极端比例 / 取整异常的兜底：先画到同尺寸画布再居中裁切
            canvas = QPixmap(w, h)
            canvas.fill(Qt.transparent)
            p = QPainter(canvas)
            p.drawPixmap((w - sw) // 2, (h - sh) // 2, scaled)
            p.end()
            return canvas
        return scaled.copy(max(0, (sw - w) // 2), max(0, (sh - h) // 2), w, h)

    def _make_blur_backdrop(self, pm):
        """把居中裁成窗口比例的壁纸做一次高斯模糊，作为毛玻璃背板。"""
        if pm is None or pm.isNull():
            return None
        w, h = max(1, self.width()), max(1, self.height())
        scaled = self._wallpaper_center_crop(pm, w, h)
        scene = QGraphicsScene()
        item = QGraphicsPixmapItem(scaled)
        eff = QGraphicsBlurEffect()
        eff.setBlurRadius(22)
        item.setGraphicsEffect(eff)
        scene.addItem(item)
        out = QPixmap(w, h)
        out.fill(Qt.transparent)
        g = QPainter(out)
        scene.render(g)
        g.end()
        return out

    def paintEvent(self, event):  # noqa: N802
        # 全应用统一纯黑背景：不画壁纸、渐变、光斑或毛玻璃浅罩
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()
        win_path = QPainterPath()
        win_path.addRoundedRect(QRectF(rect), 18, 18)
        p.setClipPath(win_path)
        p.fillRect(rect, QColor("#000000"))
        back = self._wallpaper_blur if self._wallpaper_blur is not None else self._wallpaper_pm
        if back is not None and not back.isNull():
            if back.size() == rect.size():
                p.drawPixmap(0, 0, back)
            else:
                # 未生成缓存（或窗口尺寸刚变化）时同样按窗口比例居中裁切
                p.drawPixmap(0, 0, self._wallpaper_center_crop(
                    back, rect.width(), rect.height()))
            # 压暗壁纸，保证深色面板上的文字可读（同时保留一些颜色与质感）
            p.fillRect(rect, QColor(0, 0, 0, 92))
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

        # AI 悬浮按钮（头像图标，可拖动，单击开 AI 页）
        try:
            from .ai_dot import AIDot
            self.ai_dot = AIDot(self)
            self.ai_dot.place_default()
            self.ai_dot.raise_()
        except Exception:
            self.ai_dot = None
        # 新外壳下把音乐 / AI 浮标停进二级侧栏的留白里，别压住页面
        self._place_music()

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
        """玻璃开关 / 背景柔光显示状态同步到背景层。"""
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
        """放置音乐 / AI 浮标：优先停在二级侧栏留白，小窗回退到右下角。"""
        music = getattr(self, "music", None)
        ai = getattr(self, "ai_dot", None)
        secondary = getattr(self, "secondary", None)
        if (secondary is not None and not secondary.isHidden()
                and not getattr(self, "_home_shell", False)):
            base = secondary.mapTo(self, QPoint(0, 0))
            gap = 10
            total = ((ai.width() if ai is not None else 0) + gap
                     + (music.width() if music is not None else 0))
            x = base.x() + (secondary.width() - total) // 2
            yc = base.y() + int(secondary.height() * 0.52)
            if ai is not None:
                ai.move(x, yc - ai.height() // 2)
                ai.raise_()
            if music is not None:
                music.move(x + (ai.width() if ai is not None else 0) + gap,
                           yc - music.height() // 2)
                music.raise_()
            return
        if music is not None:
            extra = 0
            try:
                cur = self.stack.currentWidget()
                if cur in (getattr(self, "music_hub", None), getattr(self, "music_page", None),
                           getattr(self, "netease_page", None)):
                    extra = 88   # 播放条在底部，浮标往上让开
            except Exception:
                extra = 0
            music.move(self.width() - music.width() - 34,
                       self.height() - music.height() - 34 - extra)
        if ai is not None:
            ai.place_default()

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
        root = getattr(self, "root", None)
        if root is not None:
            root.setGeometry(self.rect())
        secondary = getattr(self, "secondary", None)
        if secondary is not None:
            secondary.setVisible(self.width() >= 900
                                 and getattr(self, "_home_shell", False))
        # 兜底：任何来自系统/布局的越界尺寸都夹回固定尺寸，避免拖动标题栏变大。
        # 歌词整屏模式期间不夹，允许主窗口真的铺满屏幕。
        if (not IS_MAC and not getattr(self, "_lyrics_fullscreen", False)
                and not getattr(self, "_clamping", False)):
            if self.width() != self._W or self.height() != self._H:
                self._clamping = True
                self.setFixedSize(self._W, self._H)
                self._clamping = False
            self._sync_native_size()
        # 窗口缩放后按新尺寸重建模糊背板，保证壁纸铺满整窗、不留拉伸白边
        if self._wallpaper_pm is not None and not self._wallpaper_pm.isNull():
            self._wallpaper_blur = self._make_blur_backdrop(self._wallpaper_pm)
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
        for page in (self.instances, self.download, self.content, self.online,
                     self.skin, self.more):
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
        for page in ("home", "settings", "music_page", "netease_page",
                     "music_hub", "instances", "content", "download",
                     "online", "skin", "more", "download_manager_page"):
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
        blobs = getattr(self, "blobs", None)
        if blobs is not None:
            blobs.invalidate()
        self.update()

    # ================= AI 操作层：让 AI 能直接驱动启动器 =================

    def ai_help(self) -> str:
        return ("我能直接操作启动器：\n"
                "· 打开/切到某页（首页、实例、版本、资源、音乐、联机、皮肤、更多、设置）\n"
                "· 启动游戏 / 关掉游戏、切换登录账号\n"
                "· 搜模组 xxx、下一首、暂停 / 继续播放\n"
                "· 内存优化、换主题、开/关灵动视效\n"
                "· 检查更新、打开官网、打开音乐目录\n"
                "· 切 QQ 音乐 / 网易云音乐、同步我喜欢")

    # 页面名 → 栈下标（与 self.stack 添加顺序一致）
    AI_PAGES = [("首页", 0, "首页"), ("启动", 0, "首页"),
                ("实例", 1, "实例"), ("版本", 2, "版本下载"), ("下载", 2, "版本下载"),
                ("资源", 3, "资源"), ("模组", 3, "资源"),
                ("音乐", 4, "音乐"), ("联机", 5, "联机"),
                ("皮肤", 6, "皮肤"), ("更多", 7, "更多"), ("设置", 8, "设置")]

    def ai_action(self, text: str):
        """返回 (是否已处理, 回复文本)。命中操作就直接驱动启动器，异常如实回告。"""
        q = (text or "").strip()
        low = q.lower()
        if not q:
            return False, ""
        if any(k in q for k in ("你能做什么", "会什么", "能干什么", "帮助", "help")):
            return True, self.ai_help()

        # 启动游戏优先识别，避免被“进”这类跳转词抢先
        if any(k in q for k in ("启动游戏", "开游戏", "开始游戏", "进游戏")):
            self.goto_page(0)
            self.home.on_launch()
            return True, "已开始启动游戏，进度看首页的进度条。"

        # 页面跳转
        if any(k in q for k in ("打开", "进入", "进", "切到", "去", "回到", "看看")):
            for key, idx, label_name in self.AI_PAGES:
                if key in q:
                    self.goto_page(idx)
                    return True, "已切到「%s」页。" % label_name

        if any(k in q for k in ("关闭游戏", "关掉游戏", "结束游戏", "杀进程", "关闭进程")):
            self.home.kill_game()
            return True, "已尝试结束游戏进程。"

        if any(k in q for k in ("切换账号", "登录账号", "登录", "账号", "注册")):
            self.open_account()
            return True, "已打开账号登录窗口。"

        if "内存优化" in q or "清理内存" in q or ("优化" in q and "内存" in q):
            return self._ai_memory_optimize()

        if "下一首" in q or "next" in low:
            self.music_page.next_track()
            return True, "已切到下一首。"

        if "暂停" in q:
            self.music_page.toggle_play()
            return True, "已切换播放/暂停。"

        if "qq音乐" in low:
            self.goto_page(4)
            self.music_hub.show_tab(0)
            return True, "已切到 QQ 音乐。"
        if "网易云" in q:
            self.goto_page(4)
            self.music_hub.show_tab(1)
            return True, "已切到网易云音乐。"

        if "我喜欢" in q or ("同步" in q and "红心" in q):
            self.goto_page(4)
            self.music_hub.show_tab(1)
            self.netease_page.load_like()
            return True, "正在同步「我喜欢」歌单。"

        for key, name in (("樱粉", "sakura"), ("雾蓝", "mist"), ("薄荷", "mint"),
                          ("暖沙", "dune"), ("草绿", "grass"), ("天空", "sky"),
                          ("金黄", "gold"), ("暮紫", "dusk"), ("夜墨", "night")):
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

        if "检查更新" in q or ("更新" in q and "检查" in q):
            self.settings.check_update_now()
            return True, "已开始检查新版本。"

        if "官网" in q:
            self.settings.open_website()
            return True, "已打开官网。"

        if "音乐目录" in q:
            self.settings.open_music_dir()
            return True, "已打开本地音乐目录。"

        # 搜模组 / 资源：资源页在内容栈里的下标为 3，内层模组列表在 content.mods
        for pre in ("搜模组", "搜索模组", "找模组", "搜资源", "搜光影"):
            if pre in q:
                kw = q.split(pre, 1)[1].strip(" ：:，,")
                self.goto_page(3)
                mods = getattr(self.content, "mods", None)
                if mods is not None:
                    if kw:
                        mods.search.setText(kw)
                        mods.do_search()
                        return True, "已在资源页搜索「%s」。" % kw
                    mods.do_search()
                return True, "已打开资源页，直接输入关键词搜吧。"

        if "安装" in q and ("版本" in q or "forge" in low or "fabric" in low):
            self.goto_page(2)
            return True, "已打开版本页，选好版本点「安装」。"

        # 兜底：不带跳转词也能按页面名切页
        for key, idx, label_name in self.AI_PAGES:
            if key in q:
                self.goto_page(idx)
                return True, "已切到「%s」页。" % label_name

        return False, ""

    def _ai_memory_optimize(self):
        """AI 触发内存优化：复用更多页的优化入口（非管理员会弹 UAC 提权）。"""
        more = getattr(self, "more", None)
        if more is not None and hasattr(more, "_optimize_memory"):
            try:
                more._optimize_memory()
                return True, "已开始内存优化，弹出 UAC 请点「是」授权。"
            except Exception as e:
                return False, "内存优化失败：%s" % str(e)
        return False, "当前页面没有内存优化入口。"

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

    def exit_minimal_and_goto(self, page, tab=None):
        """退出极简窗口并跳到主界面某一页（设置这类页只在主界面里有）。"""
        self.set_minimal(False)

        def go():
            self.goto_page(page)
            if tab is not None and page == 1:
                try:
                    self.instances.set_tab(tab)
                except Exception:
                    pass

        QTimer.singleShot(0, go)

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
        # 主窗口隐藏后把背景柔光层也收起来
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
            if self.root.layout() is not None:
                self.root.layout().setContentsMargins(0, 0, 0, 0)
            self._content_lay.setContentsMargins(0, 0, 0, 0)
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

    def _on_download_started(self, task):
        """PCL 风格：开始下载就自动打开下载管理进度页。"""
        if not getattr(task, "auto_open", True):
            return
        idx = self.stack.indexOf(self.download_manager_page)
        if idx < 0:
            return
        cur = self.stack.currentIndex()
        if cur != idx:
            self._download_back_index = cur
            self.goto_page(idx)
        else:
            self.download_manager_page.refresh()

    def leave_download_manager(self):
        """进度页的返回按钮：回到启动下载前所在的页面。"""
        idx = int(getattr(self, "_download_back_index", -1))
        manager_idx = self.stack.indexOf(self.download_manager_page)
        if idx < 0 or idx >= self.stack.count() or idx == manager_idx:
            idx = self.stack.indexOf(self.download)
        self.goto_page(idx)

    def _apply_home_shell(self, home):
        """首页使用 PCL-LF 深色启动壳；其它页面恢复原有浅色阅读区。"""
        home = bool(home)
        self._home_shell = home
        ps = getattr(self, "page_surface", None)
        if ps is not None:
            layout = ps.layout()
            if layout is not None:
                if home:
                    layout.setContentsMargins(0, 0, 0, 0)
                else:
                    layout.setContentsMargins(18, 16, 18, 16)
            ps._highlight = 0.0
            if home:
                ps.set_colors(QColor(0, 0, 0, 0), QColor(0, 0, 0, 0))
            else:
                ps.set_colors(GLASS_PAGE_FILL, GLASS_PAGE_BORDER)
        sec = getattr(self, "secondary", None)
        if sec is not None:
            sec.setVisible(home and self.width() >= 900)
        blobs = getattr(self, "blobs", None)
        if blobs is not None:
            # 灵动视效开启时显示静态柔光；关闭时纯黑无光斑
            blobs.set_active(bool(getattr(_theme, "GLASS", False)))
        self.update()
        try:
            self._place_music()
        except Exception:
            pass

    def _fit_lyrics_screen(self):
        """部分无边框窗口不跟随 showFullScreen 的屏幕尺寸，这里强制铺满当前屏幕。"""
        if not getattr(self, "_lyrics_fullscreen", False):
            return
        try:
            scr = self.screen() or QApplication.primaryScreen()
            if scr is not None:
                geo = scr.geometry()
                if self.geometry() != geo:
                    self.setGeometry(geo)
                self.raise_()
        except Exception:
            pass

    def set_lyrics_fullscreen(self, on):
        """歌词面板的「全屏（整个屏幕）」：主窗口真正 showFullScreen，并临时
        收起侧栏 / 标题栏 / 悬浮头像 / 音乐枢纽标签，只留下歌词画布。"""
        on = bool(on)
        if getattr(self, "_lyrics_fullscreen", False) == on:
            return
        if on:
            self._lyrics_fullscreen = True
            self._lyrics_fs_geometry = self.geometry()
            self._lyrics_fs_hidden = []
            for w in (getattr(self, "titlebar", None), getattr(self, "sidebar", None),
                      getattr(self, "music", None), getattr(self, "ai_dot", None)):
                if w is not None:
                    self._lyrics_fs_hidden.append((w, w.isVisible()))
                    w.hide()
            try:
                self.music_hub.set_tabs_visible(False)
            except Exception:
                pass
            self._body_layout.setContentsMargins(0, 0, 0, 0)
            ps = self.page_surface
            ps._highlight = 0.0
            ps.set_colors(QColor(0, 0, 0, 0), QColor(0, 0, 0, 0))
            lay = ps.layout()
            if lay is not None:
                lay.setContentsMargins(0, 0, 0, 0)
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self.showFullScreen()
            self._fit_lyrics_screen()
            QTimer.singleShot(0, self._fit_lyrics_screen)
            QTimer.singleShot(120, self._fit_lyrics_screen)
            self.raise_()
        else:
            self._lyrics_fullscreen = False
            self.showNormal()
            for w, vis in getattr(self, "_lyrics_fs_hidden", []):
                try:
                    w.setVisible(vis)
                except Exception:
                    pass
            self._lyrics_fs_hidden = []
            try:
                self.music_hub.set_tabs_visible(True)
            except Exception:
                pass
            self._body_layout.setContentsMargins(0, 0, 12, 12)
            self.setFixedSize(self._W, self._H)
            self.resize(self._W, self._H)
            geo = getattr(self, "_lyrics_fs_geometry", None)
            if geo is not None:
                self.setGeometry(geo)
            self._apply_home_shell(self._home_shell)
            self._sync_native_size()
            self._place_music()
            self.update()

    def goto_page(self, index):
        if index < 0 or index >= self.stack.count():
            return
        if getattr(self, "_minimal_on", False):
            self.set_minimal(False)
        if getattr(self, "_lyrics_fullscreen", False):
            # 侧栏在整屏歌词时是隐藏的，导航跳页前先退出歌词整屏
            self.set_lyrics_fullscreen(False)
        old_index = self.stack.currentIndex()
        old_pix = None
        if index != old_index and self.stack.isVisible():
            try:
                old_pix = self.stack.currentWidget().grab()
            except Exception:
                old_pix = None
        self._apply_home_shell(index == 0)
        self.stack.setCurrentIndex(index, old_pix)
        self.sidebar.select(index)
        self._place_music()
        page = self.stack.widget(index)

        def _refresh():
            try:
                if page is self.home:
                    self.home.refresh()
                elif page is self.instances:
                    self.instances.refresh_from_nav()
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
                elif page is self.download_manager_page:
                    self.download_manager_page.refresh()
            except Exception:
                pass

        # 刷新推迟到下一帧：先把页面切换画出来，避免主线程被磁盘/网络 IO 卡住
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
        try:
            if hasattr(self, "online"):
                self.online.shutdown()
        except Exception:
            pass
        super().closeEvent(event)