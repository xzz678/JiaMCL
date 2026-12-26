"""实例页（PCL 风格）：版本即实例。

左侧是当前游戏目录 ``versions`` 下的已安装版本；右侧按 PCL 的版本设置
结构分为 概览 / 设置 / Mod 管理 / 导出 四页。版本的独立设置保存在
``versions/<版本名>/JiaMCL/instance.json``。
"""
import os
import re
import shlex
import subprocess
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog,
                               QGridLayout, QHBoxLayout, QInputDialog, QLabel,
                               QLineEdit, QMessageBox, QProgressBar, QPushButton,
                               QScrollArea, QSizePolicy, QSlider, QStackedWidget,
                               QVBoxLayout, QWidget)

from core import instances, install
from core import java as java_api
from core import launch as launch_api
from core import modpacks
from core import sysinfo
from core.config import cfg
from core.net import human_size
from core.plat import IS_MAC, open_path

from .theme import (BORDER, CARD, DANGER, INK, MUTED, PRIMARY, PRIMARY_DARK,
                    PRIMARY_SOFT, Badge, Card, label, make_icon)
from .workers import log_to, progress_to, run_job

TABS = [("概览", "instance"), ("设置", "settings"),
        ("Mod 管理", "mods"), ("导出", "download"), ("存档", "world")]
KIND_NAMES = {"release": "正式版", "snapshot": "快照", "old": "远古版本",
              "error": "损坏版本"}


# ------------------------------------------------------------------ 小部件
class ElidedLabel(QLabel):
    """宽度不够时自动省略的标签，鼠标悬停可看全文。"""

    def __init__(self, text="", obj="", parent=None):
        super().__init__("", parent)
        self._full = str(text or "")
        if obj:
            self.setObjectName(obj)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setToolTip(self._full)
        self._apply()

    def setText(self, text):  # noqa: N802
        self._full = str(text or "")
        self.setToolTip(self._full)
        self._apply()

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._apply()

    def _apply(self):
        try:
            txt = self.fontMetrics().elidedText(self._full, Qt.ElideRight,
                                                max(8, self.width()))
        except Exception:
            txt = self._full
        QLabel.setText(self, txt)


class IconView(QWidget):
    """圆角版本图标：自定义图片或主题图标。"""

    def __init__(self, size=40, parent=None):
        super().__init__(parent)
        self._size = int(size)
        self._pm = QPixmap()
        self.setFixedSize(self._size, self._size)
        self._radius = max(8, self._size // 5)

    def set_instance(self, inst):
        self._pm = _icon_pixmap(inst, self._size)
        self.update()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0.5, 0.5, self.width() - 1, self.height() - 1,
                            self._radius, self._radius)
        p.setClipPath(path)
        p.fillRect(self.rect(), QColor(PRIMARY_SOFT))
        if not self._pm.isNull():
            p.drawPixmap(0, 0, self._pm)
        p.end()


