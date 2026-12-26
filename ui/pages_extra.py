"""附加页面：资源（模组/资源包/光影/数据包）、联机、皮肤与截图。"""
import os
import re
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QFileDialog, QGridLayout,
                               QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QScrollArea, QSizePolicy, QStackedWidget,
                               QVBoxLayout, QWidget)

from core import content as content_api
from core import netplay, relay, skins_lib
from core.config import cfg
from core.net import human_size

from .pages import ModsPage
from .motion import MotionStack
from .theme import (PRIMARY, PRIMARY_DARK, PRIMARY_SOFT, Avatar, Badge, Card,
                    HLine, icon_button, label, make_clickable_card, make_icon)
from .workers import log_to, progress_to, run_job


def _scroll_body(widget, spacing=12):
    """返回 (外层布局, 内容布局)，内容放滚动区里。"""
    outer = QVBoxLayout(widget)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QScrollArea.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    inner = QWidget()
    lay = QVBoxLayout(inner)
    lay.setContentsMargins(0, 0, 6, 0)
    lay.setSpacing(spacing)
    scroll.setWidget(inner)
    outer.addWidget(scroll)
    return outer, lay


class PackView(QWidget):
    """已安装列表 + 热门在线下载（同一页）。"""

    PTYPE = {"resourcepacks": "resourcepack", "shaderpacks": "shader",
             "datapacks": "datapack"}
    NOUN = {"resourcepacks": "资源包", "shaderpacks": "光影", "datapacks": "数据包"}

    def __init__(self, win, kind, on_open_detail=None):
        super().__init__()
        self.win = win
        self.kind = kind
        self.on_open_detail = on_open_detail
        noun = self.NOUN[kind]
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        bar = Card()
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(14, 10, 14, 10)
        bl.setSpacing(8)
        bl.addWidget(label("已安装", "H3"))
        self.count_badge = Badge("0", "gray")
        bl.addWidget(self.count_badge)
        bl.addStretch(1)
        install_btn = QPushButton("  安装本地文件")
        install_btn.setObjectName("Ghost")
        install_btn.setIcon(make_icon("folder", PRIMARY_DARK, 15))
        install_btn.setCursor(Qt.PointingHandCursor)
        install_btn.clicked.connect(self.install_file)
        bl.addWidget(install_btn)
        folder = icon_button("folder", PRIMARY_DARK, 16, "", "Ghost", "打开文件夹")
        folder.clicked.connect(lambda: content_api.open_folder(self.kind))
        bl.addWidget(folder)
        lay.addWidget(bar)

        self.notice = label("", "MutedSm")
        lay.addWidget(self.notice)

        self.installed = QScrollArea()
        self.installed.setWidgetResizable(True)
        self.installed.setFrameShape(QScrollArea.NoFrame)
        self.installed.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.installed.setMaximumHeight(232)
        inner = QWidget()
        self.list_box = QVBoxLayout(inner)
        self.list_box.setContentsMargins(0, 0, 6, 0)
        self.list_box.setSpacing(8)
        self.installed.setWidget(inner)
        lay.addWidget(self.installed)

        head = QHBoxLayout()
        head.setSpacing(8)
        head.addWidget(label(f"热门{noun}", "H2"))
        head.addWidget(label("来自 Modrinth，按下载量排序", "MutedSm"))
        head.addStretch(1)
        lay.addLayout(head)

        self.browser = ModsPage(win, self.PTYPE[kind], embedded=True,
                                on_installed=self.refresh,
                                on_open_detail=on_open_detail)
        lay.addWidget(self.browser, 1)

        self.refresh()

    # ---------------- 已安装 ----------------
    def refresh(self):
        while self.list_box.count():
            item = self.list_box.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

        items = content_api.list_items(self.kind)
        bad = [i for i in items if not i["compatible"]]
        self.count_badge.setText(str(len(items)))
        if self.kind == "shaderpacks":
            sup = content_api.shader_support()
            if sup["ok"]:
                self.notice.setText("已检测到 " + ("Iris" if sup["iris"] else "OptiFine") +
                                    "，光影可以正常加载。")
            else:
                self.notice.setText("当前实例没有 Iris 或 OptiFine，光影不会生效——先去「模组」装 Iris。")
        elif bad:
            self.notice.setText(f"其中 {len(bad)} 项格式号差距较大，可能显示异常。")
        else:
            self.notice.setText("安装后点「启用」生效，禁用会加 .disabled 后缀。" if items else
                                "还没有内容，从下面挑热门的一键装，或安装本地文件。")

        if not items:
            empty = Card(soft=True)
            ev = QVBoxLayout(empty)
            ev.setContentsMargins(16, 14, 16, 14)
            ev.addWidget(label("这里还没有安装任何东西", "MutedSm"))
            self.list_box.addWidget(empty)
            self.list_box.addStretch(1)
            return
        for it in items[:20]:
            self.list_box.addWidget(self._row(it))
        self.list_box.addStretch(1)

    def _row(self, it):
        card = Card()
        h = QHBoxLayout(card)
        h.setContentsMargins(14, 9, 14, 9)
        h.setSpacing(10)

        icon = QLabel()
        icon.setFixedSize(28, 28)
        icon.setPixmap(make_icon("pack", PRIMARY_DARK, 18).pixmap(18, 18))
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(f"background:{PRIMARY_SOFT}; border-radius:8px;")
        h.addWidget(icon)

        box = QVBoxLayout()
        box.setSpacing(1)
        name = it["name"]
        if len(name) > 38:
            name = name[:38] + "…"
        box.addWidget(label(name, "H3"))
        extra = human_size(it["size"]) if it["size"] else "文件夹"
        if self.kind == "resourcepacks" and it["format"]:
            extra += f" · 格式 {it['format']}"
        box.addWidget(label(extra, "MutedSm"))
        h.addLayout(box)
        h.addStretch(1)

        if not it["compatible"]:
            h.addWidget(Badge("可能不兼容", "gray"))
        h.addWidget(Badge("已启用" if it["enabled"] else "已禁用",
                          "pink" if it["enabled"] else "gray"))

        toggle = QPushButton("禁用" if it["enabled"] else "启用")
        toggle.setObjectName("Ghost")
        toggle.setFixedHeight(26)
        toggle.setCursor(Qt.PointingHandCursor)
        toggle.clicked.connect(lambda _=False, i=it: self._toggle(i))
        h.addWidget(toggle)

        rm = icon_button("close", "#8B95A3", 13, "", "Soft", "删除")
        rm.clicked.connect(lambda _=False, i=it: self._remove(i))
        h.addWidget(rm)
        return card

    def _toggle(self, it):
        try:
            content_api.set_enabled(self.kind, it["path"], not it["enabled"])
        except Exception as e:
            self.notice.setText(str(e))
        self.refresh()

    def _remove(self, it):
        content_api.remove(self.kind, it["path"])
        self.refresh()

    def install_file(self):
        hint = {"resourcepacks": "资源包 (*.zip)", "shaderpacks": "光影 (*.zip)",
                "datapacks": "数据包 (*.zip *.mcfunction)"}.get(self.kind, "全部文件 (*)")
        path, _ = QFileDialog.getOpenFileName(self, "选择文件", "", hint)
        if not path:
            return
        try:
            content_api.install(self.kind, path)
            self.notice.setText("已安装 " + os.path.basename(path))
        except Exception as e:
            self.notice.setText(f"安装失败：{e}")
        self.refresh()


