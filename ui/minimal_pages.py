"""极简窗口自带的三个页面：下载 / 设置 / 工具。

界面对齐 PCL2：左侧分类栏 + 白色圆角卡片；这三个页面完全活在极简窗口里，
不引用主界面任何控件。功能仍然走 core 里同一套安装 / 模组 / 配置接口。
"""
import json
import os
import re
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFrame,
                               QHBoxLayout, QLabel, QProgressBar, QPushButton,
                               QScrollArea, QSlider, QVBoxLayout, QWidget)

from core import install, meta
from core import mods as mods_api
from core.config import cfg

from . import theme as _theme
from .theme import PRIMARY, make_icon
from .workers import log_to, progress_to, run_job

# 极简窗口统一浅色样式（按当前主题色生成，主题切换后重新生成）
_QSS_TMPL = """
#MinCard{background:#FFFFFF; border:1px solid #F0DCE4; border-radius:16px;}
#MinTitle{color:#1F2937; font-size:15px; font-weight:800;}
#MinDesc{color:#8B95A3; font-size:12px;}
#MinRow{background:transparent; border-bottom:1px solid #F4E6EC;}
#MinRowName{color:#1F2937; font-size:14px; font-weight:700;}
#MinRowMeta{color:#8B95A3; font-size:11.5px;}
#MinTag{color:#8B95A3; font-size:11px;}
#MinAction{background:#FFFFFF; color:#4B5563; border:1px solid #E9EDF3;
    border-radius:11px; padding:0 14px; font-size:12.5px; font-weight:600;}
#MinAction:hover{background:%s; border-color:#F0C9D8; color:%s;}
#MinAction:disabled{color:#B6BEC9; border-color:#EEF1F5;}
#MinGo{background:%s; color:#FFFFFF; border:none; border-radius:11px;
    padding:0 16px; font-size:12.5px; font-weight:700;}
#MinGo:hover{background:%s;}
#MinGo:disabled{background:#F3D3DE; color:#FFFFFF;}
#MinChip{background:#F6F7F9; color:#6B7280; border:1px solid #E9EDF3;
    border-radius:10px; padding:0 14px; font-size:12.5px; font-weight:600;}
#MinChip:hover{background:%s; color:%s;}
#MinChip:checked{background:%s; color:#FFFFFF; border:1px solid %s;}
#MinSideItem{background:transparent; color:#5B6472; border:none; border-radius:11px;
    padding:9px 14px; font-size:13px; font-weight:600; text-align:left;}
#MinSideItem:hover{background:%s; color:#1F2937;}
#MinSideItem:checked{background:%s; color:%s;}
"""


def page_qss() -> str:
    """按当前主题色生成极简页样式（必须动态读，主题切换后才不会还是旧色）。"""
    from . import theme as _t
    soft, primary, dark = _t.PRIMARY_SOFT, _t.PRIMARY, _t.PRIMARY_DARK
    return _QSS_TMPL % (
        soft, dark,                       # MinAction hover
        primary, dark,                    # MinGo
        soft, dark, primary, primary,     # MinChip
        soft, soft, dark,                 # MinSideItem
    )


PAGE_QSS = page_qss()


def _card(title, desc=""):
    """返回 (卡片, 卡片内竖向布局)。"""
    c = QWidget()
    c.setObjectName("MinCard")
    lay = QVBoxLayout(c)
    lay.setContentsMargins(20, 16, 20, 16)
    lay.setSpacing(10)
    t = QLabel(title)
    t.setStyleSheet("color:#1F2937; font-size:14px; font-weight:800;")
    lay.addWidget(t)
    if desc:
        d = QLabel(desc)
        d.setWordWrap(True)
        d.setObjectName("MinRowMeta")
        lay.addWidget(d)
    return c, lay


def _page_head(title, desc):
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(4)
    t = QLabel(title)
    t.setObjectName("MinTitle")
    lay.addWidget(t)
    d = QLabel(desc)
    d.setObjectName("MinDesc")
    lay.addWidget(d)
    return box


