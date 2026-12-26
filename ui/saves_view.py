"""实例页的「存档」标签：只读存档预览、备份、打开目录与删除。

UI 仿 PCL-Living-Fork 存档管理：卡片网格列出每个世界（icon.png + 元数据），
点开后进入第三级的存档预览页（MotionStack 做原生感转场）。
"""
import shutil
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QSizePolicy, QVBoxLayout, QWidget)

from core import saves
from core.plat import open_path
from .motion import MotionStack
from .theme import Card, MUTED, PRIMARY, PRIMARY_DARK, label, make_icon
from .workers import run_job


def _human_size(n):
    try:
        n = float(n or 0)
    except Exception:
        n = 0
    if n >= 1024 ** 3:
        return f"{n / 1024 ** 3:.2f} GB"
    if n >= 1024 ** 2:
        return f"{n / 1024 ** 2:.1f} MB"
    if n >= 1024:
        return f"{n / 1024:.0f} KB"
    return f"{int(n)} B"


def _rounded_icon(path, size=64, radius=10):
    pm = QPixmap(str(path or ""))
    if pm.isNull():
        return QPixmap()
    pm = pm.scaled(size * 2, size * 2, Qt.KeepAspectRatioByExpanding,
                   Qt.SmoothTransformation)
    # 居中裁切
    x = max(0, (pm.width() - size * 2) // 2)
    y = max(0, (pm.height() - size * 2) // 2)
    pm = pm.copy(x, y, size * 2, size * 2)
    out = QPixmap(size, size)
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.Antialiasing)
    path2 = QPainterPath()
    path2.addRoundedRect(0, 0, size, size, radius, radius)
    p.setClipPath(path2)
    p.drawPixmap(0, 0, pm.scaled(size, size, Qt.IgnoreAspectRatio,
                                 Qt.SmoothTransformation))
    p.end()
    return out


def _save_icon(save, size=64):
    pm = _rounded_icon(save.get("icon_path"), size, max(8, size // 7))
    if not pm.isNull():
        return pm
    # 没有 icon.png 的世界用带名字首字母的色块，不让卡片空着
    from .home_widgets import version_tile
    return version_tile(save.get("name") or save.get("folder") or "MC", size)


def _clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.deleteLater()
        else:
            sub = item.layout()
            if sub is not None:
                _clear_layout(sub)


class SaveCard(Card):
    clicked = Signal(str)

    def __init__(self, save):
        super().__init__(radius=13)
        self.folder = save.get("folder") or ""
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(90)
        self.setToolTip("点击预览存档：" + (save.get("name") or ""))
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(12)
        icon = QLabel()
        icon.setFixedSize(64, 64)
        icon.setAlignment(Qt.AlignCenter)
        icon.setPixmap(_save_icon(save, 64))
        lay.addWidget(icon, 0, Qt.AlignVCenter)
        info = QVBoxLayout()
        info.setSpacing(3)
        name = QLabel(save.get("name") or save.get("folder") or "存档")
        name.setStyleSheet("font-size:14px; font-weight:700;")
        name.setWordWrap(True)
        line1 = QLabel(f"{save.get('version') or '未知版本'} · {save.get('mode_text') or '存档'}"
                       f" · {save.get('last_played_text') or ''}")
        line1.setObjectName("MutedSm")
        line1.setWordWrap(True)
        line2 = QLabel(f"{save.get('difficulty_text') or '未知难度'} · "
                       f"{_human_size(save.get('size'))} · {save.get('folder') or ''}")
        line2.setObjectName("MutedSm")
        line2.setWordWrap(True)
        for _lb in (name, line1, line2):
            _lb.setMinimumWidth(0)
            _lb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        info.addWidget(name)
        info.addWidget(line1)
        info.addWidget(line2)
        info.addStretch(1)
        lay.addLayout(info, 1)
        arrow = QLabel()
        arrow.setPixmap(make_icon("chevron_right", "#9AA5B1", 15).pixmap(15, 15))
        lay.addWidget(arrow, 0, Qt.AlignVCenter)
        for w in (icon, name, line1, line2, arrow):
            w.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton and self.rect().contains(
                event.position().toPoint()):
            self.clicked.emit(self.folder)
        super().mouseReleaseEvent(event)


class SavesView(QWidget):
    def __init__(self, win, inst, parent=None):
        super().__init__(parent)
        self.win = win
        self.inst = inst or {}
        self._saves = []
        self._preview_save = None
        self._backup_job = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.stack = MotionStack(self)
        self.stack.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        root.addWidget(self.stack)

        # ---- 列表页（二级） ----
        self.list_page = QWidget()
        ll = QVBoxLayout(self.list_page)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(10)
        head = QHBoxLayout()
        title = label("游戏存档", "H1")
        head.addWidget(title)
        self.count_lb = label("", "Muted")
        head.addWidget(self.count_lb)
        head.addStretch(1)
        ll.addLayout(head)
        # 按钮单独一行：窄实例栏下标题不会被按钮挤到横向溢出
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        open_btn = QPushButton("打开存档文件夹")
        open_btn.setObjectName("Ghost")
        open_btn.setCursor(Qt.PointingHandCursor)
        open_btn.setIcon(make_icon("folder", MUTED, 14))
        open_btn.clicked.connect(self._open_saves_dir)
        btn_row.addWidget(open_btn)
        refresh_btn = QPushButton("刷新")
        refresh_btn.setObjectName("Ghost")
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.setIcon(make_icon("refresh", MUTED, 14))
        refresh_btn.clicked.connect(self.refresh)
        btn_row.addWidget(refresh_btn)
        btn_row.addStretch(1)
        ll.addLayout(btn_row)
        self.note = label("只读预览世界图标与元数据；点开卡片可查看存档详情、备份或删除。",
                          "MutedSm", wrap=True)
        ll.addWidget(self.note)
        self.list_body = QWidget()
        self.list_grid = QGridLayout(self.list_body)
        self.list_grid.setContentsMargins(0, 4, 0, 0)
        self.list_grid.setHorizontalSpacing(10)
        self.list_grid.setVerticalSpacing(10)
        self.list_grid.setColumnStretch(0, 1)
        self.list_grid.setColumnStretch(1, 1)
        ll.addWidget(self.list_body)
        ll.addStretch(1)
        self.stack.addWidget(self.list_page)

        # ---- 预览页（三级） ----
        self.preview_page = QWidget()
        pv = QVBoxLayout(self.preview_page)
        pv.setContentsMargins(0, 0, 0, 0)
        pv.setSpacing(10)
        top = QHBoxLayout()
        self.back_btn = QPushButton("  返回存档列表")
        self.back_btn.setObjectName("Ghost")
        self.back_btn.setCursor(Qt.PointingHandCursor)
        self.back_btn.setIcon(make_icon("chevron_left", PRIMARY_DARK, 15))
        self.back_btn.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        top.addWidget(self.back_btn)
        top.addStretch(1)
        self.preview_tag = label("存档预览", "H3")
        top.addWidget(self.preview_tag)
        pv.addLayout(top)

        # 预览页做成可适应窄实例栏的竖向布局：大图 + 标题在同一行，
        # 详情卡 / 操作按钮在下面，不再因为横向固定宽度把右侧裁掉。
        hero = QVBoxLayout()
        hero.setSpacing(6)
        self.preview_img = QLabel()
        self.preview_img.setFixedSize(184, 184)
        self.preview_img.setAlignment(Qt.AlignCenter)
        self.preview_img.setStyleSheet(
            "QLabel{background:#EEF1F4; border-radius:14px; border:1px solid #E8ECF0;}")
        hero.addWidget(self.preview_img, 0, Qt.AlignHCenter)
        self.preview_name = QLabel("")
        self.preview_name.setAlignment(Qt.AlignCenter)
        self.preview_name.setWordWrap(True)
        self.preview_name.setStyleSheet("font-size:19px; font-weight:700;")
        hero.addWidget(self.preview_name)
        self.preview_sub = QLabel("")
        self.preview_sub.setAlignment(Qt.AlignCenter)
        self.preview_sub.setWordWrap(True)
        self.preview_sub.setObjectName("Muted")
        hero.addWidget(self.preview_sub)
        self.pv_badges = QLabel("")
        self.pv_badges.setAlignment(Qt.AlignCenter)
        self.pv_badges.setWordWrap(True)
        self.pv_badges.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.pv_badges.setStyleSheet(
            "font-size:11.5px; color:#516071; background:#EEF2F6;"
            " border-radius:8px; padding:7px 10px;")
        hero.addWidget(self.pv_badges)
        pv.addLayout(hero)
        self.pv_title = self.preview_name

        info = Card(radius=12)
        grid = QGridLayout(info)
        grid.setContentsMargins(14, 10, 14, 10)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(6)
        self._pv_values = {}
        for row, (key, title_text) in enumerate((
                ("seed", "种子"), ("spawn", "出生点"), ("last", "最后游玩"),
                ("days", "游戏时间"), ("difficulty", "难度 / 作弊"),
                ("size", "存档大小"), ("folder", "存档文件夹"))):
            k = QLabel(title_text)
            k.setObjectName("MutedSm")
            v = QLabel("—")
            v.setTextInteractionFlags(Qt.TextSelectableByMouse)
            v.setWordWrap(True)
            v.setMinimumWidth(0)
            v.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            if key in ("seed", "spawn", "folder"):
                v.setStyleSheet("font-family:Consolas, 'Microsoft YaHei UI'; font-size:12px;")
            self._pv_values[key] = v
            grid.addWidget(k, row, 0, Qt.AlignTop)
            grid.addWidget(v, row, 1)
        grid.setColumnStretch(1, 1)
        pv.addWidget(info)

        actions = QGridLayout()
        actions.setHorizontalSpacing(8)
        actions.setVerticalSpacing(8)
        self.enter_btn = QPushButton("进入游戏")
        self.enter_btn.setObjectName("Primary")
        self.enter_btn.setCursor(Qt.PointingHandCursor)
        self.enter_btn.setMinimumHeight(36)
        self.enter_btn.setIcon(make_icon("play", "#FFFFFF", 14))
        self.enter_btn.clicked.connect(self._enter_world)
        actions.addWidget(self.enter_btn, 0, 0)
        self.backup_btn = QPushButton("备份存档")
        self.backup_btn.setObjectName("Ghost")
        self.backup_btn.setCursor(Qt.PointingHandCursor)
        self.backup_btn.setIcon(make_icon("download", MUTED, 14))
        self.backup_btn.clicked.connect(self._backup)
        actions.addWidget(self.backup_btn, 0, 1)
        self.open_btn = QPushButton("打开文件夹")
        self.open_btn.setObjectName("Ghost")
        self.open_btn.setCursor(Qt.PointingHandCursor)
        self.open_btn.setIcon(make_icon("folder", MUTED, 14))
        self.open_btn.clicked.connect(self._open_folder)
        actions.addWidget(self.open_btn, 1, 0)
        self.delete_btn = QPushButton("删除存档")
        self.delete_btn.setCursor(Qt.PointingHandCursor)
        self.delete_btn.setStyleSheet(
            "QPushButton{background:#FFF5F5; color:#C43B43; border:1px solid #F3D6D8;"
            " border-radius:9px; padding:6px 12px; font-size:12px; font-weight:600;}"
            "QPushButton:hover{background:#FFE9E9; border-color:#EAB8BC;}"
            "QPushButton:pressed{background:#F8D7D9;}")
        self.delete_btn.setIcon(make_icon("close", "#C43B43", 13))
        self.delete_btn.clicked.connect(self._delete)
        actions.addWidget(self.delete_btn, 1, 1)
        actions.setColumnStretch(0, 1)
        actions.setColumnStretch(1, 1)
        pv.addLayout(actions)
        self.pv_note = label(
            "1.20+ 的版本支持直接进入指定存档；旧版本会启动游戏后正常进入主菜单。"
            " 删除前会再次确认；备份文件默认放在数据目录的 save_backups 中。",
            "MutedSm", wrap=True)
        pv.addWidget(self.pv_note)
        pv.addStretch(1)
        self.stack.addWidget(self.preview_page)

        self.refresh()

    # ------------------------------------------------------------ 列表
    def refresh(self):
        _clear_layout(self.list_grid)
        try:
            self._saves = saves.list_saves(self.inst)
            for item in self._saves:
                info = saves.read_save(self.inst, item.get("folder"), with_size=True)
                if info:
                    item["size"] = info.get("size", 0)
        except Exception as e:  # noqa: BLE001
            self._saves = []
            self.win.show_toast("读取存档失败", str(e))
        self.count_lb.setText(f"· {len(self._saves)} 个世界")
        cols = 2 if self.width() >= 560 else 1
        self._cols = cols
        for c in (0, 1):
            self.list_grid.setColumnStretch(c, 1 if c < cols else 0)
        if not self._saves:
            empty = Card(radius=14)
            el = QVBoxLayout(empty)
            el.setContentsMargins(24, 28, 24, 28)
            el.addWidget(label("还没有存档", "H2"))
            el.addWidget(label("启动游戏创建一个世界后，它会出现在这里，可直接预览存档图标。",
                               "Muted", wrap=True))
            self.list_grid.addWidget(empty, 0, 0, 1, cols)
            return
        for i, item in enumerate(self._saves[:80]):
            card = SaveCard(item)
            card.clicked.connect(self.open_preview)
            self.list_grid.addWidget(card, i // cols, i % cols)

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        cols = 2 if self.width() >= 560 else 1
        if cols != getattr(self, "_cols", 0):
            self.refresh()

    def _open_saves_dir(self):
        d = saves.saves_dir(self.inst)
        try:
            d.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        if not open_path(d):
            self.win.show_toast("打不开存档目录", str(d))

    # ------------------------------------------------------------ 预览
    def open_preview(self, folder):
        save = saves.read_save(self.inst, folder, with_size=True)
        if not save:
            self.win.show_toast("找不到这个存档", str(folder))
            self.refresh()
            return
        self._preview_save = save
        self._render_preview(save)
        self.stack.setCurrentIndex(1)

    def _render_preview(self, save):
        self.preview_img.setPixmap(_save_icon(save, 184))
        self.preview_name.setText(save.get("name") or save.get("folder") or "")
        self.preview_sub.setText(
            f"{save.get('version') or '未知版本'} · {save.get('mode_text') or '存档'}")
        self.pv_title.setText(save.get("name") or save.get("folder") or "存档")
        bits = [f"版本 {save.get('version') or '未知'}",
                save.get("mode_text") or "未知模式",
                f"难度 {save.get('difficulty_text') or '未知'}"]
        if save.get("snapshot"):
            bits.append("快照")
        if save.get("hardcore"):
            bits.append("极限模式")
        if save.get("allow_commands"):
            bits.append("允许作弊")
        self.pv_badges.setText("   ·   ".join(bits))
        seed = save.get("seed")
        self._pv_values["seed"].setText(str(seed) if seed is not None else "—")
        sp = save.get("spawn")
        self._pv_values["spawn"].setText(
            f"X {sp[0]}   Y {sp[1]}   Z {sp[2]}" if sp else "—")
        self._pv_values["last"].setText(save.get("last_played_text") or "—")
        days = int((save.get("day_time") or 0) // 24000)
        self._pv_values["days"].setText(f"第 {days:,} 天" if days > 0 else "—")
        diff = save.get("difficulty_text") or "未知"
        diff += " · " + ("允许作弊" if save.get("allow_commands") else "未开启作弊")
        self._pv_values["difficulty"].setText(diff)
        self._pv_values["size"].setText(_human_size(save.get("size")))
        folder_text = str(save.get("path") or "")
        # 路径没有空格，给分隔符后面补零宽空格，QLabel 才能在窄栏内换行
        for sep in ("\\", "/"):
            folder_text = folder_text.replace(sep, sep + "\u200b")
        self._pv_values["folder"].setText(folder_text)
        self.backup_btn.setText("备份存档")
        self.backup_btn.setEnabled(True)

    def _enter_world(self):
        save = self._preview_save
        if not save:
            return
        try:
            self.win.show_toast("正在启动游戏", "将进入「" + (save.get("name") or "") + "」", 4)
            self.win.home.on_launch(quick_world=save.get("folder") or "",
                                    version_id=str(self.inst.get("id") or ""))
            self.win.goto_page(0)
        except Exception as e:  # noqa: BLE001
            self.win.show_toast("启动失败", str(e))

    def _open_folder(self):
        if self._preview_save and not open_path(Path(self._preview_save.get("path") or "")):
            self.win.show_toast("打不开存档目录", self._preview_save.get("path") or "")

    def _backup(self):
        save = self._preview_save
        if not save:
            return
        self.backup_btn.setEnabled(False)
        self.backup_btn.setText("备份中…")
        job = run_job(lambda _sig: saves.backup_save(self.inst, save["folder"]))
        self._backup_job = job
        job.signals.done.connect(self._backup_done)
        job.signals.error.connect(self._backup_error)
        self.win.show_toast("正在备份存档", save.get("name") or "", 3)

    def _backup_done(self, path):
        self.backup_btn.setText("备份存档")
        self.backup_btn.setEnabled(True)
        self.win.show_toast("存档已备份", str(path), 5)

    def _backup_error(self, msg):
        self.backup_btn.setText("备份存档")
        self.backup_btn.setEnabled(True)
        self.win.show_toast("备份失败", str(msg), 5)

    def _delete(self):
        save = self._preview_save
        if not save:
            return
        if saves.is_game_running():
            QMessageBox.information(self, "先关闭游戏", "游戏正在运行，请先关闭游戏再删除存档。")
            return
        ok = QMessageBox.question(
            self, "删除存档",
            f"确定删除存档「{save.get('name') or save.get('folder')}」吗？\n"
            f"{save.get('path')}\n\n此操作不可撤销。建议先「备份存档」。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if ok != QMessageBox.Yes:
            return
        try:
            saves.delete_save(self.inst, save["folder"])
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "删除失败", str(e))
            return
        self._preview_save = None
        self.stack.setCurrentIndex(0)
        self.refresh()
        try:
            self.win.home.refresh()
        except Exception:
            pass
        self.win.show_toast("已删除存档", save.get("name") or save.get("folder") or "")
