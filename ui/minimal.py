"""极简模式：独立无边框窗口，自带 启动 / 下载 / 设置 / 工具 四个页面。

界面对齐 PCL2：顶部导航胶囊 + 浅色卡片布局；四个页面全部活在极简窗口内部，
点导航只在这一个窗口里切，不会跳回主界面，也不依赖主界面上任何控件。
"""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QMenu, QPushButton,
                               QStackedWidget, QVBoxLayout, QWidget)

from core import install, skin as skin_api
from core.config import cfg

from . import theme as _theme
from .minimal_pages import (MinDownloadPage, MinSettingsPage, MinToolsPage,
                            page_qss)
from .theme import PRIMARY, Avatar, make_icon
from .workers import run_job

NAV = [("启动", "play", 0), ("下载", "download", 1),
       ("设置", "settings", 2), ("工具", "mods", 3)]

NAV_QSS = (
    "QPushButton#MinTab{background:transparent; color:#6B7280; border:none;"
    "font-size:13.5px; font-weight:600; padding:7px 16px; border-radius:10px;}"
    "QPushButton#MinTab:hover{background:rgba(233,85,138,0.10); color:#C33F6F;}"
    "QPushButton#MinTab#MinTabOn{background:%s; color:#FFFFFF; font-weight:700;}" % PRIMARY)


class MinNav(QWidget):
    """顶栏：无边框窗口下负责拖动 / 双击最大化。"""

    def __init__(self, host):
        super().__init__()
        self.host = host
        self._drag = None

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            self._drag = event.globalPosition().toPoint() - self.host.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):  # noqa: N802
        if self._drag is not None and event.buttons() & Qt.LeftButton:
            self.host.move(event.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, event):  # noqa: N802
        self._drag = None

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        self.toggle_max()

    def toggle_max(self):
        if self.host.isMaximized():
            self.host.showNormal()
        else:
            self.host.showMaximized()