def _sidebar(items, active=0):
    """左侧分类栏：items=[(icon, label)]，返回 (栏, 按钮列表)。"""
    bar = QWidget()
    bar.setFixedWidth(150)
    v = QVBoxLayout(bar)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(4)
    btns = []
    for i, (icon, label) in enumerate(items):
        b = QPushButton(("  " if icon else "") + label)
        b.setObjectName("MinSideItem")
        b.setCheckable(True)
        b.setChecked(i == active)
        b.setCursor(Qt.PointingHandCursor)
        if icon:
            b.setIcon(make_icon(icon, "#5B6472", 16))
        btns.append(b)
        v.addWidget(b)
    v.addStretch(1)
    return bar, btns


class _PageBase(QWidget):
    """统一的浅色页骨架：侧边栏 + 内容滚动区。"""

    def __init__(self, app_win, title, desc, sidebar=None):
        super().__init__()
        self.win = app_win
        self.setObjectName("MinPage")
        root = QHBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(18)
        if sidebar is not None:
            root.addWidget(sidebar)
        self.body = QVBoxLayout()
        self.body.setSpacing(14)
        self.body.addWidget(_page_head(title, desc))
        root.addLayout(self.body, 1)

    def on_show(self):
        pass


# ------------------------------------------------------------------ 下载
class MinDownloadPage(_PageBase):
    FILTERS = [("release", "正式版"), ("snapshot", "快照"), ("old_beta", "远古 / 测试")]
    CATS = [("folder", "原版游戏"), ("mods", "Mod"), ("pack", "整合包"),
            ("globe", "数据包"), ("search", "资源包"), ("java", "光影包")]

    def __init__(self, app_win):
        bar, self.cat_btns = _sidebar(self.CATS, active=0)
        super().__init__(app_win, "下载", "官方版本清单，装好就能在启动页直接开。", bar)
        self._all = []
        self._filter = "release"
        self._busy = False

        tools = QHBoxLayout()
        tools.setSpacing(8)
        self.chips = {}
        for key, text in self.FILTERS:
            b = QPushButton(text)
            b.setObjectName("MinChip")
            b.setCheckable(True)
            b.setFixedHeight(30)
            b.clicked.connect(lambda _=False, k=key: self._set_filter(k))
            tools.addWidget(b)
            self.chips[key] = b
        tools.addStretch(1)
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.setObjectName("MinAction")
        self.refresh_btn.setFixedHeight(30)
        self.refresh_btn.clicked.connect(self.load)
        tools.addWidget(self.refresh_btn)
        self.body.addLayout(tools)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setStyleSheet("QScrollArea{background:transparent;}"
                                  "QScrollBar:vertical{width:8px; background:transparent;}"
                                  "QScrollBar::handle:vertical{background:#DCE1E9;"
                                  " border-radius:4px; min-height:30px;}")
        holder = QWidget()
        holder.setStyleSheet("background:transparent;")
        self.list_lay = QVBoxLayout(holder)
        self.list_lay.setContentsMargins(0, 0, 8, 0)
        self.list_lay.setSpacing(10)
        self.list_lay.addStretch(1)
        self.scroll.setWidget(holder)
        self.body.addWidget(self.scroll, 1)

        foot = QHBoxLayout()
        foot.setSpacing(12)
        self.prog = QProgressBar()
        self.prog.setFixedHeight(8)
        self.prog.setTextVisible(False)
        self._paint_prog()
        self.prog.hide()
        foot.addWidget(self.prog, 1)
        self.state = QLabel("")
        self.state.setObjectName("MinRowMeta")
        foot.addWidget(self.state)
        self.body.addLayout(foot)

        self._set_filter("release")

    def _paint_prog(self):
        self.prog.setStyleSheet(
            "QProgressBar{background:#EEF1F5; border:none; border-radius:4px;}"
            "QProgressBar::chunk{background:%s; border-radius:4px;}" % PRIMARY)

    def apply_theme(self):
        self._paint_prog()

    def _set_filter(self, key):
        self._filter = key
        for k, b in self.chips.items():
            b.setChecked(k == key)
        self._rebuild()

    def load(self):
        if self._busy:
            return
        self.state.setText("读取版本清单…")
        job = run_job(lambda sig: meta.fetch_manifest(True))
        job.signals.done.connect(self._on_list)
        job.signals.error.connect(lambda e: self.state.setText("清单读取失败：%s" % e))

    def _on_list(self, data):
        self._all = list((data or {}).get("versions") or [])
        self.state.setText("共 %d 个版本" % len(self._all))
        self._rebuild()

    def _rebuild(self):
        while self.list_lay.count() > 1:
            item = self.list_lay.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        rows = [v for v in self._all if self._type_ok(v)]
        for v in rows[:120]:
            self.list_lay.insertWidget(self.list_lay.count() - 1, self._row(v))
        if not rows:
            lb = QLabel("这里还没有数据，点右上角「刷新」。")
            lb.setObjectName("MinRowMeta")
            self.list_lay.insertWidget(0, lb)

    def _type_ok(self, v):
        t = str(v.get("type") or "")
        if self._filter == "release":
            return t == "release"
        if self._filter == "snapshot":
            return t == "snapshot"
        return t not in ("release", "snapshot")

    def _row(self, v):
        vid = str(v.get("id") or "")
        row = QWidget()
        row.setObjectName("MinCard")
        h = QHBoxLayout(row)
        h.setContentsMargins(16, 12, 16, 12)
        h.setSpacing(12)

        name = QLabel(vid)
        name.setObjectName("MinRowName")
        name.setMinimumWidth(150)
        h.addWidget(name)

        tag = QLabel("已安装" if install.is_installed(vid) else str(v.get("type") or ""))
        tag.setObjectName("MinTag")
        h.addWidget(tag)

        date = QLabel(str(v.get("releaseTime") or "")[:10])
        date.setObjectName("MinRowMeta")
        h.addWidget(date)
        h.addStretch(1)

        b = QPushButton("安装" if not install.is_installed(vid) else "重装")
        b.setObjectName("MinGo")
        b.setFixedHeight(32)
        b.setFixedWidth(76)
        b.clicked.connect(lambda _=False, i=vid, r=v: self._install(i, r))
        h.addWidget(b)
        return row

    def _install(self, vid, v):
        if self._busy:
            self.state.setText("正在装 %s，等它跑完…" % self._busy_name)
            return
        self._busy = True
        self._busy_name = vid
        self.prog.show()
        self.prog.setValue(0)
        self.state.setText("准备安装 %s…" % vid)

        def work(sig):
            return install.install_version(vid, on_progress=progress_to(sig),
                                           on_log=log_to(sig), use_mirror=bool(cfg.get("use_mirror")),
                                           vj=dict(v))

        job = run_job(work)
        job.signals.progress.connect(lambda p, t: (self.prog.setValue(p),
                                                   self.state.setText(t or "安装中…")))
        job.signals.log.connect(lambda m: self.state.setText(str(m)[:44]))
        job.signals.done.connect(self._install_done)
        job.signals.error.connect(self._install_err)

    def _install_done(self, *_a):
        self._busy = False
        self.prog.setValue(100)
        self.state.setText("装好了：去启动页选它")
        self.refresh_btn.setEnabled(True)
        self._rebuild()

    def _install_err(self, err):
        self._busy = False
        self.prog.hide()
        self.state.setText("安装失败：%s" % str(err)[:60])

    def on_show(self):
        if not self._all:
            self.load()
        else:
            self._rebuild()