def _icon_pixmap(inst, size):
    path = str((inst or {}).get("icon") or "")
    if path and Path(path).is_file():
        pm = QPixmap(path)
        if not pm.isNull():
            pm = pm.scaled(size, size, Qt.KeepAspectRatioByExpanding,
                           Qt.SmoothTransformation)
            if pm.width() > size or pm.height() > size:
                pm = pm.copy((pm.width() - size) // 2, (pm.height() - size) // 2,
                             size, size)
            return pm
    name = "mods" if (inst or {}).get("loader") else "instance"
    inner = max(12, int(size * 0.56))
    glyph = make_icon(name, PRIMARY_DARK, inner).pixmap(inner, inner)
    canvas = QPixmap(size, size)
    canvas.fill(Qt.transparent)
    p = QPainter(canvas)
    p.drawPixmap((size - inner) // 2, (size - inner) // 2, glyph)
    p.end()
    return canvas


def _clear_layout(lay):
    """清空布局，包含嵌套布局和 stretch。"""
    if lay is None:
        return
    while lay.count():
        item = lay.takeAt(0)
        w = item.widget()
        if w is not None:
            w.setParent(None)
            w.deleteLater()
        else:
            child = item.layout()
            if child is not None:
                _clear_layout(child)


def _instance_info(inst):
    kind = KIND_NAMES.get(inst.get("kind"), "正式版")
    mc = str(inst.get("version") or "").strip()
    text = f"{kind} {mc}".strip()
    loader = str(inst.get("loader_label") or "").strip()
    lv = str(inst.get("loader_version") or "").strip()
    if loader:
        text += f" · {loader}" + (f" {lv}" if lv else "")
    if inst.get("hidden"):
        text += " · 已隐藏"
    return text


def _fmt_mb(mb):
    try:
        mb = int(mb)
    except Exception:
        mb = 4096
    return f"{mb / 1024:.1f} GB"


def _safe_name(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", str(name or "")).strip(" .")
    return name[:80] or "instance"


class InstanceCard(Card):
    clicked = Signal(str)
    star_clicked = Signal(str)

    def __init__(self, inst, selected=False, parent=None):
        super().__init__(parent, soft=False, radius=14)
        self.inst = dict(inst)
        self.iid = str(inst.get("id") or "")
        self.selected = bool(selected)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(58)
        self.setToolTip(inst.get("note") or inst.get("path_version") or "")
        self._apply_style()
        h = QHBoxLayout(self)
        h.setContentsMargins(8, 6, 8, 6)
        h.setSpacing(8)
        icon = IconView(34)
        icon.set_instance(inst)
        h.addWidget(icon)
        box = QVBoxLayout()
        box.setSpacing(1)
        box.setContentsMargins(0, 0, 0, 0)
        title = ElidedLabel(inst.get("name") or inst.get("id") or "", "H3")
        info = ElidedLabel(_instance_info(inst), "MutedSm")
        box.addWidget(title)
        box.addWidget(info)
        h.addLayout(box, 1)
        star = QPushButton("★" if inst.get("favorite") else "☆")
        star.setCursor(Qt.PointingHandCursor)
        star.setFixedSize(22, 22)
        star.setToolTip("取消收藏" if inst.get("favorite") else "收藏")
        star.setStyleSheet(
            f"QPushButton{{background:transparent; border:none; font-size:15px;"
            f" color:{PRIMARY if inst.get('favorite') else '#AAB2BE'};}}"
            f"QPushButton:hover{{color:{PRIMARY_DARK};}}")
        star.clicked.connect(lambda: self.star_clicked.emit(self.iid))
        h.addWidget(star)

    def _apply_style(self):
        self._fill = QColor(PRIMARY_SOFT if self.selected else CARD)
        self._border = QColor(PRIMARY if self.selected else BORDER)
        self.update()

    def set_selected(self, selected):
        if bool(selected) != self.selected:
            self.selected = bool(selected)
            self._apply_style()

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.iid)
        super().mouseReleaseEvent(event)


class ModRow(Card):
    toggle_requested = Signal(object, bool)
    delete_requested = Signal(object)

    def __init__(self, mod, parent=None):
        super().__init__(parent, soft=True, radius=12)
        self.mod = dict(mod)
        h = QHBoxLayout(self)
        h.setContentsMargins(10, 8, 8, 8)
        h.setSpacing(8)
        self.check = QCheckBox()
        self.check.setChecked(bool(mod.get("enabled")))
        self.check.setToolTip("勾选启用；取消勾选禁用，并在文件名后加 .jiamcl")
        self.check.setCursor(Qt.PointingHandCursor)
        self.check.toggled.connect(
            lambda on: self.toggle_requested.emit(dict(self.mod), bool(on)))
        h.addWidget(self.check, 0, Qt.AlignTop)
        box = QVBoxLayout()
        box.setSpacing(1)
        box.setContentsMargins(0, 0, 0, 0)
        name = str(mod.get("name") or mod.get("base") or mod.get("file") or "")
        ver = str(mod.get("version") or "").strip()
        title = ElidedLabel(f"{name}  {ver}".strip(), "H3")
        if not mod.get("enabled"):
            title.setStyleSheet(f"color:{MUTED};")
        box.addWidget(title)
        sub = f"{mod.get('file') or ''} · {human_size(mod.get('size') or 0)}"
        authors = str(mod.get("authors") or "").strip()
        if authors:
            sub += f" · {authors}"
        box.addWidget(ElidedLabel(sub, "MutedSm"))
        desc = str(mod.get("desc") or "").strip()
        if desc:
            d = label(desc[:160], "MutedSm", wrap=True)
            box.addWidget(d)
        h.addLayout(box, 1)
        enabled = bool(mod.get("enabled"))
        state = QPushButton("禁用" if enabled else "启用")
        state.setObjectName("Soft")
        state.setCursor(Qt.PointingHandCursor)
        state.setToolTip(
            "禁用后在原文件名后加 .jiamcl（.jar 会变成 .jar.jiamcl）" if enabled
            else "启用并去掉禁用后缀")
        state.clicked.connect(
            lambda on=not enabled, m=dict(self.mod):
            self.toggle_requested.emit(m, bool(on)))
        h.addWidget(state, 0, Qt.AlignTop)
        delete = QPushButton("删除")
        delete.setObjectName("Soft")
        delete.setCursor(Qt.PointingHandCursor)
        delete.setToolTip("删除这个 Mod 文件")
        delete.clicked.connect(lambda: self.delete_requested.emit(dict(self.mod)))
        h.addWidget(delete, 0, Qt.AlignTop)


# ------------------------------------------------------------------ 实例页
class InstancePage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.current_id = ""
        self.tab_index = 0
        self._saves_view = None
        self._pending_save_preview = ""
        self.show_hidden = False
        self._all = []
        self._inst = {}
        self._cards = {}
        self._dirty = set(range(len(TABS)))
        self._javas = []
        self._java_loading = False
        self._repairing = set()
        self._export_running = False
        self._mod_search_edit = None
        self._mod_filter_combo = None
        self._mod_list_host = None
        self._mod_list_layout = None
        self._mod_count_label = None
        self._mod_rows = []
        self.setStyleSheet(
            f"QPushButton#InstTab{{background:transparent; color:#5B6472;"
            " border-radius:10px; padding:7px 8px; text-align:left;"
            " font-size:12px; font-weight:600;}"
            f" QPushButton#InstTab:hover{{background:#F4F6F9; color:{INK};}}"
            f" QPushButton#InstTab:checked{{background:{PRIMARY_SOFT};"
            f" color:{PRIMARY_DARK};}}"
            f" QCheckBox{{color:{INK}; font-size:12px;}}")

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)

        # ---------------- 左侧：实例列表 ----------------
        left = Card(radius=18)
        left.setFixedWidth(190)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(10, 10, 10, 10)
        ll.setSpacing(7)
        head = QHBoxLayout()
        head.setSpacing(6)
        head.addWidget(label("实例", "H2"))
        self.count_label = label("", "MutedSm")
        head.addWidget(self.count_label)
        head.addStretch(1)
        ll.addLayout(head)

        path_row = QHBoxLayout()
        path_row.setSpacing(3)
        self.path_label = ElidedLabel("", "MutedSm")
        path_row.addWidget(self.path_label, 1)
        self.dir_btn = QPushButton()
        self.dir_btn.setObjectName("Soft")
        self.dir_btn.setCursor(Qt.PointingHandCursor)
        self.dir_btn.setFixedSize(28, 28)
        self.dir_btn.setIcon(make_icon("folder", PRIMARY_DARK, 15))
        self.dir_btn.setToolTip("切换 / 添加游戏目录")
        self.dir_btn.clicked.connect(self.pick_dir)
        path_row.addWidget(self.dir_btn)
        ll.addLayout(path_row)

        self.list_scroll = QScrollArea()
        self.list_scroll.setWidgetResizable(True)
        self.list_scroll.setFrameShape(QScrollArea.NoFrame)
        self.list_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list_host = QWidget()
        self.list_lay = QVBoxLayout(self.list_host)
        self.list_lay.setContentsMargins(0, 0, 2, 0)
        self.list_lay.setSpacing(6)
        self.list_scroll.setWidget(self.list_host)
        ll.addWidget(self.list_scroll, 1)

        self.hidden_check = QCheckBox("显示隐藏版本")
        self.hidden_check.toggled.connect(self._toggle_hidden)
        self.hidden_check.hide()
        ll.addWidget(self.hidden_check)

        self.download_btn = QPushButton("  下载新版本")
        self.download_btn.setObjectName("Primary")
        self.download_btn.setIcon(make_icon("download", "#FFFFFF", 14))
        self.download_btn.setCursor(Qt.PointingHandCursor)
        self.download_btn.setFixedHeight(34)
        self.download_btn.clicked.connect(self._goto_download)
        ll.addWidget(self.download_btn)
        root.addWidget(left)

        # ---------------- 右侧：版本详情 ----------------
        self.right_card = Card(radius=18)
        rl = QVBoxLayout(self.right_card)
        rl.setContentsMargins(14, 12, 14, 12)
        rl.setSpacing(10)
        root.addWidget(self.right_card, 1)

        # 头部信息
        self.head_widget = QWidget()
        hh = QHBoxLayout(self.head_widget)
        hh.setContentsMargins(0, 0, 0, 0)
        hh.setSpacing(10)
        self.head_icon = IconView(42)
        hh.addWidget(self.head_icon)
        hv = QVBoxLayout()
        hv.setSpacing(1)
        hv.setContentsMargins(0, 0, 0, 0)
        self.title_lbl = ElidedLabel("", "H2")
        self.info_lbl = ElidedLabel("", "MutedSm")
        hv.addWidget(self.title_lbl)
        hv.addWidget(self.info_lbl)
        self.badge_host = QWidget()
        self.badge_layout = QHBoxLayout(self.badge_host)
        self.badge_layout.setContentsMargins(0, 2, 0, 0)
        self.badge_layout.setSpacing(5)
        hv.addWidget(self.badge_host)
        hh.addLayout(hv, 1)
        rl.addWidget(self.head_widget)

        # 右侧主体：竖向标签栏 + 内容栈
        self.body_widget = QWidget()
        bl = QHBoxLayout(self.body_widget)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(8)
        rail = QWidget()
        rail.setFixedWidth(104)
        rail_lay = QVBoxLayout(rail)
        rail_lay.setContentsMargins(0, 0, 0, 0)
        rail_lay.setSpacing(4)
        self.tab_buttons = []
        self.tab_icons = []
        for i, (text, icon) in enumerate(TABS):
            b = QPushButton("  " + text)
            b.setObjectName("InstTab")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setIcon(make_icon(icon, "#8B95A3", 15))
            b.setFixedHeight(36)
            b.setToolTip(text)
            b.clicked.connect(lambda _=False, idx=i: self.set_tab(idx))
            b.toggled.connect(
                lambda checked, bb=b, ic=icon: bb.setIcon(
                    make_icon(ic, PRIMARY_DARK if checked else "#8B95A3", 15)))
            rail_lay.addWidget(b)
            self.tab_buttons.append(b)
            self.tab_icons.append(icon)
        rail_lay.addStretch(1)
        bl.addWidget(rail)

        from .motion import MotionStack
        self.tab_stack = MotionStack()
        for _i in range(len(TABS)):
            page = QWidget()
            pl = QVBoxLayout(page)
            pl.setContentsMargins(0, 0, 0, 0)
            pl.setSpacing(0)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QScrollArea.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            inner = QWidget()
            inner_lay = QVBoxLayout(inner)
            inner_lay.setContentsMargins(0, 0, 6, 0)
            inner_lay.setSpacing(10)
            scroll.setWidget(inner)
            pl.addWidget(scroll)
            page._scroll = scroll
            page._inner = inner
            page._lay = inner_lay
            self.tab_stack.addWidget(page)
        bl.addWidget(self.tab_stack, 1)
        rl.addWidget(self.body_widget, 1)

        # 空状态
        self.empty_widget = QWidget()
        el = QVBoxLayout(self.empty_widget)
        el.setContentsMargins(6, 6, 6, 6)
        el.setSpacing(10)
        el.addStretch(1)
        self.empty_title = label("无可用版本", "H2")
        self.empty_title.setAlignment(Qt.AlignCenter)
        el.addWidget(self.empty_title)
        self.empty_text = label("", "Muted")
        self.empty_text.setAlignment(Qt.AlignCenter)
        self.empty_text.setWordWrap(True)
        el.addWidget(self.empty_text)
        row = QHBoxLayout()
        row.addStretch(1)
        empty_download = QPushButton("下载游戏")
        empty_download.setObjectName("Primary")
        empty_download.setCursor(Qt.PointingHandCursor)
        empty_download.clicked.connect(self._goto_download)
        row.addWidget(empty_download)
        empty_dir = QPushButton("选择游戏目录")
        empty_dir.setObjectName("Ghost")
        empty_dir.setCursor(Qt.PointingHandCursor)
        empty_dir.clicked.connect(self.pick_dir)
        row.addWidget(empty_dir)
        row.addStretch(1)
        el.addLayout(row)
        el.addStretch(1)
        rl.addWidget(self.empty_widget, 1)
        self.empty_widget.hide()

        self.tab_buttons[0].setChecked(True)
        self.tab_stack.setCurrentIndex(0)
        self.refresh()

    # ------------------------------------------------------------ 基础操作
    def refresh(self, select_id=None, all_items=None):
        if all_items is None:
            all_items = instances.list_all(include_hidden=True)
        self._all = all_items
        has_hidden = any(i.get("hidden") for i in all_items)
        self.hidden_check.blockSignals(True)
        self.hidden_check.setVisible(has_hidden)
        if not has_hidden:
            self.show_hidden = False
        self.hidden_check.setChecked(self.show_hidden)
        self.hidden_check.blockSignals(False)
        self._last_show_hidden = self.show_hidden
        visible = [i for i in all_items if self.show_hidden or not i.get("hidden")]
        self.count_label.setText(f"{len(visible)} 个")
        self.path_label.setText(str(cfg.game_dir))
        self.path_label.setToolTip(str(cfg.game_dir))
        ids = {i["id"] for i in visible}
        wanted = select_id or self.current_id or str(cfg.get("last_version") or "")
        if wanted not in ids:
            wanted = visible[0]["id"] if visible else ""
        changed = False
        if wanted and wanted != str(cfg.get("last_version") or ""):
            try:
                instances.set_current(wanted)
                changed = True
            except Exception:
                pass
        self.current_id = wanted
        self._build_list(visible)
        if self.current_id:
            self._inst = instances.get(self.current_id) or {}
            self._show_instance()
        else:
            self._inst = {}
            self._show_empty()
        if changed:
            try:
                self.win.home.refresh()
            except Exception:
                pass

    def refresh_from_nav(self):
        """切回实例页时走轻量检查：数据没变就不重建整页卡片和标签页。"""
        all_items = instances.list_all(include_hidden=True)
        visible = [i for i in all_items if self.show_hidden or not i.get("hidden")]
        ids = {i["id"] for i in visible}
        wanted = self.current_id or str(cfg.get("last_version") or "")
        if wanted not in ids:
            wanted = visible[0]["id"] if visible else ""
        if (all_items == getattr(self, "_all", None)
                and wanted == self.current_id
                and self.show_hidden == getattr(self, "_last_show_hidden", self.show_hidden)):
            for key, card in self._cards.items():
                card.set_selected(key == self.current_id)
            return
        self.refresh(all_items=all_items)

    def _build_list(self, visible):
        _clear_layout(self.list_lay)
        self._cards = {}
        if not visible:
            empty = label("还没有可见的版本", "Muted")
            empty.setWordWrap(True)
            self.list_lay.addWidget(empty)
            self.list_lay.addStretch(1)
            return
        favs = [i for i in visible if i.get("favorite")]
        rest = [i for i in visible if not i.get("favorite")]
        if favs:
            self.list_lay.addWidget(self._section_label("收藏夹"))
            for it in favs:
                self._add_list_card(it)
        if rest:
            if favs:
                self.list_lay.addWidget(self._section_label("全部版本"))
            for it in rest:
                self._add_list_card(it)
        self.list_lay.addStretch(1)

    @staticmethod
    def _section_label(text):
        lb = label(text, "MutedSm")
        lb.setStyleSheet(f"color:{MUTED}; font-size:10px;")
        return lb

    def _add_list_card(self, inst):
        card = InstanceCard(inst, selected=(inst.get("id") == self.current_id))
        card.clicked.connect(self.select_instance)
        card.star_clicked.connect(self.toggle_favorite)
        self.list_lay.addWidget(card)
        self._cards[inst["id"]] = card

    def _show_instance(self):
        inst = self._inst or {}
        self.empty_widget.hide()
        self.head_widget.show()
        self.body_widget.show()
        self.head_icon.set_instance(inst)
        self.title_lbl.setText(inst.get("name") or inst.get("id") or "")
        self.info_lbl.setText(_instance_info(inst))
        _clear_layout(self.badge_layout)
        kind = KIND_NAMES.get(inst.get("kind"), "正式版")
        self.badge_layout.addWidget(Badge(kind, "gray"))
        if inst.get("loader_label"):
            self.badge_layout.addWidget(Badge(inst["loader_label"], "pink"))
        if inst.get("favorite"):
            self.badge_layout.addWidget(Badge("已收藏", "pink"))
        if inst.get("hidden"):
            self.badge_layout.addWidget(Badge("已隐藏", "gray"))
        self.badge_layout.addStretch(1)
        self._dirty = set(range(len(TABS)))
        self.set_tab(self.tab_index, _force=True)
        self.tab_stack.setCurrentIndex(self.tab_index)

    def _show_empty(self):
        self.head_widget.hide()
        self.body_widget.hide()
        if self._all and not self.show_hidden:
            self.empty_title.setText("版本都被隐藏了")
            self.empty_text.setText(
                "当前游戏目录里有版本，但都被隐藏。\n"
                "勾选左侧「显示隐藏版本」即可查看。")
        else:
            self.empty_title.setText("无可用版本")
            self.empty_text.setText(
                "当前游戏目录里没有找到已安装的版本。\n"
                "可以到「版本」页下载游戏，或选择一个已有的 .minecraft 文件夹。")
        self.empty_widget.show()

    def _goto_download(self):
        try:
            self.win.goto_page(self.win.stack.indexOf(self.win.download))
        except Exception:
            pass

    # ------------------------------------------------------------ 左侧动作
    def select_instance(self, iid):
        if not iid or iid == self.current_id:
            return
        inst = instances.set_current(iid)
        if not inst:
            return
        self.current_id = iid
        self._inst = inst
        for k, card in self._cards.items():
            card.set_selected(k == iid)
        self._show_instance()
        try:
            self.win.home.refresh()
        except Exception:
            pass

    def toggle_favorite(self, iid):
        if not iid:
            return
        inst = instances.get(iid)
        if not inst:
            return
        instances.update(iid, favorite=not inst.get("favorite"))
        QTimer.singleShot(0, lambda: self.refresh(select_id=self.current_id))

    def _toggle_hidden(self, on):
        self.show_hidden = bool(on)
        self.refresh(select_id=self.current_id)

    def pick_dir(self):
        from .gamedir_dialog import pick_game_dir
        path = pick_game_dir(self.win)
        if not path:
            return
        cfg["last_version"] = ""
        try:
            cfg.save()
        except Exception:
            pass
        self.current_id = ""
        self._schedule_refresh()

    def _schedule_refresh(self, select_id=None, home=True):
        def run():
            if home:
                try:
                    self.win.home.refresh()
                except Exception:
                    pass
            self.refresh(select_id=select_id)
        QTimer.singleShot(0, run)

    # ------------------------------------------------------------ 标签页
    def set_tab(self, index, _force=False):
        if index < 0 or index >= len(TABS):
            return
        self.tab_index = index
        for i, b in enumerate(self.tab_buttons):
            b.setChecked(i == index)
        if self.current_id:
            self._ensure_tab(index)
        self.tab_stack.setCurrentIndex(index)

    def retheme(self):
        """主题切换后刷新标签图标并重建当前标签，避免残留旧强调色。"""
        try:
            for i, b in enumerate(self.tab_buttons):
                b.setIcon(make_icon(self.tab_icons[i],
                                    PRIMARY_DARK if b.isChecked() else "#8B95A3", 15))
            if hasattr(self, "dir_btn"):
                self.dir_btn.setIcon(make_icon("folder", PRIMARY_DARK, 15))
            self._dirty = set(range(len(TABS)))
            self.refresh(select_id=self.current_id)
        except Exception:
            pass

    def _ensure_tab(self, index):
        if not self.current_id or index not in self._dirty:
            return
        self._dirty.discard(index)
        page = self.tab_stack.widget(index)
        lay = page._lay
        _clear_layout(lay)
        inst = instances.get(self.current_id) or self._inst or {}
        try:
            if index == 0:
                self._build_overview(lay, inst)
            elif index == 1:
                self._build_settings(lay, inst)
            elif index == 2:
                self._build_mods(lay, inst)
            elif index == 3:
                self._build_export(lay, inst)
            else:
                self._build_saves(lay, inst)
        except Exception as e:  # noqa: BLE001
            lay.addWidget(label(f"加载失败：{e}", "Muted", wrap=True))
        lay.addStretch(1)

    @staticmethod
    def _card(title=""):
        card = Card(radius=14)
        box = QVBoxLayout(card)
        box.setContentsMargins(14, 12, 14, 12)
        box.setSpacing(8)
        if title:
            box.addWidget(label(title, "H3"))
        return card, box

    @staticmethod
    def _button_grid(buttons, columns=2):
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        for i, b in enumerate(buttons):
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            grid.addWidget(b, i // columns, i % columns)
        for c in range(columns):
            grid.setColumnStretch(c, 1)
        return grid

    # ------------------------------------------------------------ 概览
    def _build_overview(self, lay, inst):
        note = str(inst.get("note") or "").strip()
        card, box = self._card("版本信息")
        desc = label(note or "没有填写版本描述", "MutedSm", wrap=True)
        if not note:
            desc.setStyleSheet(f"color:{MUTED};")
        box.addWidget(desc)
        path_lbl = label(str(inst.get("path_version") or ""), "MutedSm", wrap=True)
        path_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        box.addWidget(path_lbl)
        lay.addWidget(card)

        # 个性化
        card, box = self._card("个性化")
        icon_row = QHBoxLayout()
        icon_row.setSpacing(8)
        icon = IconView(44)
        icon.set_instance(inst)
        icon_row.addWidget(icon)
        pick = QPushButton("选择图片")
        pick.setObjectName("Ghost")
        pick.setCursor(Qt.PointingHandCursor)
        pick.clicked.connect(self.pick_icon)
        icon_row.addWidget(pick)
        reset = QPushButton("恢复默认")
        reset.setObjectName("Ghost")
        reset.setCursor(Qt.PointingHandCursor)
        reset.setEnabled(bool(inst.get("icon")))
        reset.clicked.connect(self.reset_icon)
        icon_row.addWidget(reset)
        icon_row.addStretch(1)
        box.addLayout(icon_row)

        class_row = QHBoxLayout()
        class_row.setSpacing(8)
        class_row.addWidget(label("分类", "Muted"))
        self.hide_combo = QComboBox()
        self.hide_combo.addItem("自动（在列表中显示）", False)
        self.hide_combo.addItem("从版本列表中隐藏", True)
        self.hide_combo.setCurrentIndex(1 if inst.get("hidden") else 0)
        self.hide_combo.currentIndexChanged.connect(self._on_hide_changed)
        class_row.addWidget(self.hide_combo, 1)
        box.addLayout(class_row)

        rename = QPushButton("修改版本名")
        rename.setObjectName("Ghost")
        rename.setCursor(Qt.PointingHandCursor)
        rename.clicked.connect(self.rename_current)
        desc_btn = QPushButton("修改版本描述")
        desc_btn.setObjectName("Ghost")
        desc_btn.setCursor(Qt.PointingHandCursor)
        desc_btn.clicked.connect(self.edit_note)
        fav = QPushButton("取消收藏" if inst.get("favorite") else "加入收藏夹")
        fav.setObjectName("Ghost")
        fav.setCursor(Qt.PointingHandCursor)
        fav.clicked.connect(lambda: self.toggle_favorite(self.current_id))
        box.addLayout(self._button_grid([rename, desc_btn, fav]))
        lay.addWidget(card)

        # 快捷方式
        card, box = self._card("快捷方式")
        ver_btn = QPushButton("版本文件夹")
        ver_btn.setObjectName("Ghost")
        ver_btn.setCursor(Qt.PointingHandCursor)
        ver_btn.setIcon(make_icon("folder", PRIMARY_DARK, 14))
        ver_btn.clicked.connect(self.open_version_dir)
        saves_btn = QPushButton("存档文件夹")
        saves_btn.setObjectName("Ghost")
        saves_btn.setCursor(Qt.PointingHandCursor)
        saves_btn.setIcon(make_icon("folder", PRIMARY_DARK, 14))
        saves_btn.clicked.connect(lambda: self._open_sub("saves"))
        mods_btn = QPushButton("Mod 文件夹")
        mods_btn.setObjectName("Ghost")
        mods_btn.setCursor(Qt.PointingHandCursor)
        mods_btn.setIcon(make_icon("folder", PRIMARY_DARK, 14))
        mods_btn.clicked.connect(self.open_mods_dir)
        buttons = [ver_btn, saves_btn]
        if inst.get("loader"):
            buttons.append(mods_btn)
        box.addLayout(self._button_grid(buttons))
        lay.addWidget(card)

        # 高级管理（对应 PCL 的「导出启动脚本 / 补全文件 / 删除版本」）
        card, box = self._card("高级管理")
        json_btn = QPushButton("打开版本 JSON")
        json_btn.setObjectName("Ghost")
        json_btn.setCursor(Qt.PointingHandCursor)
        json_btn.clicked.connect(self.open_version_json)
        script_btn = QPushButton("导出启动脚本")
        script_btn.setObjectName("Ghost")
        script_btn.setCursor(Qt.PointingHandCursor)
        script_btn.setToolTip("生成可直接运行的启动脚本；内含当前账号令牌，请勿分享。")
        script_btn.clicked.connect(self.export_launch_script)
        repair_btn = QPushButton("补全文件")
        repair_btn.setObjectName("Ghost")
        repair_btn.setCursor(Qt.PointingHandCursor)
        repair_btn.clicked.connect(self.repair_current)
        delete_btn = QPushButton("删除版本")
        delete_btn.setObjectName("Ghost")
        delete_btn.setCursor(Qt.PointingHandCursor)
        delete_btn.setStyleSheet(f"color:{DANGER};")
        delete_btn.clicked.connect(self.delete_current)
        box.addLayout(self._button_grid([json_btn, script_btn, repair_btn,
                                        delete_btn]))
        lay.addWidget(card)

    def _on_hide_changed(self, _index):
        if not self.current_id:
            return
        hidden = bool(self.hide_combo.currentData())
        instances.update(self.current_id, hidden=hidden)
        self._schedule_refresh(select_id=self.current_id)

    def pick_icon(self):
        if not self.current_id:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "选择版本图标", "",
            "图片 (*.png *.jpg *.jpeg *.webp *.ico);;所有文件 (*.*)")
        if not path:
            return
        try:
            instances.set_icon(self.current_id, path)
        except Exception as e:  # noqa: BLE001
            self.win.show_toast("设置图标失败", str(e)[:80])
            return
        self._schedule_refresh(select_id=self.current_id, home=False)

    def reset_icon(self):
        if not self.current_id:
            return
        try:
            instances.set_icon(self.current_id, "")
        except Exception as e:  # noqa: BLE001
            self.win.show_toast("恢复图标失败", str(e)[:80])
            return
        self._schedule_refresh(select_id=self.current_id, home=False)

    def rename_current(self):
        if not self.current_id:
            return
        old = self.current_id
        new, ok = QInputDialog.getText(self, "修改版本名",
                                       "新的版本名（将同时重命名版本文件夹）：",
                                       text=old)
        if not ok:
            return
        new = str(new or "").strip()
        if not new or new == old:
            return
        try:
            inst = instances.rename(old, new)
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "修改版本名失败", str(e))
            return
        self.current_id = str(inst.get("id") or new)
        self._schedule_refresh(select_id=self.current_id)

    def edit_note(self):
        if not self.current_id:
            return
        inst = instances.get(self.current_id) or {}
        text, ok = QInputDialog.getText(self, "修改版本描述",
                                        "留空则使用默认描述：",
                                        text=str(inst.get("note") or ""))
        if not ok:
            return
        instances.update(self.current_id, note=str(text or "").strip())
        self._schedule_refresh(select_id=self.current_id, home=False)

    def open_version_dir(self):
        if not self.current_id:
            return
        inst = self._inst or {}
        p = Path(inst.get("path_version") or "")
        if not p.exists():
            self.win.show_toast("版本目录不存在", str(p))
            return
        if not open_path(p):
            self.win.show_toast("打不开目录", str(p))

    def _open_sub(self, kind):
        if not self.current_id:
            return
        inst = instances.get(self.current_id) or self._inst or {}
        try:
            p = instances.dir_for(inst, kind)
        except Exception as e:  # noqa: BLE001
            self.win.show_toast("打不开目录", str(e))
            return
        if not open_path(p):
            self.win.show_toast("打不开目录", str(p))

    def open_mods_dir(self):
        if not self.current_id:
            return
        inst = instances.get(self.current_id) or self._inst or {}
        try:
            p = instances.mods_dir(inst)
        except Exception as e:  # noqa: BLE001
            self.win.show_toast("打不开目录", str(e))
            return
        if not open_path(p):
            self.win.show_toast("打不开目录", str(p))

    def open_version_json(self):
        if not self.current_id:
            return
        inst = instances.get(self.current_id) or self._inst or {}
        jf = Path(inst.get("path_json") or "")
        if not jf.exists():
            self.win.show_toast("版本 JSON 不存在", str(jf))
            return
        if not open_path(jf):
            self.win.show_toast("打不开版本 JSON", str(jf))

    def delete_current(self):
        if not self.current_id:
            return
        if launch_api.current_proc() is not None:
            QMessageBox.information(self, "先关闭游戏",
                                    "游戏正在运行，请先关闭游戏再删除版本。")
            return
        iid = self.current_id
        ok = QMessageBox.question(
            self, "删除版本",
            f"确定删除版本「{iid}」及其全部文件吗？\n此操作不可撤销。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if ok != QMessageBox.Yes:
            return
        try:
            instances.delete(iid)
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "删除版本失败", str(e))
            return
        self.current_id = ""
        self.win.show_toast("已删除版本", iid)
        self._schedule_refresh()

    def repair_current(self):
        if not self.current_id:
            return
        iid = self.current_id
        if iid in self._repairing:
            return
        inst = instances.get(iid) or self._inst or {}
        vdir = Path(inst.get("path_version") or "")
        game_root = vdir.parent.parent if vdir else Path(cfg.game_dir)
        key = f"repair-{iid}"
        self._repairing.add(iid)

        def work(sig):
            return install.repair_version(
                iid, on_log=log_to(sig), on_progress=progress_to(sig),
                use_mirror=bool(cfg.get("use_mirror", True)),
                game_dir=str(game_root))

        self.win.downloads.start(
            f"补全版本文件 · {iid}", work, kind="repair",
            subtitle=str(game_root),
            on_done=lambda _r, i=iid, k=key: self._repair_done(i, k),
            on_error=lambda msg, i=iid, k=key: self._repair_fail(i, k, msg))

    def _append_log(self, text):
        try:
            self.win.home.append_log(text)
        except Exception:
            pass

    def _progress_toast(self, key, title, pct, text=""):
        try:
            self.win.progress_toast(key, title, f"{int(pct)}%  {text}".strip())
        except Exception:
            pass

    def _repair_done(self, iid, key):
        self._repairing.discard(iid)
        try:
            self.win.finish_progress(key, "补全完成")
        except Exception:
            pass
        try:
            self.win.show_toast("补全完成", iid)
        except Exception:
            pass
        if self.current_id == iid:
            QTimer.singleShot(0, lambda: self.refresh(select_id=self.current_id))

    def _repair_fail(self, iid, key, msg):
        self._repairing.discard(iid)
        try:
            self.win.finish_progress(key, "补全失败：" + str(msg)[:60], seconds=6)
        except Exception:
            pass
        try:
            self.win.show_toast("补全失败", str(msg).splitlines()[0][:90])
        except Exception:
            pass

    def export_launch_script(self):
        if not self.current_id:
            return
        inst = instances.get(self.current_id) or self._inst or {}
        try:
            cmd, _vj = launch_api.build_command(self.current_id)
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "无法生成启动命令", str(e))
            return
        if os.name == "nt":
            ext, flt = ".bat", "Windows 启动脚本 (*.bat)"
        elif IS_MAC:
            ext, flt = ".command", "Shell 脚本 (*.command)"
        else:
            ext, flt = ".sh", "Shell 脚本 (*.sh)"
        default_dir = Path.home() / "Desktop"
        if not default_dir.is_dir():
            default_dir = Path.home()
        default = default_dir / f"启动-{_safe_name(self.current_id)}{ext}"
        path, _ = QFileDialog.getSaveFileName(self, "导出启动脚本（含登录令牌）",
                                              str(default), flt)
        if not path:
            return
        if not path.lower().endswith(ext):
            path += ext
        cwd = instances.instance_dir(inst)
        if os.name == "nt":
            body = f"cd /d {subprocess.list2cmdline([str(cwd)])}\r\n"
            body += subprocess.list2cmdline(cmd) + "\r\npause\r\n"
            try:
                Path(path).write_text("@echo off\r\n" + body, encoding="mbcs")
            except (UnicodeEncodeError, LookupError):
                Path(path).write_text("@echo off\r\nchcp 65001 >nul\r\n" + body,
                                      encoding="utf-8")
            if len(subprocess.list2cmdline(cmd)) > 7800:
                QMessageBox.information(
                    self, "启动脚本较长",
                    "这个版本的启动参数很长，超出 Windows cmd 的命令行长度限制时"
                    "脚本可能无法运行。")
        else:
            cwd_q = shlex.quote(str(cwd))
            command = shlex.join([str(x) for x in cmd])
            text = f"#!/bin/sh\ncd {cwd_q} || exit 1\nexec {command}\n"
            Path(path).write_text(text, encoding="utf-8")
            try:
                os.chmod(path, 0o755)
            except Exception:
                pass
        self.win.show_toast("启动脚本已导出", str(path))

    # ------------------------------------------------------------ 设置
    def _build_settings(self, lay, inst):
        tip = label("这些设置只对该版本生效，不影响其他版本。", "MutedSm",
                    wrap=True)
        lay.addWidget(tip)

        # 启动选项
        card, box = self._card("启动选项")
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(1, 1)
        grid.addWidget(label("版本隔离", "Muted"), 0, 0)
        self.isolation_combo = QComboBox()
        self.isolation_combo.addItem("自动", "auto")
        self.isolation_combo.addItem("开启", "on")
        self.isolation_combo.addItem("关闭", "off")
        idx = self.isolation_combo.findData(str(inst.get("isolation") or "auto"))
        self.isolation_combo.setCurrentIndex(max(0, idx))
        self.isolation_combo.currentIndexChanged.connect(
            self._on_isolation_changed)
        grid.addWidget(self.isolation_combo, 0, 1)
        box.addLayout(grid)
        self.isolation_hint = label("", "MutedSm", wrap=True)
        box.addWidget(self.isolation_hint)
        self.indie_path_label = label("", "MutedSm", wrap=True)
        box.addWidget(self.indie_path_label)
        self._update_isolation_labels(inst)
        grid2 = QGridLayout()
        grid2.setHorizontalSpacing(10)
        grid2.setVerticalSpacing(8)
        grid2.setColumnStretch(1, 1)
        grid2.addWidget(label("游戏 Java", "Muted"), 0, 0)
        self.java_combo = QComboBox()
        self._populate_java_combo(self.java_combo, str(inst.get("java") or ""))
        self.java_combo.currentIndexChanged.connect(self._on_java_changed)
        grid2.addWidget(self.java_combo, 0, 1)
        box.addLayout(grid2)
        lay.addWidget(card)
        if not self._javas and not self._java_loading:
            self._start_java_scan()

        # 游戏内存
        card, box = self._card("游戏内存")
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(1, 1)
        grid.addWidget(label("内存分配", "Muted"), 0, 0)
        self.mem_mode = QComboBox()
        self.mem_mode.addItem("跟随全局设置", 0)
        self.mem_mode.addItem("自定义", 1)
        custom = int(inst.get("memory_mb") or 0) > 0
        self.mem_mode.setCurrentIndex(1 if custom else 0)
        grid.addWidget(self.mem_mode, 0, 1)
        self.mem_slider = QSlider(Qt.Horizontal)
        self.mem_slider.setSingleStep(512)
        self.mem_slider.setPageStep(1024)
        total = 0.0
        try:
            total = float((sysinfo.memory() or {}).get("total") or 0.0)
        except Exception:
            total = 0.0
        max_mb = int(total * 1024) if total > 0 else 32768
        max_mb = max(2048, min(65536, (max_mb // 512) * 512))
        self.mem_slider.setRange(1024, max_mb)
        val = int(inst.get("memory_mb") or cfg.get("memory_mb") or 4096)
        self.mem_slider.setValue(max(1024, min(max_mb, val)))
        self.mem_slider.setEnabled(custom)
        self.mem_slider.valueChanged.connect(self._on_mem_slider)
        grid.addWidget(self.mem_slider, 1, 0, 1, 2)
        box.addLayout(grid)
        self.mem_value = label("", "H3")
        box.addWidget(self.mem_value)
        self.mem_hint = label("", "MutedSm", wrap=True)
        box.addWidget(self.mem_hint)
        self._update_mem_labels()
        self.mem_mode.currentIndexChanged.connect(self._on_mem_mode)
        opt_grid = QGridLayout()
        opt_grid.setHorizontalSpacing(10)
        opt_grid.setVerticalSpacing(8)
        opt_grid.setColumnStretch(1, 1)
        opt_grid.addWidget(label("启动前内存优化", "Muted"), 0, 0)
        self.mem_opt_combo = QComboBox()
        self.mem_opt_combo.addItem("跟随全局设置", 0)
        self.mem_opt_combo.addItem("开启", 1)
        self.mem_opt_combo.addItem("关闭", 2)
        mo = inst.get("memory_optimize")
        if mo is None:
            self.mem_opt_combo.setCurrentIndex(0)
        else:
            self.mem_opt_combo.setCurrentIndex(1 if mo else 2)
        self.mem_opt_combo.currentIndexChanged.connect(self._on_mem_opt_mode)
        opt_grid.addWidget(self.mem_opt_combo, 0, 1)
        box.addLayout(opt_grid)
        lay.addWidget(card)

        # 服务器
        card, box = self._card("服务器")
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(1, 1)
        grid.addWidget(label("自动进入服务器", "Muted"), 0, 0)
        self.server_edit = QLineEdit(str(inst.get("server") or ""))
        self.server_edit.setPlaceholderText("例如 1.2.3.4:25565，留空则不自动进入")
        self.server_edit.setToolTip("启动游戏后自动连接这个服务器；用冒号分隔端口。")
        self.server_edit.editingFinished.connect(self._on_server_changed)
        grid.addWidget(self.server_edit, 0, 1)
        box.addLayout(grid)
        box.addWidget(label("使用游戏自带的自动连接参数：高版本走 quickPlay，低版本走 --server / --port。",
                            "MutedSm", wrap=True))
        lay.addWidget(card)

        # 高级选项
        card, box = self._card("高级选项")
        box.addWidget(label("附加 JVM 参数", "Muted"))
        self.jvm_edit = QLineEdit(str(inst.get("jvm_args") or ""))
        self.jvm_edit.setPlaceholderText("例如 -XX:+UseZGC")
        self.jvm_edit.editingFinished.connect(self._on_advance_changed)
        box.addWidget(self.jvm_edit)
        box.addWidget(label("附加游戏参数", "Muted"))
        self.game_edit = QLineEdit(str(inst.get("game_args") or ""))
        self.game_edit.setPlaceholderText("例如 --width 1280 --height 720")
        self.game_edit.editingFinished.connect(self._on_advance_changed)
        box.addWidget(self.game_edit)
        lay.addWidget(card)

        row = QHBoxLayout()
        row.setSpacing(8)
        reset = QPushButton("初始化设置")
        reset.setObjectName("Ghost")
        reset.setCursor(Qt.PointingHandCursor)
        reset.clicked.connect(self.reset_settings)
        row.addWidget(reset)
        self.settings_status = label("所有改动自动保存", "MutedSm")
        row.addWidget(self.settings_status, 1)
        lay.addLayout(row)

    def _update_isolation_labels(self, inst):
        mode = str((inst or {}).get("isolation") or "auto")
        hints = {
            "auto": "自动：版本目录里已有 mods / saves / options.txt 等独立内容时启用隔离。",
            "on": "开启：Mod、存档、配置都放在这个版本的文件夹里。",
            "off": "关闭：与游戏根目录共用 mods、saves、config。",
        }
        hint = hints.get(mode, hints["auto"])
        try:
            self.isolation_hint.setText(hint)
            p = instances.instance_dir(inst) if inst else ""
            self.indie_path_label.setText("实际游戏目录：" + str(p))
        except RuntimeError:
            pass

    def _save_meta(self, **kw):
        if not self.current_id:
            return False
        try:
            inst = instances.update(self.current_id, **kw)
        except Exception as e:  # noqa: BLE001
            self.win.show_toast("保存设置失败", str(e)[:80])
            return False
        if inst:
            self._inst = inst
        try:
            self.settings_status.setText("已保存")
        except RuntimeError:
            pass
        return True

    def _on_isolation_changed(self, _index):
        if not self.current_id:
            return
        mode = self.isolation_combo.currentData() or "auto"
        if not self._save_meta(isolation=mode):
            return
        inst = instances.get(self.current_id) or self._inst
        self._update_isolation_labels(inst)
        # 概览里的快捷方式、Mod 页、导出页都依赖版本隔离后的目录
        self._dirty.update(set(range(len(TABS))))

    def _populate_java_combo(self, combo, selected):
        combo.blockSignals(True)
        combo.clear()
        combo.addItem("自动选择（按版本要求）", "")
        for j in self._javas:
            exe = str(j.get("exe") or "")
            major = j.get("major")
            label_txt = f"Java {major} · {exe}"
            combo.addItem(label_txt, exe)
            combo.setItemData(combo.count() - 1, exe, Qt.ToolTipRole)
        selected = str(selected or "").strip()
        if selected and combo.findData(selected) < 0:
            combo.addItem(f"自定义 · {selected}", selected)
        idx = combo.findData(selected)
        combo.setCurrentIndex(idx if idx >= 0 else 0)
        combo.blockSignals(False)

    def _start_java_scan(self):
        if self._java_loading:
            return
        self._java_loading = True
        job = run_job(lambda sig: java_api.detect_javas())
        job.signals.done.connect(self._java_scan_done)
        job.signals.error.connect(self._java_scan_error)

    def _java_scan_done(self, javas):
        self._java_loading = False
        self._javas = list(javas or [])
        combo = getattr(self, "java_combo", None)
        if combo is None:
            return
        try:
            current = combo.currentData() or ""
            self._populate_java_combo(combo, current)
        except RuntimeError:
            pass

    def _java_scan_error(self, _msg):
        self._java_loading = False

    def _on_java_changed(self, _index):
        if not self.current_id:
            return
        self._save_meta(java=str(self.java_combo.currentData() or ""))

    def _update_mem_labels(self):
        try:
            mode = self.mem_mode.currentData()
            if mode == 0:
                self.mem_value.setText("跟随全局：" + _fmt_mb(cfg.get("memory_mb", 4096)))
            else:
                self.mem_value.setText("自定义：" + _fmt_mb(self.mem_slider.value()))
            self.mem_hint.setText(
                f"本机内存约 {self._total_gb:.1f} GB（滑块范围 1.0–"
                f"{_fmt_mb(self.mem_slider.maximum())}）。")
        except RuntimeError:
            pass

    def _on_mem_mode(self, _index):
        if not self.current_id:
            return
        custom = self.mem_mode.currentData() == 1
        self.mem_slider.setEnabled(custom)
        self._update_mem_labels()
        self._save_meta(memory_mb=self.mem_slider.value() if custom else 0)

    def _on_mem_slider(self, _value):
        self._update_mem_labels()
        if not self.current_id:
            return
        try:
            if self.mem_mode.currentData() == 1:
                self._save_meta(memory_mb=int(self.mem_slider.value()))
        except RuntimeError:
            pass

    def _on_mem_opt_mode(self, _index):
        if not self.current_id:
            return
        try:
            mode = int(self.mem_opt_combo.currentData())
        except Exception:
            mode = 0
        self._save_meta(memory_optimize={0: None, 1: True, 2: False}.get(mode))

    @property
    def _total_gb(self):
        try:
            return float((sysinfo.memory() or {}).get("total") or 0.0)
        except Exception:
            return 0.0

    def _on_server_changed(self):
        if not self.current_id:
            return
        self._save_meta(server=self.server_edit.text().strip())

    def _on_advance_changed(self):
        if not self.current_id:
            return
        self._save_meta(jvm_args=self.jvm_edit.text().strip(),
                        game_args=self.game_edit.text().strip())

    def reset_settings(self):
        if not self.current_id:
            return
        ok = QMessageBox.question(
            self, "初始化设置",
            "将把该版本的版本隔离、Java、内存、附加参数与自动进入服务器设置"
            "重置为默认。\n不会删除存档、Mod、自定义图标或版本描述。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if ok != QMessageBox.Yes:
            return
        instances.update(self.current_id, isolation="auto", java="",
                         memory_mb=0, jvm_args="", game_args="", server="",
                         memory_optimize=None)
        self._dirty = set(range(len(TABS)))
        QTimer.singleShot(0, lambda: self.set_tab(self.tab_index, _force=True))
        self.win.show_toast("已初始化版本设置", self.current_id)

    # ------------------------------------------------------------ Mod 管理
    def _build_mods(self, lay, inst):
        if not inst.get("loader"):
            card, box = self._card("Mod 管理")
            box.addWidget(label("这个版本没有 Mod 加载器", "H3"))
            box.addWidget(label(
                "当前版本没有检测到 Fabric / Quilt / Forge / NeoForge 加载器，"
                "所以不需要管理 Mod。可以到「版本」页下载一个带加载器的版本。",
                "MutedSm", wrap=True))
            lay.addWidget(card)
            return

        # 工具栏
        card, box = self._card("")
        self._mod_search_edit = QLineEdit()
        self._mod_search_edit.setPlaceholderText("搜索 Mod 名称 / 文件名 / 描述")
        self._mod_search_edit.setClearButtonEnabled(True)
        self._mod_search_edit.textChanged.connect(self._fill_mod_rows)
        box.addWidget(self._mod_search_edit)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(label("筛选", "Muted"))
        self._mod_filter_combo = QComboBox()
        self._mod_filter_combo.addItem("全部", "all")
        self._mod_filter_combo.addItem("已启用", "enabled")
        self._mod_filter_combo.addItem("已禁用", "disabled")
        self._mod_filter_combo.currentIndexChanged.connect(self._fill_mod_rows)
        row.addWidget(self._mod_filter_combo, 1)
        box.addLayout(row)
        open_btn = QPushButton("打开文件夹")
        open_btn.setObjectName("Ghost")
        open_btn.setCursor(Qt.PointingHandCursor)
        open_btn.clicked.connect(self.open_mods_dir)
        install_btn = QPushButton("从文件安装")
        install_btn.setObjectName("Ghost")
        install_btn.setCursor(Qt.PointingHandCursor)
        install_btn.clicked.connect(self.install_mod_files)
        download_btn = QPushButton("下载新 Mod")
        download_btn.setObjectName("Ghost")
        download_btn.setCursor(Qt.PointingHandCursor)
        download_btn.clicked.connect(self._goto_download_mods)
        refresh_btn = QPushButton("刷新列表")
        refresh_btn.setObjectName("Ghost")
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.clicked.connect(self._fill_mod_rows)
        box.addLayout(self._button_grid([open_btn, install_btn, download_btn,
                                        refresh_btn]))
        self._mod_count_label = label("", "MutedSm")
        box.addWidget(self._mod_count_label)
        box.addWidget(label(
            "取消勾选或点「禁用」会给 Mod 文件名加上 .jiamcl 后缀；启用时会自动去掉。",
            "MutedSm", wrap=True))
        lay.addWidget(card)

        self._mod_list_host = QWidget()
        self._mod_list_layout = QVBoxLayout(self._mod_list_host)
        self._mod_list_layout.setContentsMargins(0, 0, 0, 0)
        self._mod_list_layout.setSpacing(6)
        lay.addWidget(self._mod_list_host)
        self._fill_mod_rows()

    def _fill_mod_rows(self, *_args):
        if not self.current_id or self._mod_list_layout is None:
            return
        try:
            self._mod_list_layout.count()  # 确认底层 QObject 还活着
        except RuntimeError:
            return
        _clear_layout(self._mod_list_layout)
        inst = instances.get(self.current_id) or self._inst or {}
        mods = instances.mod_list(inst)
        enabled = sum(1 for m in mods if m.get("enabled"))
        disabled = len(mods) - enabled
        try:
            self._mod_count_label.setText(
                f"共 {len(mods)} 个 Mod · 启用 {enabled} / 禁用 {disabled}")
        except RuntimeError:
            pass
        try:
            query = self._mod_search_edit.text().strip().lower()
        except RuntimeError:
            query = ""
        try:
            mode = self._mod_filter_combo.currentData() or "all"
        except RuntimeError:
            mode = "all"
        shown = []
        for m in mods:
            if mode == "enabled" and not m.get("enabled"):
                continue
            if mode == "disabled" and m.get("enabled"):
                continue
            if query:
                hay = " ".join(str(m.get(k) or "") for k in
                               ("name", "file", "base", "desc", "id", "authors")
                               ).lower()
                if query not in hay:
                    continue
            shown.append(m)
        if not shown:
            msg = "还没有安装 Mod" if not mods else "没有符合条件的 Mod"
            self._mod_list_layout.addWidget(label(msg, "Muted", wrap=True))
            self._mod_list_layout.addStretch(1)
            return
        for m in shown:
            row = ModRow(m)
            row.toggle_requested.connect(self._on_mod_toggle)
            row.delete_requested.connect(self._on_mod_delete)
            self._mod_list_layout.addWidget(row)
        self._mod_list_layout.addStretch(1)

    def _goto_download_mods(self):
        try:
            self.win.goto_page(self.win.stack.indexOf(self.win.content))
            if hasattr(self.win.content, "switch"):
                self.win.content.switch(0)
        except Exception:
            pass

    def _on_mod_toggle(self, mod, enabled):
        if not self.current_id:
            return
        inst = instances.get(self.current_id) or self._inst or {}
        try:
            instances.set_mod_enabled(inst, mod.get("path"), enabled)
        except Exception as e:  # noqa: BLE001
            self.win.show_toast("修改 Mod 状态失败", str(e)[:90])
        QTimer.singleShot(0, self._fill_mod_rows)

    def _on_mod_delete(self, mod):
        name = mod.get("name") or mod.get("file") or ""
        ok = QMessageBox.question(
            self, "删除 Mod",
            f"确定删除「{name}」吗？\nMod 文件会被移除。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if ok != QMessageBox.Yes:
            QTimer.singleShot(0, self._fill_mod_rows)
            return
        try:
            instances.delete_mod(mod.get("path"))
        except Exception as e:  # noqa: BLE001
            self.win.show_toast("删除 Mod 失败", str(e)[:90])
        QTimer.singleShot(0, self._fill_mod_rows)

    def install_mod_files(self):
        if not self.current_id:
            return
        paths, _ = QFileDialog.getOpenFileNames(
            self, "选择 Mod 文件", "", "Mod 文件 (*.jar *.litemod);;所有文件 (*.*)")
        if not paths:
            return
        inst = instances.get(self.current_id) or self._inst or {}
        try:
            dests = instances.install_mod_files(inst, paths)
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "安装 Mod 失败", str(e))
            return
        self.win.show_toast("已安装 Mod", f"{len(dests)} 个文件")
        QTimer.singleShot(0, self._fill_mod_rows)

    # ------------------------------------------------------------ 导出
    # ------------------------------------------------------------ 存档管理
    def _build_saves(self, lay, inst):
        from .saves_view import SavesView
        view = SavesView(self.win, inst)
        self._saves_view = view
        lay.addWidget(view)
        pending = getattr(self, "_pending_save_preview", "")
        if pending:
            self._pending_save_preview = ""
            QTimer.singleShot(0, lambda p=str(pending): view.open_preview(p))

    def open_save_preview(self, iid, folder):
        """供首页最近存档卡片调用：定位版本 → 打开存档页 → 进入预览。"""
        if not iid or not folder:
            return
        if iid != self.current_id:
            self.refresh(select_id=iid)
        self._pending_save_preview = str(folder)
        self.set_tab(4)
        if self._pending_save_preview:
            v = getattr(self, "_saves_view", None)
            self._pending_save_preview = ""
            if v is not None:
                QTimer.singleShot(0, lambda p=str(folder): v.open_preview(p))

    def _build_export(self, lay, inst):
        hint = label(
            "导出的整合包是 Modrinth 的 .mrpack 格式：不包含游戏本体，"
            "其他支持 .mrpack 的启动器也可以导入它。", "MutedSm", wrap=True)
        lay.addWidget(hint)

        card, box = self._card("整合包信息")
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(1, 1)
        grid.addWidget(label("整合包名称", "Muted"), 0, 0)
        self.export_name = QLineEdit(str(inst.get("name") or ""))
        grid.addWidget(self.export_name, 0, 1)
        grid.addWidget(label("整合包版本", "Muted"), 1, 0)
        self.export_version = QLineEdit("1.0.0")
        grid.addWidget(self.export_version, 1, 1)
        box.addLayout(grid)
        mver = str(inst.get("version") or "")
        load = str(inst.get("loader_label") or "原版")
        lver = str(inst.get("loader_version") or "")
        box.addWidget(label(f"依赖：Minecraft {mver or '未知'} · "
                            f"{load}{(f' {lver}' if lver else '')}",
                            "MutedSm", wrap=True))
        lay.addWidget(card)

        card, box = self._card("导出内容")
        self._export_boxes = {}
        opts = [
            ("mods", "Mod（只导出已启用的）", True),
            ("disabled_mods", "已禁用的 Mod", False),
            ("config", "配置（config / defaultconfigs）", True),
            ("resourcepacks", "资源包", True),
            ("shaderpacks", "光影包", True),
            ("saves", "存档", False),
            ("options", "游戏设置（options.txt）", True),
        ]
        for key, text, default in opts:
            cb = QCheckBox(text)
            cb.setChecked(default)
            self._export_boxes[key] = cb
            box.addWidget(cb)
        lay.addWidget(card)

        self.export_btn = QPushButton("导出整合包…")
        self.export_btn.setObjectName("Primary")
        self.export_btn.setCursor(Qt.PointingHandCursor)
        self.export_btn.setFixedHeight(36)
        self.export_btn.clicked.connect(self.start_export)
        lay.addWidget(self.export_btn)
        self.export_bar = QProgressBar()
        self.export_bar.setRange(0, 100)
        self.export_bar.setFixedHeight(8)
        self.export_bar.hide()
        lay.addWidget(self.export_bar)
        self.export_status = label("", "MutedSm", wrap=True)
        lay.addWidget(self.export_status)

    def start_export(self):
        if not self.current_id or self._export_running:
            if self._export_running:
                self.win.show_toast("正在导出", "上一个整合包还在导出，请稍候")
            return
        inst = instances.get(self.current_id) or self._inst or {}
        options = {}
        try:
            for key, cb in self._export_boxes.items():
                options[key] = bool(cb.isChecked())
        except RuntimeError:
            return
        if not any(options.values()):
            self.win.show_toast("没有可导出的内容", "至少勾选一项")
            return
        name = self.export_name.text().strip() or str(inst.get("name") or "instance")
        version = self.export_version.text().strip() or "1.0.0"
        default_dir = Path.home() / "Desktop"
        if not default_dir.is_dir():
            default_dir = Path.home()
        default = default_dir / f"{_safe_name(name)}-{_safe_name(version)}.mrpack"
        path, _ = QFileDialog.getSaveFileName(
            self, "导出整合包", str(default), "Modrinth 整合包 (*.mrpack)")
        if not path:
            return
        if not path.lower().endswith(".mrpack"):
            path += ".mrpack"
        self._export_running = True
        try:
            self.export_btn.setEnabled(False)
            self.export_btn.setText("导出中…")
            self.export_bar.show()
            self.export_bar.setValue(0)
            self.export_status.setText("准备导出…")
        except RuntimeError:
            pass
        key = f"export-{self.current_id}"
        title = f"导出整合包 · {name}"
        self.win.progress_toast(key, title, "准备导出…")
        bar = self.export_bar
        status = self.export_status
        btn = self.export_btn

        def work(sig):
            return modpacks.export_instance(
                inst, path, name, version, options,
                on_progress=progress_to(sig), on_log=log_to(sig))

        job = run_job(work)

        def on_progress(pct, text=""):
            try:
                bar.setValue(int(pct))
                status.setText(f"{int(pct)}%  {text}".strip())
            except RuntimeError:
                pass
            try:
                self.win.progress_toast(key, title, f"{int(pct)}%  {text}".strip())
            except Exception:
                pass

        def done(res, dest=path):
            self._export_running = False
            try:
                bar.setValue(100)
                status.setText("已导出：" + str(dest))
                btn.setEnabled(True)
                btn.setText("导出整合包…")
            except RuntimeError:
                pass
            try:
                self.win.finish_progress(key, "导出完成")
                self.win.show_toast("导出完成", str(dest))
            except Exception:
                pass

        def failed(msg):
            self._export_running = False
            try:
                status.setText("导出失败：" + str(msg).splitlines()[0][:120])
                btn.setEnabled(True)
                btn.setText("导出整合包…")
            except RuntimeError:
                pass
            try:
                self.win.finish_progress(key, "导出失败：" + str(msg)[:60], seconds=6)
            except Exception:
                pass

        job.signals.log.connect(self._append_log)
        job.signals.progress.connect(on_progress)
        job.signals.done.connect(done)
        job.signals.error.connect(failed)
