"""版本下载详情页：点版本名打开，选 Mod 加载器与下载位置。"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QFileDialog, QHBoxLayout, QProgressBar,
                               QPushButton, QVBoxLayout)

from core import install
from core.config import cfg

from .theme import CARD, Badge, Card, HLine, icon_button, label, make_icon
from .workers import log_to, progress_to

LOADERS = [("vanilla", "原版"), ("fabric", "Fabric"), ("quilt", "Quilt"),
           ("forge", "Forge"), ("neoforge", "NeoForge"),
           ("optifine", "OptiFine")]


class VersionDownloadDialog(QDialog):
    """一个版本单独的下载页：版本名 / 加载器 / 下载位置 / 进度。"""

    def __init__(self, win, version, refresh=None, default_loader="vanilla"):
        super().__init__(win)
        self.win = win
        self.version = version
        self.refresh = refresh
        self.loader = default_loader
        self.target = str(cfg.get("game_dir") or "")
        self.busy = False
        self.setWindowTitle("下载 " + version.get("id", ""))
        self.setFixedWidth(560)
        # 显式铺浅色底：Windows 深色模式下系统弹窗底色是暗色，
        # 不铺底色会导致深色文字压在暗底上看不清
        self.setObjectName("VersionDlg")
        self.setStyleSheet(win.styleSheet()
                            + f" QDialog#VersionDlg{{background:{CARD};}}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(14)

        head = QHBoxLayout()
        head.setSpacing(8)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.title = label("下载 " + version.get("id", ""), "H1")
        title_box.addWidget(self.title)
        sub = label(f"发布于 {(version.get('releaseTime') or '')[:10]}", "MutedSm")
        title_box.addWidget(sub)
        head.addLayout(title_box)
        head.addStretch(1)
        kind = version.get("type")
        if kind == "release":
            head.addWidget(Badge("正式版", "pink"))
        elif kind == "snapshot":
            head.addWidget(Badge("快照", "gray"))
        else:
            head.addWidget(Badge("远古", "gray"))
        lay.addLayout(head)

        # 加载器
        lay.addWidget(label("Mod 加载器", "H3"))
        seg = Card(soft=True, shadow=False, radius=14)
        seg.setFixedHeight(44)
        sl = QHBoxLayout(seg)
        sl.setContentsMargins(4, 4, 4, 4)
        sl.setSpacing(4)
        self.loader_buttons = {}
        for key, text in LOADERS:
            b = QPushButton(text)
            b.setObjectName("Tab")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.set_loader(k))
            sl.addWidget(b)
            self.loader_buttons[key] = b
        sl.addStretch(1)
        self.loader_buttons[self.loader].setChecked(True)
        lay.addWidget(seg)
        self.loader_tip = label("原版只装本体，不加载任何 Mod", "MutedSm")
        lay.addWidget(self.loader_tip)

        # 下载位置
        lay.addWidget(label("下载位置", "H3"))
        path_card = Card(soft=True, shadow=False, radius=14)
        pl = QHBoxLayout(path_card)
        pl.setContentsMargins(14, 10, 10, 10)
        pl.setSpacing(8)
        self.path_label = label(self.target or "未选择", "MutedSm")
        self.path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        pl.addWidget(self.path_label, 1)
        self.pick_btn = icon_button("folder", "#2B3440", 15, "选择文件夹", "Ghost")
        self.pick_btn.clicked.connect(self.pick_dir)
        pl.addWidget(self.pick_btn)
        lay.addWidget(path_card)
        lay.addWidget(label("选别的文件夹会同时切换启动器的默认游戏目录", "MutedSm"))

        # 进度
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setFixedHeight(10)
        self.bar.hide()
        lay.addWidget(self.bar)
        self.status = label("", "MutedSm")
        lay.addWidget(self.status)

        lay.addWidget(HLine())
        row = QHBoxLayout()
        row.addStretch(1)
        self.cancel = QPushButton("关闭")
        self.cancel.setObjectName("Ghost")
        self.cancel.setCursor(Qt.PointingHandCursor)
        self.cancel.clicked.connect(self._close)
        row.addWidget(self.cancel)
        self.go = QPushButton("开始安装")
        self.go.setObjectName("Primary")
        self.go.setCursor(Qt.PointingHandCursor)
        self.go.setFixedWidth(120)
        self.go.clicked.connect(self.start)
        row.addWidget(self.go)
        lay.addLayout(row)

    # ------------------------------------------------------------- 交互
    def set_loader(self, key):
        self.loader = key
        for k, b in self.loader_buttons.items():
            b.setChecked(k == key)
        tips = {
            "vanilla": "原版只装本体，不加载任何 Mod",
            "fabric": "Fabric：轻量，多数整合包和优化 Mod 用它",
            "quilt": "Quilt：Fabric 生态的分支，部分 Mod 兼容性更好",
            "forge": "Forge：老整合包主流，安装器自动装好",
            "neoforge": "NeoForge：1.20.2 以后的新分支，低版本不支持",
            "optifine": "OptiFine：画质优化/光影，不装 Mod；高版本多配 Fabric",
        }
        self.loader_tip.setText(tips.get(key, ""))

    def pick_dir(self):
        if self.busy:
            return
        start = self.target if self.target else ""
        path = QFileDialog.getExistingDirectory(self, "选择下载位置", start)
        if not path:
            return
        self.target = path
        self.path_label.setText(path)
        try:
            cfg["game_dir"] = path
            cfg.save()
            self.win.refresh_all()
        except Exception:
            pass

    def _close(self):
        if self.busy:
            return
        self.reject()

    def start(self):
        if self.busy or not self.target:
            return
        self.busy = True
        self.go.setEnabled(False)
        self.go.setText("安装中…")
        self.pick_btn.setEnabled(False)
        for b in self.loader_buttons.values():
            b.setEnabled(False)
        vid = self.version.get("id")
        loader = self.loader
        target = self.target
        loader_label = dict(LOADERS).get(loader, loader)
        use_mirror = bool(cfg.get("use_mirror", True))
        win = self.win
        refresh = self.refresh

        def work(sig):
            log = log_to(sig)
            prog = progress_to(sig)
            return install.install_loader(vid, loader, target,
                                          on_progress=prog, on_log=log,
                                          use_mirror=use_mirror)

        def done(_res):
            try:
                win.home.refresh()
            except Exception:
                pass
            try:
                win.refresh_all()
            except Exception:
                pass
            if refresh:
                try:
                    refresh()
                except Exception:
                    pass

        title = f"安装 {vid}"
        if loader != "vanilla":
            title += f" · {loader_label}"
        try:
            win.downloads.start(title, work, kind="game",
                                subtitle=f"{loader_label} · {target}",
                                on_done=done)
        except Exception as exc:  # noqa: BLE001
            self.busy = False
            self.go.setEnabled(True)
            self.go.setText("开始安装")
            self.status.setText(str(exc))
            return
        # 下载管理页会自动打开；关闭这个选版本弹窗，让主窗口露出来
        self.accept()

    def _on_progress(self, pct, text=""):
        self.bar.setValue(int(pct))
        self.status.setText(f"{int(pct)}%  {text}".strip())

    def _done(self, res):
        self.busy = False
        self.bar.setValue(100)
        self.status.setText("安装完成：" + str((res or {}).get("id", "")))
        self.go.setText("已安装")
        self.cancel.setText("完成")
        try:
            self.win.home.refresh()
            self.win.refresh_all()
        except Exception:
            pass
        if self.refresh:
            try:
                self.refresh()
            except Exception:
                pass

    def _failed(self, msg):
        self.busy = False
        self.go.setEnabled(True)
        self.go.setText("重试")
        self.status.setText("[失败] " + (msg or "").splitlines()[0][:120])
        self.pick_btn.setEnabled(True)
        for b in self.loader_buttons.values():
            b.setEnabled(True)
        try:
            self.win.home.append_log("[安装失败] " + msg)
        except Exception:
            pass