# ------------------------------------------------------------------ 设置
class MinSettingsPage(_PageBase):
    CATS = [("play", "启动"), ("user", "个性化"), ("mods", "其他")]

    def __init__(self, app_win):
        bar, self.cat_btns = _sidebar(self.CATS, active=0)
        super().__init__(app_win, "设置", "只改运行需要的那几项，改完立刻写进配置。", bar)
        self.body.setSpacing(12)

        # 内存
        c1, l1 = _card("游戏内存", "分给 Java 的最大堆内存，4～8 GB 对多数整合包够用。")
        row = QHBoxLayout()
        self.mem = QSlider(Qt.Horizontal)
        self.mem.setRange(1024, 16384)
        self.mem.setSingleStep(256)
        self.mem.setValue(int(cfg.get("memory_mb") or 4096))
        self._paint_mem()
        self.mem.valueChanged.connect(self._mem_changed)
        row.addWidget(self.mem, 1)
        self.mem_lb = QLabel(self._gb_text(self.mem.value()))
        self._paint_mem_lb()
        self.mem_lb.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        row.addWidget(self.mem_lb)
        l1.addLayout(row)
        self.body.addWidget(c1)

        # 游戏目录
        c2, l2 = _card("游戏目录", "启动器会读写这个目录里的 versions / mods。")
        r2 = QHBoxLayout()
        self.dir_lb = QLabel(str(cfg.get("game_dir") or ""))
        self.dir_lb.setObjectName("MinRowMeta")
        self.dir_lb.setWordWrap(True)
        r2.addWidget(self.dir_lb, 1)
        bdir = QPushButton("更改")
        bdir.setObjectName("MinAction")
        bdir.setFixedHeight(32)
        bdir.clicked.connect(self._pick_dir)
        r2.addWidget(bdir)
        l2.addLayout(r2)
        self.body.addWidget(c2)

        # 音乐
        c3, l3 = _card("本地音乐", "开启后极简窗口右下角会出现圆形播放按钮。")
        self.music_cb = QCheckBox("启用播放器")
        self.music_cb.setChecked(bool(cfg.get("music_enabled")))
        self.music_cb.setStyleSheet(
            "QCheckBox{color:#1F2937; font-size:12.5px;}"
            "QCheckBox::indicator{width:16px; height:16px; border-radius:8px;"
            " border:1px solid #D5DBE5; background:#FFFFFF;}"
            "QCheckBox::indicator:checked{background:%s; border-color:%s;}" % (PRIMARY, PRIMARY))
        self.music_cb.toggled.connect(self._toggle_music)
        l3.addWidget(self.music_cb)
        self.body.addWidget(c3)

        # 启动前内存优化
        c4, l4 = _card("启动前内存优化", "开游戏前清一次 Windows 待机 / 修改页缓存，把内存腾给游戏（需要管理员）。")
        self.mem_opt_cb = QCheckBox("启动游戏前进行内存优化")
        self.mem_opt_cb.setChecked(bool(cfg.get("memory_optimize")))
        self.mem_opt_cb.setStyleSheet(
            "QCheckBox{color:#1F2937; font-size:12.5px;}"
            "QCheckBox::indicator{width:16px; height:16px; border-radius:8px;"
            " border:1px solid #D5DBE5; background:#FFFFFF;}"
            "QCheckBox::indicator:checked{background:%s; border-color:%s;}" % (PRIMARY, PRIMARY))
        self.mem_opt_cb.toggled.connect(self._toggle_mem_opt)
        l4.addWidget(self.mem_opt_cb)
        self.body.addWidget(c4)

        self.body.addStretch(1)
        back = QPushButton("回到完整界面")
        back.setObjectName("MinAction")
        back.setFixedHeight(38)
        back.clicked.connect(lambda: self.win.set_minimal(False))
        self.body.addWidget(back)

    @staticmethod
    def _gb_text(mb):
        return "%.1f GB" % (mb / 1024.0)

    def _paint_mem(self):
        self.mem.setStyleSheet(
            "QSlider::groove:horizontal{height:6px; background:#EEF1F5; border-radius:3px;}"
            "QSlider::sub-page:horizontal{background:%s; border-radius:3px;}"
            "QSlider::handle:horizontal{width:15px; height:15px; margin:-5px 0;"
            " background:#FFFFFF; border:3px solid %s; border-radius:8px;}" % (PRIMARY, PRIMARY))

    def _paint_mem_lb(self):
        self.mem_lb.setStyleSheet("color:%s; font-size:13px; font-weight:700; min-width:64px;" % PRIMARY)

    def apply_theme(self):
        self._paint_mem()
        self._paint_mem_lb()

    def _mem_changed(self, v):
        self.mem_lb.setText(self._gb_text(v))
        cfg["memory_mb"] = int(v)
        cfg.save()

    def _pick_dir(self):
        d = QFileDialog.getExistingDirectory(self, "选择游戏目录", str(cfg.get("game_dir") or ""))
        if not d:
            return
        cfg["game_dir"] = d
        cfg.save()
        self.dir_lb.setText(d)

    def _toggle_music(self, on):
        cfg["music_enabled"] = bool(on)
        cfg.save()
        try:
            self.win.music_toggle(bool(on), cfg.get("music_dir") or "")
        except Exception:
            pass

    def _toggle_mem_opt(self, on):
        cfg["memory_optimize"] = bool(on)
        cfg.save()

    def on_show(self):
        self.mem.setValue(int(cfg.get("memory_mb") or 4096))
        self.mem_lb.setText(self._gb_text(self.mem.value()))
        self.dir_lb.setText(str(cfg.get("game_dir") or ""))
        self.music_cb.setChecked(bool(cfg.get("music_enabled")))
        self.mem_opt_cb.setChecked(bool(cfg.get("memory_optimize")))