class ModpackPage(QWidget):
    """整合包：名称/来源/版本/类型筛选 + 列表 + 一键建实例。"""

    SOURCES = [("", "全部"), ("modrinth", "Modrinth")]

    def __init__(self, win, embedded=True, on_open_detail=None):
        super().__init__()
        self.win = win
        self.rows = []
        self.on_open_detail = on_open_detail
        self._loaded_versions = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        # ---- 筛选区（照参考启动器的「搜索整合包」）----
        fcard = Card()
        fl = QGridLayout(fcard)
        fl.setContentsMargins(18, 16, 18, 16)
        fl.setHorizontalSpacing(12)
        fl.setVerticalSpacing(10)
        fl.addWidget(label("搜索整合包", "H3"), 0, 0, 1, 4)

        fl.addWidget(label("名称", "MutedSm"), 1, 0)
        self.search = QLineEdit()
        self.search.setPlaceholderText("可以留空，直接看热门")
        self.search.setMinimumHeight(32)
        self.search.returnPressed.connect(self.reload)
        fl.addWidget(self.search, 1, 1, 1, 2)

        fl.addWidget(label("来源", "MutedSm"), 1, 3)
        self.source_combo = QComboBox()
        for _k, _t in self.SOURCES:
            self.source_combo.addItem(_t, _k)
        self.source_combo.setMinimumHeight(32)
        self.source_combo.setFixedWidth(150)
        fl.addWidget(self.source_combo, 1, 4)

        fl.addWidget(label("版本", "MutedSm"), 2, 0)
        self.mc_combo = QComboBox()
        self.mc_combo.setMinimumHeight(32)
        self.mc_combo.addItem("全部（也可自行输入）", "")
        self.mc_combo.setEditable(True)
        self.mc_combo.setFixedWidth(230)
        self.mc_combo.lineEdit().setPlaceholderText("全部（也可自行输入）")
        fl.addWidget(self.mc_combo, 2, 1, 1, 2)

        fl.addWidget(label("类型", "MutedSm"), 2, 3)
        self.cat_combo = QComboBox()
        from core.modpacks import CATEGORIES
        for _k, _t in CATEGORIES:
            self.cat_combo.addItem(_t, _k)
        self.cat_combo.setMinimumHeight(32)
        self.cat_combo.setFixedWidth(150)
        fl.addWidget(self.cat_combo, 2, 4)

        btns = QHBoxLayout()
        btns.setSpacing(10)
        go = QPushButton("搜索")
        go.setObjectName("Primary")
        go.setCursor(Qt.PointingHandCursor)
        go.setMinimumHeight(34)
        go.clicked.connect(self.reload)
        btns.addWidget(go, 1)
        reset = QPushButton("重置条件")
        reset.setCursor(Qt.PointingHandCursor)
        reset.setMinimumHeight(34)
        reset.clicked.connect(self.reset_filters)
        btns.addWidget(reset, 1)
        local = QPushButton("安装已有整合包")
        local.setCursor(Qt.PointingHandCursor)
        local.setMinimumHeight(34)
        local.clicked.connect(self.install_local)
        btns.addWidget(local, 1)
        fl.addLayout(btns, 3, 0, 1, 5)

        self.status = label("正在加载热门整合包…", "MutedSm")
        fl.addWidget(self.status, 4, 0, 1, 5)
        lay.addWidget(fcard)

        # ---- 列表 ----
        card = Card()
        cv = QVBoxLayout(card)
        cv.setContentsMargins(6, 6, 6, 6)
        cv.setSpacing(0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.container = QWidget()
        self.list_lay = QVBoxLayout(self.container)
        self.list_lay.setContentsMargins(8, 8, 8, 8)
        self.list_lay.setSpacing(6)
        self.list_lay.addStretch(1)
        self.scroll.setWidget(self.container)
        cv.addWidget(self.scroll)
        lay.addWidget(card, 1)

        QTimer.singleShot(300, self._fill_versions)
        QTimer.singleShot(600, self.reload)

    # ---- 版本下拉 ----
    def _fill_versions(self):
        if not self.win.manifest:
            self.win.ensure_manifest(lambda _: self._fill_versions())
            return
        cur = self.mc_combo.currentText()
        releases = [v["id"] for v in self.win.manifest.get("versions", [])
                    if v.get("type") == "release"]
        self.mc_combo.blockSignals(True)
        self.mc_combo.clear()
        self.mc_combo.addItem("全部（也可自行输入）", "")
        for r in releases[:80]:
            self.mc_combo.addItem(r, r)
        if cur:
            idx = self.mc_combo.findText(cur)
            if idx >= 0:
                self.mc_combo.setCurrentIndex(idx)
            else:
                self.mc_combo.setEditText(cur)
        self.mc_combo.blockSignals(False)
        self._loaded_versions = True

    def _filters(self):
        query = self.search.text().strip()
        mc = self.mc_combo.currentText().strip()
        if mc == "全部（也可自行输入）":
            mc = ""
        cat = self.cat_combo.currentData() or ""
        return query, mc, cat

    def reset_filters(self):
        self.search.clear()
        self.mc_combo.setCurrentIndex(0)
        self.mc_combo.setEditText("")
        self.cat_combo.setCurrentIndex(0)
        self.source_combo.setCurrentIndex(0)
        self.reload()

    # ---- 搜索 ----
    def reload(self):
        query, mc, cat = self._filters()
        self.status.setText("正在搜索整合包…")
        self._clear()

        def work(sig):
            from core import modpacks
            return modpacks.search(query, mc, limit=30, sort="downloads", category=cat)

        job = run_job(work)
        job.signals.done.connect(self._on_results)
        job.signals.error.connect(lambda msg: self.status.setText(
            "加载失败：" + str(msg).splitlines()[0][:80]))

    def _clear(self):
        while self.list_lay.count() > 1:
            item = self.list_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.rows = []

    def _on_results(self, data):
        hits = data.get("hits", [])
        query, mc, cat = self._filters()
        tag = " · ".join(x for x in (mc, dict(
            [(k, t) for k, t in self._cat_items()]).get(cat, "")) if x)
        self.status.setText(
            f"找到 {data.get('total', len(hits))} 个整合包，显示前 {len(hits)} 个"
            + (f"（{tag}）" if tag else ""))
        if not hits:
            empty = label("没有找到整合包，换个条件再试", "Muted")
            empty.setAlignment(Qt.AlignCenter)
            empty.setMinimumHeight(200)
            self.list_lay.insertWidget(0, empty)
            return
        for i, hit in enumerate(hits):
            self.list_lay.insertWidget(i, self._row(hit))

    def _cat_items(self):
        from core.modpacks import CATEGORIES
        return CATEGORIES

    # ---- 单行 ----
    def _row(self, hit):
        w = Card(soft=True, shadow=False, radius=16)
        w.setFixedHeight(78)
        h = QHBoxLayout(w)
        h.setContentsMargins(12, 10, 14, 10)
        h.setSpacing(12)

        icon = QLabel()
        icon.setFixedSize(52, 52)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(f"background:{PRIMARY_SOFT}; border-radius:12px;"
                           f"color:{PRIMARY_DARK}; font-size:20px; font-weight:800;")
        icon.setText((hit.get("title") or "?")[:2].upper())
        h.addWidget(icon)

        mid = QVBoxLayout()
        mid.setSpacing(3)
        title = (hit.get("display_title") or hit.get("title") or "").strip() or "未命名"
        row1 = QHBoxLayout()
        row1.setSpacing(8)
        t_lbl = label(title[:40], "H3")
        t_lbl.setMaximumWidth(300)
        row1.addWidget(t_lbl)

        cats = [c for c in (hit.get("categories") or []) if c]
        loader = ""
        for c in cats:
            if c in ("fabric", "forge", "neoforge", "quilt"):
                loader = c.capitalize()
                break
        tags = [c for c in cats if c not in ("fabric", "forge", "neoforge", "quilt")][:2]
        for t in ([loader] if loader else []) + tags:
            row1.addWidget(Badge(t, "pink" if t == loader else "gray"))
        row1.addStretch(1)
        mid.addLayout(row1)

        desc = (hit.get("description") or "").strip().replace("\n", " ")
        if len(desc) > 78:
            desc = desc[:78].rstrip() + "…"
        d_lbl = label(desc or "（没有简介）", "MutedSm")
        d_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        mid.addWidget(d_lbl)

        meta = QHBoxLayout()
        meta.setSpacing(12)
        vers = [v for v in (hit.get("versions") or []) if v][:2]
        if vers:
            meta.addWidget(self._meta("◎ " + " / ".join(vers)))
        meta.addWidget(self._meta("⤓ " + self._fmt_downloads(hit.get("downloads", 0))))
        when = self._ago(hit.get("updated"))
        if when:
            meta.addWidget(self._meta("↑ " + when))
        meta.addWidget(self._meta("☍ " + (hit.get("source") or "Modrinth")))
        meta.addStretch(1)
        mid.addLayout(meta)
        h.addLayout(mid, 1)

        # 点击整行进入整合包详情页，在里面挑版本；不再在卡片上直接安装。
        make_clickable_card(w, lambda h=hit: self.open_detail(h))
        return w

    def open_detail(self, hit):
        _query, mc, _cat = self._filters()
        if self.on_open_detail is not None:
            self.on_open_detail(hit, "modpack", mc, "", self._after_detail)
            return
        from .detail_dialog import ProjectDetailDialog
        dlg = ProjectDetailDialog(self.win, hit, "modpack", mc, "",
                                  on_installed=self._after_detail)
        dlg.exec()

    def _after_detail(self):
        self.status.setText("整合包已安装，可在「实例」页查看")
        try:
            self.win.home.refresh()
        except Exception:
            pass
        try:
            self.win.instances.refresh()
        except Exception:
            pass

    @staticmethod
    def _meta(text):
        lb = label(text, "MutedSm")
        lb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        lb.setMinimumWidth(0)
        return lb

    @staticmethod
    def _fmt_downloads(n):
        try:
            n = int(n)
        except Exception:
            return "-"
        if n >= 100000000:
            return f"{n / 100000000:.1f} 亿"
        if n >= 10000:
            return f"{n / 10000:.0f} 万"
        return str(n)

    @staticmethod
    def _ago(stamp):
        if not stamp:
            return ""
        try:
            from datetime import datetime, timezone
            s = stamp.replace("Z", "+00:00")
            t = datetime.fromisoformat(s)
            if t.tzinfo is None:
                t = t.replace(tzinfo=timezone.utc)
            sec = (datetime.now(timezone.utc) - t).total_seconds()
        except Exception:
            return ""
        if sec < 3600:
            return f"{max(1, int(sec // 60))} 分钟前"
        if sec < 86400:
            return f"{int(sec // 3600)} 小时前"
        if sec < 86400 * 30:
            return f"{int(sec // 86400)} 天前"
        if sec < 86400 * 365:
            return f"{int(sec // (86400 * 30))} 个月前"
        return f"{int(sec // (86400 * 365))} 年前"

    # ---- 安装 ----
    def install(self, hit, btn):
        name = hit.get("display_title") or hit.get("title") or "整合包"
        btn.setEnabled(False)
        btn.setText("安装中")
        key = "modpack:" + str(hit.get("id"))

        def work(sig):
            from core import modpacks
            return modpacks.install(hit.get("id"), "",
                                    on_progress=progress_to(sig),
                                    on_log=log_to(sig))

        self.win.downloads.start(f"安装整合包 · {name}", work, kind="modpack",
                                 subtitle=str(hit.get("id") or ""),
                                 on_done=lambda inst: self._done(key, btn, inst),
                                 on_error=lambda msg: self._failed(key, btn, msg))

    def install_local(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择整合包文件", "", "Modrinth 整合包 (*.mrpack *.zip)")
        if not path:
            return
        name = os.path.basename(path)
        key = "modpack:local"

        def work(sig):
            from core import modpacks
            return modpacks.install_file(path, on_progress=progress_to(sig),
                                         on_log=log_to(sig))

        self.win.downloads.start(f"安装整合包 · {name}", work, kind="modpack",
                                 subtitle=path,
                                 on_done=lambda inst: self._done(key, None, inst),
                                 on_error=lambda msg: self._failed(key, None, msg))

    def _done(self, key, btn, inst):
        self.win.finish_progress(key, "整合包已就绪", seconds=4)
        if btn is not None:
            btn.setText("已安装")
            btn.setEnabled(False)
        self.status.setText("已建好实例：" + ((inst or {}).get("name") or ""))
        try:
            self.win.home.refresh()
        except Exception:
            pass

    def _failed(self, key, btn, msg):
        self.win.finish_progress(key, "安装失败：" + str(msg).splitlines()[0][:60], seconds=6)
        if btn is not None:
            btn.setText("重试")
            btn.setEnabled(True)
        self.status.setText("安装失败：" + str(msg).splitlines()[0][:80])


class ContentPage(QWidget):
    """资源中心：模组 / 整合包 / 资源包 / 光影 / 数据包（已装 + 热门下载）。"""

    TABS = [("mods", "模组"), ("modpacks", "整合包"), ("resourcepacks", "资源包"),
            ("shaderpacks", "光影"), ("datapacks", "数据包")]

    def __init__(self, win):
        super().__init__()
        self.win = win
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        head = QHBoxLayout()
        head.setSpacing(10)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(label("资源", "H1"))
        title_box.addWidget(label("模组、整合包、资源包、光影、数据包：点击卡片查看详情并选择版本", "Muted"))
        head.addLayout(title_box)
        head.addStretch(1)
        lay.addLayout(head)

        self.tabs_card = Card(shadow=False, radius=14, fill="#F3F5F8", border=None)
        tabs = self.tabs_card
        tabs.setFixedHeight(40)
        tl = QHBoxLayout(tabs)
        tl.setContentsMargins(4, 4, 4, 4)
        tl.setSpacing(4)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.tab_buttons = {}
        for idx, (key, text) in enumerate(self.TABS):
            b = QPushButton(text)
            b.setObjectName("Tab")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, i=idx: self.switch(i))
            tl.addWidget(b)
            self.group.addButton(b, idx)
            self.tab_buttons[key] = b
        tl.addStretch(1)

        # 二级（资源列表）→ 三级（资源详情）包在同一个会做转场的栈里
        self.stack = MotionStack()
        self.list_host = QWidget()
        list_lay = QVBoxLayout(self.list_host)
        list_lay.setContentsMargins(0, 0, 0, 0)
        list_lay.setSpacing(12)
        list_lay.addWidget(tabs)
        list_lay.addWidget(self.stack, 1)

        # 内嵌资源详情页：不弹独立窗口，返回按钮切回原来的分类列表
        self.detail_host = QWidget()
        self.detail_lay = QVBoxLayout(self.detail_host)
        self.detail_lay.setContentsMargins(0, 0, 0, 0)
        self.detail_lay.setSpacing(8)
        self.body_stack = MotionStack()
        self.body_stack.addWidget(self.list_host)
        self.body_stack.addWidget(self.detail_host)
        lay.addWidget(self.body_stack, 1)
        self._detail_view = None

        self.mods = ModsPage(win, "mod", embedded=True,
                             on_open_detail=self._open_detail)
        self.stack.addWidget(self.mods)
        self.modpacks = ModpackPage(win, on_open_detail=self._open_detail)
        self.stack.addWidget(self.modpacks)
        self.views = {}
        for kind in ("resourcepacks", "shaderpacks", "datapacks"):
            v = PackView(win, kind, on_open_detail=self._open_detail)
            self.views[kind] = v
            self.stack.addWidget(v)

        self.tab_buttons["mods"].setChecked(True)

    def _open_detail(self, hit, project_type, mc_version, loader, on_installed=None):
        self._clear_detail()
        from .detail_dialog import ProjectDetailDialog
        header = QWidget()
        hl = QHBoxLayout(header)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(0)
        back = QPushButton("  返回资源列表")
        back.setObjectName("Ghost")
        back.setIcon(make_icon("chevron_left", PRIMARY_DARK, 15))
        back.setCursor(Qt.PointingHandCursor)
        back.clicked.connect(self._close_detail)
        hl.addWidget(back)
        hl.addStretch(1)
        detail = ProjectDetailDialog(self.win, hit, project_type, mc_version, loader,
                                     on_installed=on_installed, embedded=True)
        detail.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._detail_view = detail
        self.detail_lay.addWidget(header)
        self.detail_lay.addWidget(detail, 1)
        detail.show()
        # 用 MotionStack 做淡入 + 上滑转场，而不是整页瞬间替换
        self.body_stack.setCurrentIndex(1)

    def _clear_detail(self):
        while self.detail_lay.count():
            item = self.detail_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._detail_view = None

    def _close_detail(self):
        if self.body_stack.currentIndex() == 1:
            self.body_stack.setCurrentIndex(0)
        # 详情页内容等转场结束后再清，避免旧页快照变成空白；若期间又打开了
        # 另一个详情则不清理新内容。
        QTimer.singleShot(320, lambda: self._clear_detail()
                          if self.body_stack.currentIndex() == 0 else None)
        self.refresh()

    def switch(self, index):
        if self.body_stack.currentIndex() == 1:
            self._close_detail()
        self.stack.setCurrentIndex(index)
        key = self.TABS[index][0]
        if key == "mods":
            if not self.mods._loaded_versions:
                self.mods._fill_versions()
        elif key == "modpacks":
            pass
        else:
            self.views[key].refresh()
        for i, (k, _t) in enumerate(self.TABS):
            self.tab_buttons[k].setChecked(i == index)

    def refresh(self):
        idx = self.stack.currentIndex()
        key = self.TABS[idx][0]
        if key == "mods":
            if not self.mods._loaded_versions:
                self.mods._fill_versions()
        elif key == "modpacks":
            pass
        else:
            self.views[key].refresh()


class OnlinePage(QWidget):
    """局域网联机辅助。"""

    def __init__(self, win):
        super().__init__()
        self.win = win
        _outer, lay = _scroll_body(self, 14)
        lay.addWidget(label("联机", "H1"))
        lay.addWidget(label("装个 e4mc 模组，开房后自动生成公网地址，不用开端口", "Muted"))

        # ---------- e4mc 一键安装
        e4 = Card()
        ev = QVBoxLayout(e4)
        ev.setContentsMargins(20, 18, 20, 18)
        ev.setSpacing(10)
        eh = QHBoxLayout()
        eh.addWidget(label("e4mc 一键联机", "H2"))
        eh.addWidget(Badge("免端口", "pink"))
        eh.addStretch(1)
        ev.addLayout(eh)
        desc = label("自动从 Modrinth 下载和所选版本「游戏版本 + 加载器」完全匹配的 e4mc，"
                     "装进这个版本目录下的 mods。进游戏按 Esc → 对局域网开放，聊天栏会出现一条 "
                     "xxx.e4mc.link 地址，发给朋友即可。", "MutedSm")
        desc.setWordWrap(True)
        ev.addWidget(desc)

        e4row = QHBoxLayout()
        e4row.setSpacing(10)
        self.e4_btn = QPushButton("  下载并安装")
        self.e4_btn.setObjectName("Primary")
        self.e4_btn.setIcon(make_icon("download", "#FFFFFF", 15))
        self.e4_btn.setCursor(Qt.PointingHandCursor)
        self.e4_btn.setMinimumHeight(36)
        self.e4_btn.clicked.connect(self.install_e4mc)
        e4row.addWidget(self.e4_btn)

        self.e4_ver = QComboBox()
        self.e4_ver.setMinimumHeight(36)
        self.e4_ver.setMinimumWidth(240)
        self.e4_ver.setToolTip("选游戏目录里的哪个 MC 版本，装进它的 mods")
        e4row.addWidget(self.e4_ver, 1)

        self.e4_mod_ver = QComboBox()
        self.e4_mod_ver.setMinimumHeight(36)
        self.e4_mod_ver.setMinimumWidth(300)
        self.e4_mod_ver.setToolTip("选具体哪个 e4mc 版本（按加载器分组，标出它支持的 MC 版本）")
        e4row.addWidget(self.e4_mod_ver, 1)

        self.e4_ver.currentIndexChanged.connect(self._on_e4_pick)
        ev.addLayout(e4row)

        self.e4_info = label("", "MutedSm")
        self.e4_info.setWordWrap(True)
        self.e4_info.setMinimumHeight(38)
        ev.addWidget(self.e4_info)

        self.e4_state = label("", "MutedSm")
        self.e4_state.setWordWrap(True)
        ev.addWidget(self.e4_state)
        lay.addWidget(e4)

        # ---------- 直接连接：粘贴地址 / 连接码
        join = Card()
        jv = QVBoxLayout(join)
        jv.setContentsMargins(20, 18, 20, 18)
        jv.setSpacing(10)
        jhead = QHBoxLayout()
        jhead.addWidget(label("直接连接", "H2"))
        jhead.addWidget(Badge("粘贴即连", "pink"))
        jhead.addStretch(1)
        jv.addLayout(jhead)
        jdesc = label("把好友发来的服务器地址（如 1.2.3.4:25565）粘贴到下面，点「连接」即可复制地址，"
                     "再到游戏「多人游戏 → 直接连接」里填入。", "MutedSm")
        jdesc.setWordWrap(True)
        jv.addWidget(jdesc)

        jrow = QHBoxLayout()
        jrow.setSpacing(10)
        self.join_input = QLineEdit()
        self.join_input.setPlaceholderText("粘贴服务器地址，如 1.2.3.4:25565")
        self.join_input.setMinimumHeight(38)
        self.join_input.returnPressed.connect(self.on_join)
        jrow.addWidget(self.join_input, 1)
        self.join_btn = QPushButton("  连接")
        self.join_btn.setObjectName("Primary")
        self.join_btn.setIcon(make_icon("search", "#FFFFFF", 15))
        self.join_btn.setCursor(Qt.PointingHandCursor)
        self.join_btn.setMinimumHeight(38)
        self.join_btn.clicked.connect(self.on_join)
        jrow.addWidget(self.join_btn)
        jv.addLayout(jrow)

        res_row = QHBoxLayout()
        self.join_result = label("", "H3")
        res_row.addWidget(self.join_result, 1)
        self.join_copy = QPushButton("复制地址")
        self.join_copy.setObjectName("Ghost")
        self.join_copy.setCursor(Qt.PointingHandCursor)
        self.join_copy.clicked.connect(self.copy_join_addr)
        self.join_copy.setEnabled(False)
        res_row.addWidget(self.join_copy)
        jv.addLayout(res_row)
        self.join_addr = ""
        lay.addWidget(join)

        # ---------- 自建中继开房（自己的 VPS） ----------
        relay_card = Card()
        rv = QVBoxLayout(relay_card)
        rv.setContentsMargins(20, 18, 20, 18)
        rv.setSpacing(10)
        rhead = QHBoxLayout()
        rhead.addWidget(label("自建中继开房", "H2"))
        rhead.addWidget(Badge("公网共享", "pink"))
        rhead.addStretch(1)
        rv.addLayout(rhead)
        rdesc = label("把本地世界通过你自己的 VPS 中继共享给外网朋友。先在游戏里按 Esc → 对局域网开放，"
                      "再点下面按钮；开房后把分享码或地址发给朋友即可。", "MutedSm")
        rdesc.setWordWrap(True)
        rv.addWidget(rdesc)

        rrow = QHBoxLayout()
        self.relay_btn = QPushButton("  开启中继房间")
        self.relay_btn.setObjectName("Primary")
        self.relay_btn.setIcon(make_icon("globe", "#FFFFFF", 15))
        self.relay_btn.setCursor(Qt.PointingHandCursor)
        self.relay_btn.setMinimumHeight(38)
        self.relay_btn.clicked.connect(self.on_relay_toggle)
        rrow.addWidget(self.relay_btn)
        rv.addLayout(rrow)

        self.relay_state = label("", "MutedSm")
        self.relay_state.setWordWrap(True)
        rv.addWidget(self.relay_state)

        rres = QHBoxLayout()
        self.relay_result = label("", "H3")
        rres.addWidget(self.relay_result, 1)
        self.relay_copy = QPushButton("复制地址")
        self.relay_copy.setObjectName("Ghost")
        self.relay_copy.setCursor(Qt.PointingHandCursor)
        self.relay_copy.clicked.connect(self.copy_relay_addr)
        self.relay_copy.setEnabled(False)
        rres.addWidget(self.relay_copy)
        rv.addLayout(rres)
        self._relay_host = None
        self._relay_addr = ""
        lay.addWidget(relay_card)

        card = Card()
        v = QVBoxLayout(card)
        v.setContentsMargins(20, 18, 20, 20)
        v.setSpacing(12)
        head = QHBoxLayout()
        head.addWidget(label("当前房间", "H2"))
        head.addStretch(1)
        refresh = icon_button("search", PRIMARY_DARK, 15, "刷新", "Ghost")
        refresh.clicked.connect(self.refresh)
        head.addWidget(refresh)
        v.addLayout(head)

        self.room = label("还没有检测到局域网房间", "H3")
        v.addWidget(self.room)
        self.room_hint = label("在游戏里按 Esc → 对局域网开放，然后回到这里点刷新。", "MutedSm")
        self.room_hint.setWordWrap(True)
        v.addWidget(self.room_hint)
        v.addWidget(HLine())

        addr_row = QHBoxLayout()
        addr_row.addWidget(label("本机地址", "Muted"))
        addr_row.addStretch(1)
        self.addr = label("—", "H3")
        addr_row.addWidget(self.addr)
        self.copy_btn = QPushButton("复制地址")
        self.copy_btn.setObjectName("Ghost")
        self.copy_btn.setCursor(Qt.PointingHandCursor)
        self.copy_btn.clicked.connect(self.copy_addr)
        addr_row.addWidget(self.copy_btn)
        v.addLayout(addr_row)
        v.addWidget(label("朋友在「多人游戏 → 直接连接」里填这个地址", "MutedSm"))
        lay.addWidget(card)

        tips = Card()
        tv = QVBoxLayout(tips)
        tv.setContentsMargins(20, 18, 20, 20)
        tv.setSpacing(10)
        tv.addWidget(label("怎么让朋友进来", "H2"))
        for title, text in netplay.TIPS:
            row = QHBoxLayout()
            row.setSpacing(10)
            dot = QLabel("•")
            dot.setStyleSheet(f"color:{PRIMARY}; font-weight:700;")
            row.addWidget(dot, 0, Qt.AlignTop)
            col = QVBoxLayout()
            col.setSpacing(1)
            col.addWidget(label(title, "H3"))
            body = label(text, "MutedSm")
            body.setWordWrap(True)
            col.addWidget(body)
            row.addLayout(col, 1)
            tv.addLayout(row)
        lay.addWidget(tips)

        note = Card(soft=True)
        nv = QVBoxLayout(note)
        nv.setContentsMargins(18, 14, 18, 14)
        nv.addWidget(label("关于联机方式", "H3"))
        n = label("① e4mc（推荐，上面一键装）：开房自动出公网地址，双方都要装同一个加载器的 e4mc；"
                  "② 同一个 Wi-Fi 直接用上面的局域网地址；③ 跨网也可以 ZeroTier / Tailscale 组网，"
                  "或用 frp 映射端口。启动器本身不做打洞。", "MutedSm")
        n.setWordWrap(True)
        nv.addWidget(n)
        lay.addWidget(note)
        lay.addStretch(1)

        self.refresh()

    def refresh(self):
        self.refresh_inst()
        st = netplay.status()
        room = st.get("room")
        if room:
            pub = room.get("public") or ""
            self.room.setText(f"端口 {room['port']}　·　{room['ago']}开放")
            if pub:
                self.addr.setText(pub)
                self.room_hint.setText("已识别到公网 / 中继地址，可直接发给外网朋友进服。")
            else:
                self.addr.setText(room["address"])
                self.room_hint.setText("这是局域网内网地址，只能同一 Wi-Fi 的朋友连；外网朋友需要先装 e4mc 中继，"
                                       "或用 Tailscale/ZeroTier 组网、frp 端口映射。")
        else:
            self.room.setText("还没有检测到局域网房间")
            self.addr.setText(f"{st['ip']}:25565")
            self.room_hint.setText("在游戏里按 Esc → 对局域网开放，然后回到这里点刷新。")

    # ---------------- e4mc（按游戏目录里的版本安装）
    @staticmethod
    def _loader_key(raw):
        s = str(raw or "").lower()
        for k in ("neoforge", "neo", "quilt", "fabric", "forge"):
            if k in s:
                return "neoforge" if k in ("neoforge", "neo") else k
        return ""

    @staticmethod
    def _mc_of(folder, meta):
        # clientVersion 是 Mojang 新版 json 里的真实游戏版本（如 26.2），
        # PCL 改过名的版本 json 里 id 会被改成自定义名，所以它排得比 id 前
        cands = [str(meta.get("inheritsFrom") or ""), str(meta.get("clientVersion") or ""),
                 str(meta.get("jar") or ""), str(meta.get("id") or ""), str(folder)]
        for c in cands:
            m = re.search(r"(\d+\.\d+(?:\.\d+)?)", c)
            if m:
                return m.group(1)
        return ""

    def game_versions(self):
        """扫 <游戏目录>/versions，返回版本 + 加载器 + mods 目录。"""
        import json

        base = Path(str(cfg.game_dir)) / "versions"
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
                meta = json.loads(jf.read_text("utf-8"))
            except Exception:
                meta = {}
            libs = json.dumps(meta.get("libraries") or [], ensure_ascii=False).lower()
            low = (d.name + " " + jf.name).lower()
            if "fabric-loader" in libs or "fabric" in low:
                loader = "fabric"
            elif "neoforged" in libs or "neoforge" in low:
                loader = "neoforge"
            elif "net.minecraftforge" in libs or "forge" in low:
                loader = "forge"
            elif "quilt" in libs or "quilt" in low:
                loader = "quilt"
            else:
                loader = ""
            out.append({"name": d.name, "mc": self._mc_of(d.name, meta),
                        "loader": loader, "dir": str(d)})
        return out

    def refresh_inst(self):
        vs = self.game_versions()
        self._e4_versions = vs
        keep = self.e4_ver.currentData() or {}
        keep_dir = keep.get("dir") if isinstance(keep, dict) else None

        self.e4_ver.blockSignals(True)
        self.e4_ver.clear()
        for v in vs:
            text = "%s　·　%s　·　%s" % (v["name"], v["mc"] or "未知版本",
                                        v["loader"] or "原版")
            self.e4_ver.addItem(text, v)
        if not vs:
            self.e4_ver.blockSignals(False)
            self.e4_info.setText("游戏目录里没扫到版本：先去「设置 → 游戏目录」选对 "
                                 ".minecraft 文件夹（要含 versions 目录）。")
            return

        # 默认选中和当前实例名字对得上的那个版本
        target = None
        from core import instances

        cur = instances.current() or {}
        cur_name = str(cur.get("name") or "")
        idx = -1
        if keep_dir:
            idx = self.e4_ver.findData(keep)
        if idx < 0 and cur_name:
            for i, v in enumerate(vs):
                if v["name"] == cur_name or v["name"].lower() == cur_name.lower():
                    idx = i
                    break
        if idx < 0:
            cur_ver = str(cur.get("version") or "").strip()
            for i, v in enumerate(vs):
                if cur_ver and v["mc"] == cur_ver:
                    idx = i
                    break
        if idx < 0:
            for i, v in enumerate(vs):
                if v["loader"]:
                    idx = i
                    break
        if idx < 0:
            idx = 0
        self.e4_ver.setCurrentIndex(idx)
        self.e4_ver.blockSignals(False)
        self._e4_info_for(self.e4_ver.currentData())
        self.load_e4_mods()

    def _e4_info_for(self, v):
        if not v:
            self.e4_info.setText("先选一个版本")
            return
        mods = Path(v["dir"]) / "mods"
        loaded = "%s　加载器 %s" % (v["mc"] or "未知版本", v["loader"] or "原版")
        d = self.e4_mod_ver.currentData()
        mv = ""
        if isinstance(d, dict):
            mv = "　·　e4mc %s" % (d.get("version_number") or "-")
        self.e4_info.setText("选中：%s（%s）%s%s\n会装到：%s%s"
                             % (v["name"], loaded, mv, "　", mods, self._mod_match_note()))

    # ---------- e4mc 具体 mod 版本
    @staticmethod
    def _fmt_mc(vs):
        """把 ['1.20.1', ...] 缩成 1.20.1 ~ 1.21.11（共N个）"""
        if not vs:
            return "未知"

        def key(s):
            return [int(x) if x.isdigit() else 0 for x in str(s).split(".")]

        s = sorted(vs, key=key)
        if len(s) == 1:
            return s[0]
        if len(s) <= 3:
            return " / ".join(s)
        return "%s ~ %s（%d 个）" % (s[0], s[-1], len(s))

    def load_e4_mods(self, force=False):
        if getattr(self, "_e4_files", None) and not force:
            self.fill_e4_mods(self._e4_files)
            return
        if getattr(self, "_e4_loading", False):
            return
        self._e4_loading = True
        self.e4_mod_ver.blockSignals(True)
        self.e4_mod_ver.clear()
        self.e4_mod_ver.addItem("正在取 e4mc 版本列表…", None)
        self.e4_mod_ver.blockSignals(False)

        from core import mods as mods_api

        job = run_job(lambda sig: mods_api.all_versions("e4mc"))
        job.signals.done.connect(self._on_e4_files)
        job.signals.error.connect(self._on_e4_files_err)

    def _on_e4_files(self, files):
        self._e4_loading = False
        self._e4_files = files or []
        self.fill_e4_mods(self._e4_files)

    def _on_e4_files_err(self, err):
        self._e4_loading = False
        self.e4_mod_ver.blockSignals(True)
        self.e4_mod_ver.clear()
        self.e4_mod_ver.addItem("版本列表拉取失败（点「下载并安装」会自动选最新）", None)
        self.e4_mod_ver.blockSignals(False)
        self._e4_err = str(err)

    def fill_e4_mods(self, files):
        cur = self.e4_mod_ver.currentData()
        cur_id = (cur or {}).get("id") if isinstance(cur, dict) else None
        self.e4_mod_ver.blockSignals(True)
        self.e4_mod_ver.clear()
        groups = {}
        for f in files:
            lds = [str(x).lower() for x in (f.get("loaders") or [])]
            ld = lds[0] if lds else "?"
            groups.setdefault(ld, []).append(f)
        order = [k for k in ("fabric", "neoforge", "forge", "quilt") if k in groups]
        order += [k for k in groups if k not in order]
        for ld in order:
            rows = sorted(groups[ld], key=lambda v: v.get("date") or "", reverse=True)
            self.e4_mod_ver.addItem("—— %s（%d 个版本）——" % (ld.upper(), len(rows)), None)
            hi = self.e4_mod_ver.count() - 1
            for f in rows:
                text = "%s ｜ MC %s ｜ %s ｜ %s" % (
                    f.get("version_number") or "-", self._fmt_mc(f.get("game_versions")),
                    "/".join(f.get("loaders") or []) or "-", f.get("date") or "")
                self.e4_mod_ver.addItem(text, f)
        # 组标题设为不可选
        model = self.e4_mod_ver.model()
        for i in range(self.e4_mod_ver.count()):
            it = model.item(i) if hasattr(model, "item") else None
            if it is not None and self.e4_mod_ver.itemData(i) is None:
                it.setEnabled(False)
        self.e4_mod_ver.blockSignals(False)
        if cur_id:
            for i in range(self.e4_mod_ver.count()):
                d = self.e4_mod_ver.itemData(i)
                if isinstance(d, dict) and d.get("id") == cur_id:
                    self.e4_mod_ver.setCurrentIndex(i)
                    break
        self.auto_pick_mod()

    def auto_pick_mod(self):
        """按所选 MC 版本自动挑一个匹配的 e4mc 文件；没有就落到最新。"""
        v = self.e4_ver.currentData() or {}
        mc = str(v.get("mc") or "")
        loader = self._loader_key(v.get("loader"))
        first_any = None
        hit = None
        for i in range(self.e4_mod_ver.count()):
            d = self.e4_mod_ver.itemData(i)
            if not isinstance(d, dict):
                continue
            if first_any is None:
                first_any = i
            if mc and mc not in (d.get("game_versions") or []):
                continue
            if loader and loader not in [str(x).lower() for x in (d.get("loaders") or [])]:
                continue
            if hit is None:
                hit = i
        target = hit if hit is not None else first_any
        if target is not None:
            self.e4_mod_ver.setCurrentIndex(target)
        self._e4_info_for(v)

    def _mod_match_note(self):
        v = self.e4_ver.currentData() or {}
        d = self.e4_mod_ver.currentData()
        if not isinstance(d, dict):
            return ""
        mc = str(v.get("mc") or "")
        if mc and mc not in (d.get("game_versions") or []):
            return ("\n⚠ 这个 e4mc %s 不支持 MC %s，装了可能进不了游戏"
                    % (d.get("version_number") or "-", mc))
        return ""

    def _on_e4_pick(self, _idx=0):
        self.auto_pick_mod()

    def install_e4mc(self):
        from core import mods as mods_api

        v = self.e4_ver.currentData()
        if not v:
            self.e4_state.setText("游戏目录里没扫到版本：先去「设置 → 游戏目录」选对文件夹。")
            return
        ver = str(v.get("mc") or "").strip()
        loader = self._loader_key(v.get("loader"))
        if not ver:
            self.e4_state.setText("这个版本的 json 里认不出游戏版本号：换个正式版再试。")
            return
        if loader not in ("fabric", "forge", "neoforge", "quilt"):
            self.e4_state.setText("「%s」是原版，e4mc 需要加载器：先用「版本」页给它装 "
                                 "Fabric / Forge / NeoForge，再回来点这个按钮。" % v["name"])
            return
        base = Path(v["dir"])
        self._e4_target = v["name"]
        chosen = self.e4_mod_ver.currentData()
        self.e4_btn.setEnabled(False)
        self.e4_btn.setText("  正在下载…")
        if isinstance(chosen, dict):
            self.e4_state.setText("正在下载 e4mc %s（MC %s），装进「%s」的 mods…"
                                 % (chosen.get("version_number") or "-",
                                    self._fmt_mc(chosen.get("game_versions")), v["name"]))

            def work(sig):
                return mods_api.install_version_obj(
                    chosen, "mod", mods_dir=base / "mods",
                    on_log=log_to(sig), on_progress=progress_to(sig))
        else:
            self.e4_state.setText("正在从 Modrinth 找 e4mc（%s / %s），装进「%s」的 mods…"
                                 % (ver, loader, v["name"]))

            def work(sig):
                return mods_api.install_mod(
                    "e4mc", ver, loader, mods_dir=base / "mods",
                    on_log=log_to(sig), on_progress=progress_to(sig))

        self.win.downloads.start("安装 e4mc", work, kind="mod",
                                 subtitle=f"{ver} · {loader} · {v['name']}",
                                 on_done=self._on_e4_done,
                                 on_error=self._on_e4_err)

    def _on_e4_done(self, path):
        self.e4_btn.setEnabled(True)
        self.e4_btn.setText("  下载并安装")
        name = Path(path).name if path else "e4mc"
        self.e4_state.setText("已装好：%s（%s）\n进游戏 → Esc → 对局域网开放，聊天栏会给出 "
                             "xxx.e4mc.link 地址；朋友也要装同一加载器的 e4mc。"
                             % (name, getattr(self, "_e4_target", "") or ""))
        if hasattr(self.win, "show_toast"):
            self.win.show_toast("e4mc 已装好", name, seconds=4)

    def _on_e4_err(self, err):
        self.e4_btn.setEnabled(True)
        self.e4_btn.setText("  下载并安装")
        self.e4_state.setText("安装失败：%s\n换成正式版游戏版本 / 换个加载器再试。" % err)

    def on_join(self):
        raw = self.join_input.text().strip()
        self.join_copy.setEnabled(False)
        self.join_addr = ""
        if not raw:
            self.join_result.setText("先粘贴服务器地址或连接码")
            return
        # 去掉 http(s):// 这类协议头
        raw = re.sub(r"^\w+://", "", raw).strip()
        # 中继连接码（含 “/” 但不含 “.”）：走自己的 VPS 中继解析。
        if "/" in raw and "." not in raw:
            relay_host = str(cfg.get("relay_host") or "").strip()
            if not relay_host:
                self.join_result.setText("还没配置中继服务器：先在设置里填好中继地址，才能用分享码加入。")
                return
            try:
                out = relay.join(relay_host, cfg.get("relay_signal_port", 35170), raw)
            except relay.RelayError as e:
                self.join_result.setText(str(e))
                return
            self.join_addr = out["address"]
            self.join_result.setText(out["address"])
            self.join_copy.setEnabled(True)
            return
        m = re.match(r"^([^\s:]+)(?::(\d{1,5}))?$", raw)
        if not m:
            self.join_result.setText("格式不正确：应为 主机:端口（如 1.2.3.4:25565）")
            return
        host, port = m.group(1), m.group(2)
        if port:
            p = int(port)
            if not 1 <= p <= 65535:
                self.join_result.setText("端口无效：需在 1–65535 之间")
                return
            addr = f"{host}:{port}"
        else:
            addr = f"{host}:25565"
        self.join_addr = addr
        self.join_result.setText(addr)
        self.join_copy.setEnabled(True)

    def copy_join_addr(self):
        if not self.join_addr:
            return
        from PySide6.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(self.join_addr)
        self.join_copy.setText("已复制")
        QTimer.singleShot(1400, lambda: self.join_copy.setText("复制地址"))

    # ---------------- 自建中继开房 ----------------
    def on_relay_toggle(self):
        if self._relay_host is not None:
            self._relay_stop()
            return
        relay_host = str(cfg.get("relay_host") or "").strip()
        secret = str(cfg.get("relay_secret") or "").strip()
        if not relay_host or not secret:
            self.relay_state.setText("还没配置中继：请先在设置里填好中继地址和密钥。")
            return
        st = netplay.status()
        room = st.get("room")
        mc_port = room["port"] if room else 25565
        name = str(cfg.get("username") or "朋友的世界")
        try:
            h = relay.RelayHost(relay_host, cfg.get("relay_signal_port", 35170),
                                secret, mc_port, name)
            h.start()
        except relay.RelayError as e:
            self.relay_state.setText("开启失败：" + str(e))
            return
        self._relay_host = h
        self._relay_addr = h.address
        self.relay_result.setText(f"分享码 {h.code}")
        self.relay_state.setText(f"已开房（本地端口 {mc_port}），把上面的分享码或地址发给朋友即可。")
        self.relay_copy.setEnabled(True)
        self.relay_btn.setText("  关闭中继房间")

    def _relay_stop(self):
        if self._relay_host is not None:
            self._relay_host.stop()
            self._relay_host = None
        self._relay_addr = ""
        self.relay_result.setText("")
        self.relay_state.setText("中继房间已关闭。")
        self.relay_copy.setEnabled(False)
        self.relay_btn.setText("  开启中继房间")

    def copy_relay_addr(self):
        if not self._relay_addr:
            return
        from PySide6.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(self._relay_addr)
        self.relay_copy.setText("已复制")
        QTimer.singleShot(1400, lambda: self.relay_copy.setText("复制地址"))

    def copy_addr(self):
        from PySide6.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(self.addr.text())
        self.copy_btn.setText("已复制")
        QTimer.singleShot(1400, lambda: self.copy_btn.setText("复制地址"))


class SkinPage(QWidget):
    """皮肤库 + 截图管理。"""

    def __init__(self, win):
        super().__init__()
        self.win = win
        _outer, lay = _scroll_body(self, 14)
        lay.addWidget(label("皮肤与截图", "H1"))
        lay.addWidget(label("导入皮肤、上传到正版账号，管理游戏截图", "Muted"))

        acc_card = Card()
        ah = QHBoxLayout(acc_card)
        ah.setContentsMargins(18, 16, 18, 16)
        ah.setSpacing(12)
        self.avatar = Avatar("S", 52)
        ah.addWidget(self.avatar)
        info = QVBoxLayout()
        info.setSpacing(2)
        self.nick = label("Steve", "H2")
        self.mode = label("离线模式", "MutedSm")
        info.addWidget(self.nick)
        info.addWidget(self.mode)
        ah.addLayout(info)
        ah.addStretch(1)
        self.upload_btn = QPushButton("上传当前皮肤")
        self.upload_btn.setObjectName("Primary")
        self.upload_btn.setCursor(Qt.PointingHandCursor)
        self.upload_btn.setEnabled(False)
        self.upload_btn.clicked.connect(self.upload_current)
        ah.addWidget(self.upload_btn)
        lay.addWidget(acc_card)
        self._selected = ""

        lib = Card()
        lv = QVBoxLayout(lib)
        lv.setContentsMargins(18, 16, 18, 18)
        lv.setSpacing(12)
        lh = QHBoxLayout()
        lh.addWidget(label("皮肤库", "H2"))
        lh.addStretch(1)
        imp = icon_button("download", PRIMARY_DARK, 15, "导入皮肤", "Ghost")
        imp.clicked.connect(self.import_skin)
        lh.addWidget(imp)
        lv.addLayout(lh)
        self.lib_hint = label("点一个皮肤选中，再点「上传当前皮肤」", "MutedSm")
        lv.addWidget(self.lib_hint)
        self.lib_grid = QGridLayout()
        self.lib_grid.setSpacing(10)
        self.lib_grid.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        lv.addLayout(self.lib_grid)
        lay.addWidget(lib)

        shots = Card()
        sv = QVBoxLayout(shots)
        sv.setContentsMargins(18, 16, 18, 18)
        sv.setSpacing(12)
        sh = QHBoxLayout()
        sh.addWidget(label("游戏截图", "H2"))
        sh.addStretch(1)
        open_dir = icon_button("folder", PRIMARY_DARK, 15, "打开目录", "Ghost")
        open_dir.clicked.connect(skins_lib.open_shot_dir)
        sh.addWidget(open_dir)
        sv.addLayout(sh)
        self.shot_hint = label("", "MutedSm")
        sv.addWidget(self.shot_hint)
        self.shot_grid = QGridLayout()
        self.shot_grid.setSpacing(8)
        self.shot_grid.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        sv.addLayout(self.shot_grid)
        lay.addWidget(shots)
        lay.addStretch(1)

        self.refresh()

    def refresh(self):
        acc = cfg.get("account") or {}
        online = bool(acc.get("access_token"))
        self.nick.setText(acc.get("name") or cfg.get("username") or "Steve")
        self.mode.setText("微软正版" if online else "离线模式")
        self.avatar.setText_initial(self.nick.text())
        self.upload_btn.setEnabled(online and bool(self._selected))
        if acc.get("uuid"):
            from core import skin as skin_api
            job = run_job(lambda sig: skin_api.ensure_head(acc["uuid"], acc.get("name", ""),
                                                           acc.get("skin", "")))
            job.signals.done.connect(lambda p: self.avatar.set_pixmap_path(p) if p else None)
            job.signals.error.connect(lambda _e: None)

        self._fill_library()
        self._fill_shots()

    def _clear(self, grid):
        while grid.count():
            item = grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

    def _fill_library(self):
        self._clear(self.lib_grid)
        items = skins_lib.list_skins()
        if not items:
            self.lib_hint.setText("皮肤库还是空的，点「导入皮肤」选一个 64x64 的 PNG。")
            return
        self.lib_hint.setText(f"共 {len(items)} 套，点一下选中，再点右上角上传。")
        for idx, it in enumerate(items[:12]):
            self.lib_grid.addWidget(self._skin_cell(it), idx // 6, idx % 6)

    def _skin_cell(self, it):
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(4)
        btn = QPushButton()
        btn.setFixedSize(64, 64)
        btn.setCursor(Qt.PointingHandCursor)
        pm = QPixmap(it["head"])
        if not pm.isNull():
            btn.setIcon(pm.scaled(48, 48, Qt.KeepAspectRatio, Qt.FastTransformation))
            btn.setIconSize(btn.size() * 0.75)
        btn.setStyleSheet(f"QPushButton{{background:{PRIMARY_SOFT}; border-radius:14px;"
                          "border:1px solid #F3DCE7;}")
        btn.clicked.connect(lambda _=False, i=it: self.select_skin(i))
        v.addWidget(btn, 0, Qt.AlignHCenter)
        name = label(it["name"][-11:], "MutedSm")
        name.setAlignment(Qt.AlignCenter)
        v.addWidget(name)
        return box

    def _fill_shots(self):
        self._clear(self.shot_grid)
        items = skins_lib.list_shots(8)
        if not items:
            self.shot_hint.setText("还没有截图。游戏里按 F2 截图，回来点「打开目录」查看。")
            return
        self.shot_hint.setText(f"最近 {len(items)} 张，点开看大图。")
        for idx, it in enumerate(items):
            btn = QPushButton()
            btn.setFixedSize(132, 74)
            btn.setCursor(Qt.PointingHandCursor)
            pm = QPixmap(it["path"])
            if not pm.isNull():
                btn.setIcon(pm.scaled(124, 66, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                btn.setIconSize(btn.size() * 0.92)
            btn.setStyleSheet("QPushButton{background:#F7F9FC; border:1px solid #E9EDF3;"
                              "border-radius:10px;}")
            btn.clicked.connect(lambda _=False, p=it["path"]: skins_lib.open_shot(p))
            self.shot_grid.addWidget(btn, idx // 5, idx % 5)

    def select_skin(self, it):
        self._selected = it["path"]
        self.lib_hint.setText(f"已选中 {it['name']}，点右上角「上传当前皮肤」应用到账号。")
        self.upload_btn.setEnabled(bool((cfg.get("account") or {}).get("access_token")))

    def import_skin(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择皮肤", "", "PNG 图片 (*.png)")
        if not path:
            return
        try:
            skins_lib.import_skin(path)
            self._fill_library()
            self.lib_hint.setText("已导入，选中后可以上传到账号。")
        except Exception as e:
            self.lib_hint.setText(f"导入失败：{e}")

    def upload_current(self):
        if not self._selected:
            self.lib_hint.setText("先在下面选一个皮肤。")
            return
        self.upload_btn.setText("上传中…")
        self.upload_btn.setEnabled(False)
        path = self._selected

        job = run_job(lambda sig: skins_lib.upload_to_account(path, "classic"))
        job.signals.done.connect(lambda _r: self._done("上传成功，重新进游戏即可看到新皮肤"))
        job.signals.error.connect(lambda e: self._done(f"上传失败：{e}"))

    def _done(self, text):
        self.upload_btn.setText("上传当前皮肤")
        self.upload_btn.setEnabled(True)
        self.lib_hint.setText(text)