class LaunchTile(QPushButton):
    """大号启动块：上面「启动游戏」，下面小字版本名。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(64)
        self.setStyleSheet(
            "QPushButton{background:%s; color:#FFFFFF; border:none; border-radius:14px;}"
            "QPushButton:hover{background:%s;}"
            "QPushButton:pressed{background:%s;}" % (
                PRIMARY, _theme.PRIMARY_DARK, _theme.PRIMARY_DARK))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 12, 0, 12)
        lay.setSpacing(2)
        self.big = QLabel("启动游戏")
        self.big.setAlignment(Qt.AlignCenter)
        self.big.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.big.setStyleSheet("color:#FFFFFF; font-size:17px; font-weight:700;")
        self.sub = QLabel("—")
        self.sub.setAlignment(Qt.AlignCenter)
        self.sub.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.sub.setStyleSheet("color:rgba(255,255,255,0.82); font-size:11.5px;")
        lay.addWidget(self.big)
        lay.addWidget(self.sub)


class MinHome(QWidget):
    """启动页：居中的账号皮肤卡片（已去掉新闻主页）。"""

    def __init__(self, win, host):
        super().__init__()
        self.win = win
        self.host = host
        body = QHBoxLayout(self)
        body.setContentsMargins(16, 14, 16, 14)
        body.setSpacing(12)
        body.addStretch(1)

        # ---------- 账号卡片
        card = QWidget()
        card.setObjectName("MinCard")
        lv = QVBoxLayout(card)
        lv.setContentsMargins(20, 18, 20, 18)
        lv.setSpacing(8)

        head = QLabel("🛡  正版登录")
        head.setStyleSheet("color:%s; font-size:13px; font-weight:700;" % _theme.PRIMARY_DARK)
        lv.addWidget(head)

        self.avatar = Avatar("S", size=72)
        lv.addWidget(self.avatar, 0, Qt.AlignHCenter)
        lv.addSpacing(2)

        self.name_lb = QLabel("Steve")
        self.name_lb.setAlignment(Qt.AlignCenter)
        self.name_lb.setStyleSheet("color:#1F2937; font-size:16px; font-weight:700;")
        lv.addWidget(self.name_lb)

        self.verify_lb = QLabel("正版验证")
        self.verify_lb.setAlignment(Qt.AlignCenter)
        self.verify_lb.setStyleSheet("color:#8B95A3; font-size:11px;")
        lv.addWidget(self.verify_lb)

        lv.addStretch(1)

        self.launch_tile = LaunchTile()
        self.launch_tile.clicked.connect(self.launch)
        lv.addWidget(self.launch_tile)

        row = QHBoxLayout()
        row.setSpacing(8)
        b1 = QPushButton("版本选择")
        b2 = QPushButton("版本设置")
        for b, tab in ((b1, 0), (b2, 1)):
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(38)
            b.setStyleSheet(
                "QPushButton{background:#FFFFFF; color:%s; border:1px solid #F0C9D8;"
                "border-radius:11px; font-size:12.5px; font-weight:600;}"
                "QPushButton:hover{background:%s;}" % (PRIMARY, _theme.PRIMARY_SOFT))
            b.clicked.connect(
                lambda _=False, t=tab: self.win.exit_minimal_and_goto(1, tab=t))
            row.addWidget(b, 1)
        lv.addLayout(row)

        body.addWidget(card)
        body.addStretch(1)

        self.versions = []
        self.current = ""
        self._poll = None

    # ---------- 状态
    def refresh(self):
        name = cfg.get("username") or "Steve"
        self.avatar.setText_initial(name)
        self.avatar.clear_pixmap()

        mc = cfg.get("account") or {}
        logged = bool(mc.get("access_token") and mc.get("uuid"))
        if logged:
            name = mc.get("name") or name
            kind = (mc.get("type") or "").lower()
            if kind == "authlib":
                self.verify_lb.setText("%s 正版" % (mc.get("server") or "外置登录"))
            else:
                self.verify_lb.setText("正版验证")
            uuid = mc.get("uuid") or ""
            job = run_job(lambda sig: skin_api.ensure_head(
                uuid, mc.get("name") or "", mc.get("skin") or "",
                api_root=mc.get("api_root") or ""))
            job.signals.done.connect(self._set_head)
            job.signals.error.connect(lambda _e: None)
        else:
            self.verify_lb.setText("离线模式")
        self.name_lb.setText(name)

        self.versions = install.installed_versions() or []
        cur = cfg.get("last_version")
        ids = [v["id"] for v in self.versions]
        if cur not in ids:
            cur = ids[0] if ids else ""
        self.current = cur
        self.launch_tile.sub.setText(cur or "没有已安装版本")
        self.launch_tile.setEnabled(bool(cur))

    def _set_head(self, path):
        if not path:
            return
        self.avatar.set_pixmap_path(path)

    # ---------- 启动
    def launch(self):
        if not self.current:
            self.win.show_toast("没有版本", "先去「下载」页装一个再启动", seconds=3)
            return
        ids = [v["id"] for v in self.versions]
        if len(ids) > 1:
            menu = QMenu(self)
            for vid in ids:
                act = menu.addAction(("✓ " if vid == self.current else "　 ") + vid)
                act.triggered.connect(lambda _=False, v=vid: self._do_launch(v))
            menu.exec(self.launch_tile.mapToGlobal(self.launch_tile.rect().topLeft()))
        else:
            self._do_launch(self.current)

    def _do_launch(self, vid):
        home = getattr(self.win, "home", None)
        if home is None:
            return
        self.current = vid
        cfg["last_version"] = vid
        cfg.save()
        self.launch_tile.sub.setText(vid)
        try:
            idx = home.version_combo.findData(vid)
            if idx >= 0:
                home.version_combo.setCurrentIndex(idx)
        except Exception:
            pass
        self.launch_tile.big.setText("启动中…")
        home.on_launch()
        if self._poll is None:
            self._poll = QTimer(self)
            self._poll.setInterval(700)
            self._poll.timeout.connect(self._sync_progress)
        self._poll.start()

    def _sync_progress(self):
        home = getattr(self.win, "home", None)
        if home is None:
            return
        done = True
        try:
            done = home.launch_btn.isEnabled()
        except Exception:
            pass
        if done:
            self._poll.stop()
            self.launch_tile.big.setText("启动游戏")


class MinimalPage(QWidget):
    """极简窗口的壳：顶栏 + 四个内部页面。"""

    def __init__(self, win, host=None):
        super().__init__(host or win)
        self.win = win
        self.host = host or win
        self.setObjectName("MinRoot")
        self.setStyleSheet(
            "#MinRoot{background:%s;}"
            "#MinCard{background:#FFFFFF; border:1px solid #F0DCE4; border-radius:16px;}"
            % _theme.PRIMARY_SOFT)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---------- 顶部导航条
        nav = MinNav(self.host)
        nav.setObjectName("MinNav")
        nav.setFixedHeight(48)
        nl = QHBoxLayout(nav)
        nl.setContentsMargins(20, 0, 12, 0)
        nl.setSpacing(6)
        brand = QLabel("JiaMC")
        brand.setFixedHeight(26)
        brand.setStyleSheet("color:#1F2937; font-size:17px; font-weight:800;"
                            "letter-spacing:0.5px; background:transparent;")
        nl.addWidget(brand)
        nl.addSpacing(20)

        self.nav_btns = {}
        for text, icon, index in NAV:
            b = QPushButton("  " + text)
            b.setObjectName("MinTab")
            b.setCursor(Qt.PointingHandCursor)
            b.setIcon(make_icon(icon, "#6B7280", 15))
            b.setStyleSheet(NAV_QSS)
            b.clicked.connect(lambda _=False, i=index: self.show_page(i))
            nl.addWidget(b)
            self.nav_btns[text] = b
        nl.addStretch(1)
        for text, slot in (("－", lambda: self.host.showMinimized()),
                           ("□", self._toggle_max), ("✕", lambda: self.host.close())):
            b = QPushButton(text)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedSize(38, 30)
            b.setStyleSheet(
                "QPushButton{background:transparent; color:#6B7280; border:none;"
                "font-size:14px;}"
                "QPushButton:hover{background:rgba(233,85,138,0.10); color:%s;"
                " border-radius:8px;}" % _theme.PRIMARY_DARK)
            b.clicked.connect(slot)
            nl.addWidget(b)
        root.addWidget(nav)

        # ---------- 页面
        self.stack = QStackedWidget()
        self.stack.setStyleSheet(page_qss())
        self.home_page = MinHome(win, self.host)
        self.download_page = MinDownloadPage(win)
        self.settings_page = MinSettingsPage(win)
        self.tools_page = MinToolsPage(win)
        for w in (self.home_page, self.download_page, self.settings_page, self.tools_page):
            self.stack.addWidget(w)
        root.addWidget(self.stack, 1)

        self.index = 0
        self.home_page.refresh()
        self.show_page(0)

    # ---------- 兼容旧引用
    @property
    def name_lb(self):
        return self.home_page.name_lb

    @property
    def verify_lb(self):
        return self.home_page.verify_lb

    @property
    def launch_tile(self):
        return self.home_page.launch_tile

    @property
    def versions(self):
        return self.home_page.versions

    def refresh(self):
        self.apply_theme()
        self.home_page.refresh()

    def apply_theme(self):
        """主题切换后重新上色：标签底色、导航高亮、内页按钮。"""
        try:
            self.stack.setStyleSheet(page_qss())
            for pg in (self.home_page, self.download_page, self.settings_page,
                       self.tools_page):
                if hasattr(pg, "apply_theme"):
                    pg.apply_theme()
                pg.update()
        except Exception:
            pass

    def show_page(self, index):
        self.index = index
        self.stack.setCurrentIndex(index)
        for i, text in enumerate([n[0] for n in NAV]):
            b = self.nav_btns.get(text)
            if b is None:
                continue
            b.setObjectName("MinTabOn" if i == index else "MinTab")
            b.style().unpolish(b)
            b.style().polish(b)
        page = self.stack.currentWidget()
        if index == 0:
            self.home_page.refresh()
        elif hasattr(page, "on_show"):
            page.on_show()
        try:
            self.win._place_dots_on(self.host)
        except Exception:
            pass

    def _toggle_max(self):
        if self.host.isMaximized():
            self.host.showNormal()
        else:
            self.host.showMaximized()


class MinimalWindow(QWidget):
    """极简模式独立窗口：无边框、整窗浅色，主窗口这时被隐藏。"""

    def __init__(self, app_win):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint)
        self.app_win = app_win
        self.setObjectName("MinRoot")
        self.setWindowTitle("JiaMCL")
        self.setMinimumSize(820, 480)
        self.setStyleSheet("#MinRoot{background:%s;}" % _theme.PRIMARY_SOFT)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.page = MinimalPage(app_win, host=self)
        lay.addWidget(self.page)

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        try:
            self.app_win._place_dots_on(self)
        except Exception:
            pass

    def closeEvent(self, event):  # noqa: N802
        # 极简窗的 ✕ 等于退出启动器
        event.accept()
        try:
            self.app_win.close()
        except Exception:
            pass