# ------------------------------------------------------------------ 工具
class MinToolsPage(_PageBase):
    CATS = [("search", "帮助"), ("user", "关于与鸣谢"), ("pack", "百宝箱"),
            ("folder", "反馈"), ("ai", "新功能投票")]

    def __init__(self, app_win):
        bar, self.cat_btns = _sidebar(self.CATS, active=2)
        super().__init__(app_win, "工具", "联机、目录和日志，常用的一键就位。", bar)

        c0, l0 = _card("内存优化", "清 Windows 待机 / 修改页缓存，把内存腾给游戏，需要管理员授权。")
        r0 = QHBoxLayout()
        self.mem_btn = QPushButton("立即优化")
        self.mem_btn.setObjectName("MinGo")
        self.mem_btn.setFixedHeight(34)
        self.mem_btn.clicked.connect(self._optimize_memory)
        r0.addWidget(self.mem_btn)
        r0.addStretch(1)
        self.mem_state = QLabel("")
        self.mem_state.setObjectName("MinRowMeta")
        r0.addWidget(self.mem_state)
        l0.addLayout(r0)
        self.body.addWidget(c0)

        c1, l1 = _card("e4mc 联机", "给已经装好加载器的版本塞一个 e4mc，进游戏就是联机大厅。")
        r = QHBoxLayout()
        self.ver_box = QComboBox()
        self.ver_box.setMinimumHeight(34)
        self._paint_ver_box()
        r.addWidget(self.ver_box, 1)
        self.e4_btn = QPushButton("下载并安装")
        self.e4_btn.setObjectName("MinGo")
        self.e4_btn.setFixedHeight(34)
        self.e4_btn.clicked.connect(self._install_e4)
        r.addWidget(self.e4_btn)
        l1.addLayout(r)
        self.e4_state = QLabel("选一个带 Fabric / Forge / NeoForge 的版本。")
        self.e4_state.setObjectName("MinRowMeta")
        self.e4_state.setWordWrap(True)
        l1.addWidget(self.e4_state)
        self.ver_box.currentIndexChanged.connect(lambda _i: self._sync_btn())
        self.body.addWidget(c1)

        c2, l2 = _card("快捷入口", "")
        for text, fn in (("打开游戏目录", self._open_game_dir),
                         ("打开 mods 目录", self._open_mods),
                         ("打开启动器配置目录", self._open_cfg),
                         ("检查更新", self.win.check_update)):
            b = QPushButton(text)
            b.setObjectName("MinAction")
            b.setFixedHeight(36)
            b.clicked.connect(lambda _=False, f=fn: self._safe(f))
            l2.addWidget(b)
        self.body.addWidget(c2)

        self.body.addStretch(1)
        self.versions = []
        self._fill_versions()

    @staticmethod
    def _safe(fn):
        try:
            fn()
        except Exception:
            pass

    def _paint_ver_box(self):
        self.ver_box.setStyleSheet(
            "QComboBox{background:#FFFFFF; color:#1F2937; border:1px solid #E9EDF3;"
            " border-radius:11px; padding:0 10px; font-size:12.5px;}"
            "QComboBox::drop-down{border:none;}"
            "QComboBox QAbstractItemView{background:#FFFFFF; color:#1F2937;"
            " border:1px solid #E9EDF3; selection-background-color:%s;}" % PRIMARY)

    def apply_theme(self):
        self._paint_ver_box()

    # ---------- 内存优化
    def _optimize_memory(self):
        self.mem_btn.setEnabled(False)
        self.mem_state.setText("正在请求管理员权限…")

        def work(sig):
            from core import memory as _mem
            return _mem.optimize_memory(relaunch=True)

        job = run_job(work)
        job.signals.done.connect(
            lambda mb: (self.mem_state.setText(f"已释放约 {int(mb)} MB 系统缓存"),
                        self.mem_btn.setEnabled(True)))
        job.signals.error.connect(
            lambda e: (self.mem_state.setText(f"优化失败：{e}"),
                       self.mem_btn.setEnabled(True)))

    # ---------- 目录
    def _open_mods(self):
        from core import launch as launch_api
        vid = str(cfg.get("last_version") or "")
        try:
            d = launch_api.resolve_game_dir(vid) / "mods"
        except Exception:
            d = Path(str(cfg.get("game_dir") or "")) / "mods"
        d.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(d)))

    def _open_game_dir(self):
        from core import launch as launch_api
        vid = str(cfg.get("last_version") or "")
        try:
            d = launch_api.resolve_game_dir(vid)
        except Exception:
            d = Path(str(cfg.get("game_dir") or ""))
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(d)))

    def _open_cfg(self):
        from core.config import CONFIG_FILE
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(CONFIG_FILE).parent)))

    # ---------- 版本扫描
    def _fill_versions(self):
        self.ver_box.clear()
        self.versions = self._scan_versions()
        last = str(cfg.get("last_version") or "")
        if last:
            self.versions.sort(key=lambda v: 0 if v["name"] == last else 1)
        for v in self.versions:
            text = "%s ｜ %s" % (v["name"], v["mc"] or "未知版本")
            if v["loader"]:
                text += " ｜ " + v["loader"]
            self.ver_box.addItem(text, v)
        if not self.versions:
            self.ver_box.addItem("游戏目录里还没扫到版本", None)
        self._sync_btn()

    def _sync_btn(self):
        v = self.ver_box.currentData()
        ok = bool(v and v.get("mc") and v.get("loader") in ("fabric", "forge", "neoforge", "quilt"))
        self.e4_btn.setEnabled(ok)
        if not v:
            self.e4_state.setText("游戏目录里没扫到版本：先去设置里选对文件夹。")
        elif not v.get("loader"):
            self.e4_state.setText("「%s」是原版，e4mc 需要加载器。" % v["name"])
        elif v.get("loader") not in ("fabric", "forge", "neoforge", "quilt"):
            self.e4_state.setText("这个版本认不出加载器。")
        elif not v.get("mc"):
            self.e4_state.setText("这个版本的 json 里认不出游戏版本号。")
        else:
            self.e4_state.setText("会装到 %s/mods" % v["name"])

    @staticmethod
    def _loader_key(raw):
        s = str(raw or "").lower()
        for k in ("neoforge", "neo", "quilt", "fabric", "forge"):
            if k in s:
                return "neoforge" if k in ("neoforge", "neo") else k
        return ""

    def _scan_versions(self):
        base = Path(str(cfg.get("game_dir") or "")) / "versions"
        out = []
        if not base.exists():
            return out
        for d in sorted(base.iterdir(), key=lambda p: p.name.lower()):
            if not d.is_dir():
                continue
            jf = d / (d.name + ".json")
            if not jf.exists():
                js = list(d.glob("*.json"))
                if not js:
                    continue
                jf = js[0]
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
            except Exception:
                continue
            loader = self._loader_key(d.name)
            ids = " ".join(str((lib or {}).get("name") or "")
                           for lib in (data.get("libraries") or [])[:60])
            if not loader:
                loader = self._loader_key(ids)
            if not loader:
                loader = self._loader_key(" ".join(str(data.get(k) or "")
                                                   for k in ("mainClass", "id", "inheritsFrom")))
            mc = ""
            for c in (data.get("inheritsFrom"), data.get("clientVersion"),
                      data.get("jar"), data.get("id"), d.name):
                m = re.search(r"(\d+\.\d+(?:\.\d+)?)", str(c or ""))
                if m:
                    mc = m.group(1)
                    break
            out.append({"name": d.name, "dir": str(d), "mc": mc, "loader": loader})
        return out

    def _install_e4(self):
        v = self.ver_box.currentData()
        if not v:
            return
        self.e4_btn.setEnabled(False)
        self.e4_state.setText("正在下载 e4mc…")
        base = Path(v["dir"])
        mc, loader = v["mc"], v["loader"]

        def work(sig):
            return mods_api.install_mod("e4mc", mc, loader,
                                        mods_dir=base / "mods",
                                        on_log=log_to(sig))

        job = run_job(work)
        job.signals.log.connect(lambda m: self.e4_state.setText(str(m)[-60:]))
        job.signals.done.connect(lambda p: (self.e4_state.setText("已装好：%s" % Path(str(p)).name),
                                           self.e4_btn.setEnabled(True)))
        job.signals.error.connect(lambda e: (self.e4_state.setText("失败：%s" % str(e)[:70]),
                                             self.e4_btn.setEnabled(True)))

    def on_show(self):
        self._fill_versions()
