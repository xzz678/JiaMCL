"""统一下载任务与 PCL 风格下载管理进度页。

所有安装 / 下载入口都通过 DownloadManager.start() 创建任务。任务运行时把
下载速度、文件数、阶段文本写进任务；DownloadManagerPage 按 PCL 的
下载管理（PageSpeedLeft / PageSpeedRight）布局展示总体状态和逐任务卡片，
并在主窗口里自动打开。
"""
import re
import time
import uuid

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QProgressBar, QScrollArea, QSizePolicy,
                               QVBoxLayout, QWidget)

from core.net import human_size

from .theme import HLine, PRIMARY_DARK, Badge, Card, icon_button, label
from .workers import DOWNLOAD_POOL, run_job


KINDS = {
    "game": ("游戏", "pink"),
    "mod": ("模组", "pink"),
    "modpack": ("整合包", "pink"),
    "resourcepack": ("资源包", "green"),
    "shader": ("光影", "pink"),
    "datapack": ("数据包", "green"),
    "java": ("Java", "pink"),
    "repair": ("补全", "gray"),
    "download": ("下载", "gray"),
}

_SPEED_RE = re.compile(r"(?P<num>\d+(?:\.\d+)?)\s*(?P<unit>[KMGT]?B)\s*/\s*s", re.I)
_FILES_RE = re.compile(r"(?P<done>\d+)\s*/\s*(?P<total>\d+)\s*个文件")
_UNITS = {"B": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3, "TB": 1024 ** 4}


def _parse_progress_text(text):
    """拆分 download_many / 单文件下载输出的统计文字为阶段名、速度与文件数。"""
    text = str(text or "").strip()
    speed = 0.0
    files = None
    names = []
    for raw in re.split(r"\s*[·｜]\s*", text):
        part = raw.strip()
        if not part:
            continue
        m = _SPEED_RE.search(part)
        if m:
            try:
                speed = float(m.group("num")) * _UNITS.get(m.group("unit").upper(), 1)
            except Exception:
                speed = 0.0
            part = (part[:m.start()] + " " + part[m.end():]).strip(" ，,·-")
        fm = _FILES_RE.search(part)
        if fm:
            try:
                files = (int(fm.group("done")), int(fm.group("total")))
            except Exception:
                files = None
            part = (part[:fm.start()] + " " + part[fm.end():]).strip(" ，,·-")
        if not part or part in ("等待响应", "正在等待响应"):
            continue
        names.append(part)
    return " · ".join(names), speed, files


class DownloadTask:
    def __init__(self, title, kind="download", subtitle="", auto_open=True):
        self.id = uuid.uuid4().hex[:12]
        self.title = str(title or "下载任务")
        self.kind = kind or "download"
        self.subtitle = str(subtitle or "")
        self.auto_open = bool(auto_open)
        self.status = "running"             # running / done / error
        self.progress = 0.0                 # 0..1
        self.detail = "等待开始"
        self.speed_bps = 0.0
        self.files_done = 0
        self.files_total = 0
        self.steps = [{"name": "准备中", "progress": 0.0, "done": False}]
        self.logs = []
        self.error = ""
        self.created_at = time.time()
        self.finished_at = 0.0
        self.job = None
        self.on_done = None
        self.on_error = None

    @property
    def running(self):
        return self.status == "running"

    @property
    def finished(self):
        return self.status in ("done", "error")


class DownloadManager(QObject):
    """主窗口内的下载任务管理器（一个窗口一个实例）。"""

    started = Signal(object)
    finished = Signal(object)
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tasks = []
        self.log_sink = None

    def start(self, title, work, kind="download", subtitle="", auto_open=True,
              on_done=None, on_error=None):
        task = DownloadTask(title, kind, subtitle, auto_open)
        task.on_done = on_done
        task.on_error = on_error
        self.tasks.append(task)
        job = run_job(work, pool=DOWNLOAD_POOL)
        task.job = job
        tid = task.id
        job.signals.progress.connect(lambda pct, text="": self._progress(tid, pct, text))
        job.signals.log.connect(lambda line: self._log(tid, line))
        job.signals.done.connect(lambda result: self._done(tid, result))
        job.signals.error.connect(lambda msg: self._error(tid, msg))
        self.started.emit(task)
        self.changed.emit()
        return task

    def find(self, tid):
        for task in self.tasks:
            if task.id == tid:
                return task
        return None

    def _progress(self, tid, pct, text=""):
        task = self.find(tid)
        if task is None or not task.running:
            return
        try:
            value = float(pct)
        except Exception:
            return
        p = max(0.0, min(1.0, value / 100.0))
        if p > task.progress:
            task.progress = p
        stage, speed, files = _parse_progress_text(text)
        task.speed_bps = speed
        if files is not None:
            task.files_done, task.files_total = files
        if stage and stage != task.steps[-1]["name"]:
            last = task.steps[-1]
            if (len(task.steps) == 1 and last["name"] == "准备中"
                    and not last["done"]):
                task.steps[0] = {"name": stage, "progress": task.progress,
                                 "done": False}
            else:
                last["done"] = True
                last["progress"] = 1.0
                task.steps.append({"name": stage, "progress": task.progress,
                                   "done": False})
            if files is None:
                task.files_done = task.files_total = 0
        task.steps[-1]["progress"] = max(task.steps[-1]["progress"], task.progress)
        parts = []
        if task.files_total > 0:
            parts.append(f"{task.files_done}/{task.files_total} 个文件")
        if task.speed_bps > 0:
            parts.append(f"{human_size(task.speed_bps)}/s")
        if parts:
            task.detail = " · ".join(parts)
        elif stage:
            task.detail = ""
        elif text:
            task.detail = str(text).strip()
        self.changed.emit()

    def _log(self, tid, line):
        task = self.find(tid)
        if task is None:
            return
        line = str(line or "").rstrip()
        if not line:
            return
        task.logs.append(line)
        if len(task.logs) > 240:
            del task.logs[:len(task.logs) - 240]
        if self.log_sink is not None:
            try:
                self.log_sink(line)
            except Exception:
                pass

    def _done(self, tid, result):
        task = self.find(tid)
        if task is None or task.finished:
            return
        task.status = "done"
        task.progress = 1.0
        task.speed_bps = 0.0
        task.detail = "下载完成" if task.kind != "repair" else "补全完成"
        for step in task.steps:
            step["done"] = True
            step["progress"] = 1.0
        task.finished_at = time.time()
        task.job = None
        cb, task.on_done = task.on_done, None
        task.on_error = None
        if cb is not None:
            try:
                cb(result)
            except Exception as exc:  # noqa: BLE001
                task.logs.append("完成回调出错：%r" % (exc,))
                if self.log_sink is not None:
                    try:
                        self.log_sink("完成回调出错：%r" % (exc,))
                    except Exception:
                        pass
        self.finished.emit(task)
        self.changed.emit()

    def _error(self, tid, msg):
        task = self.find(tid)
        if task is None or task.finished:
            return
        msg = str(msg or "下载失败")
        task.status = "error"
        task.error = msg
        task.speed_bps = 0.0
        task.detail = "失败：" + (msg.splitlines()[0][:90] if msg else "未知错误")
        task.logs.append("[失败] " + msg)
        if len(task.logs) > 240:
            del task.logs[:len(task.logs) - 240]
        task.finished_at = time.time()
        task.job = None
        cb, task.on_error = task.on_error, None
        task.on_done = None
        if cb is not None:
            try:
                cb(msg)
            except Exception as exc:  # noqa: BLE001
                task.logs.append("失败回调出错：%r" % (exc,))
        if self.log_sink is not None:
            try:
                self.log_sink("[下载失败] " + msg)
            except Exception:
                pass
        self.finished.emit(task)
        self.changed.emit()

    def remove(self, tid):
        task = self.find(tid)
        if task is None or task.running:
            return False
        self.tasks.remove(task)
        self.changed.emit()
        return True

    def clear_finished(self):
        keep = [t for t in self.tasks if t.running]
        n = len(self.tasks) - len(keep)
        self.tasks = keep
        if n:
            self.changed.emit()
        return n

    def overall(self):
        tasks = list(self.tasks)
        if not tasks:
            return 0.0
        return sum(float(t.progress) for t in tasks) / len(tasks)

    def total_speed(self):
        return sum(max(0.0, float(t.speed_bps)) for t in self.tasks if t.running)

    def remaining_files(self):
        has = False
        n = 0
        for t in self.tasks:
            if t.running and t.files_total > 0:
                has = True
                n += max(0, t.files_total - t.files_done)
        return n if has else None

    def running_count(self):
        return sum(1 for t in self.tasks if t.running)


class _StepRow(QWidget):
    def __init__(self, name):
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        self.pct = QLabel("0%")
        self.pct.setFixedWidth(38)
        self.pct.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        h.addWidget(self.pct)
        self.name = QLabel(name)
        self.name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.name.setToolTip(name)
        h.addWidget(self.name, 1)

    def update_step(self, step, active=False, failed=False):
        pct = 100 if step.get("done") else max(0, min(100, int(round(step.get("progress", 0) * 100))))
        self.pct.setText(f"{pct}%")
        self.pct.setStyleSheet(
            f"font-size:11px; font-weight:600; color:{PRIMARY_DARK if active else '#98A2B3'};")
        color = PRIMARY_DARK if active else ("#3F8F65" if step.get("done") else "#8B95A3")
        if failed and active:
            color = "#C94C4C"
        self.name.setStyleSheet(
            f"font-size:11.5px; color:{color}; font-weight:{600 if active else 400};")


class DownloadTaskCard(Card):
    def __init__(self, task, manager, page):
        super().__init__(soft=True, shadow=False, radius=16)
        self.task = task
        self.manager = manager
        self.page = page
        self._step_sig = None
        self._step_rows = []
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 13, 14, 12)
        lay.setSpacing(7)

        head = QHBoxLayout()
        head.setSpacing(7)
        kname, kkind = KINDS.get(self.task.kind, ("下载", "gray"))
        self.kind_badge = Badge(kname, kkind)
        head.addWidget(self.kind_badge)
        self.title_lb = QLabel(self.task.title)
        self.title_lb.setStyleSheet("font-size:13px; font-weight:700; color:#27303B;")
        self.title_lb.setToolTip(self.task.title)
        self.title_lb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        head.addWidget(self.title_lb, 1)
        self.status_badge = Badge("下载中", "pink")
        head.addWidget(self.status_badge)
        self.remove_btn = icon_button("close", "#8B95A3", 12, "", "Ghost",
                                       "移除这条已结束的任务")
        self.remove_btn.setFixedSize(24, 24)
        self.remove_btn.clicked.connect(lambda: self.page.remove_task(self.task.id))
        self.remove_btn.hide()
        head.addWidget(self.remove_btn)
        lay.addLayout(head)

        self.sub_lb = QLabel(self.task.subtitle)
        self.sub_lb.setStyleSheet("font-size:10.5px; color:#98A2B3;")
        self.sub_lb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.sub_lb.setToolTip(self.task.subtitle)
        if self.task.subtitle:
            lay.addWidget(self.sub_lb)
        else:
            self.sub_lb.hide()

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setFixedHeight(8)
        self.bar.setTextVisible(False)
        lay.addWidget(self.bar)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.detail_lb = QLabel("等待开始")
        self.detail_lb.setStyleSheet("font-size:11px; color:#7D8794;")
        self.detail_lb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.detail_lb.setToolTip("")
        row.addWidget(self.detail_lb, 1)
        self.pct_lb = QLabel("0%")
        self.pct_lb.setStyleSheet(f"font-size:12px; font-weight:700; color:{PRIMARY_DARK};")
        row.addWidget(self.pct_lb)
        lay.addLayout(row)

        self.steps_box = QVBoxLayout()
        self.steps_box.setContentsMargins(2, 2, 2, 0)
        self.steps_box.setSpacing(3)
        lay.addLayout(self.steps_box)
        self.update_task(self.task)

    def _sync_steps(self):
        steps = self.task.steps
        sig = tuple((s["name"], bool(s.get("done"))) for s in steps)
        if sig != self._step_sig:
            self._step_sig = sig
            for row in self._step_rows:
                row.setParent(None)
                row.deleteLater()
            self._step_rows = []
            while self.steps_box.count():
                item = self.steps_box.takeAt(0)
                w = item.widget()
                if w is not None:
                    w.deleteLater()
            for s in steps:
                row = _StepRow(s["name"])
                self.steps_box.addWidget(row)
                self._step_rows.append(row)
        last = len(steps) - 1
        for i, (row, s) in enumerate(zip(self._step_rows, steps)):
            row.update_step(s, active=(i == last and self.task.running),
                            failed=(i == last and self.task.status == "error"))

    def update_task(self, task):
        self.task = task
        self.bar.setValue(max(0, min(100, int(round(task.progress * 100)))))
        self.pct_lb.setText(f"{int(round(task.progress * 100))}%")
        self.pct_lb.setStyleSheet(
            f"font-size:12px; font-weight:700; color:"
            f"{'#C94C4C' if task.status == 'error' else PRIMARY_DARK};")
        if task.status == "done":
            self.status_badge.setText("已完成")
            self.status_badge.set_kind("green")
            self.bar.setStyleSheet("")
        elif task.status == "error":
            self.status_badge.setText("失败")
            self.status_badge.set_kind("pink")
            self.status_badge.setStyleSheet(
                "background:#FDECEC; color:#C94C4C; border-radius:6px;"
                " padding:0 8px; font-size:11px; font-weight:600;")
        else:
            self.status_badge.setText("下载中")
            self.status_badge.set_kind("pink")
        self.remove_btn.setVisible(task.finished)
        detail = task.detail or ("正在执行…" if task.running else "")
        self.detail_lb.setText(detail)
        self.detail_lb.setToolTip(detail)
        self._sync_steps()


class DownloadManagerPage(QWidget):
    """PCL 风格下载管理页：左侧总体进度，右侧逐任务进度卡片。"""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.manager = win.downloads
        self._cards = {}
        self._timer = QTimer(self)
        self._timer.setInterval(220)
        self._timer.timeout.connect(self.refresh)
        self._build()
        self.refresh()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        head = QHBoxLayout()
        head.setSpacing(10)
        tb = QVBoxLayout()
        tb.setSpacing(2)
        tb.addWidget(label("下载管理", "H1"))
        tb.addWidget(label("PCL 风格实时进度 · 速度、剩余文件与各阶段进度", "Muted"))
        head.addLayout(tb)
        head.addStretch(1)
        self.clear_btn = icon_button("close", "#5B6472", 13, "清空已结束", "Ghost",
                                     "移除已下载完成或失败的卡片")
        self.clear_btn.clicked.connect(self.clear_finished)
        head.addWidget(self.clear_btn)
        self.back_btn = icon_button("chevron_left", PRIMARY_DARK, 15, "返回", "Ghost",
                                    "返回启动下载前所在的页面")
        self.back_btn.clicked.connect(self._go_back)
        head.addWidget(self.back_btn)
        outer.addLayout(head)

        body = QHBoxLayout()
        body.setSpacing(14)
        outer.addLayout(body, 1)

        # ---------- 左：PCL PageSpeedLeft 的总体统计
        self.stats_card = Card()
        self.stats_card.setFixedWidth(212)
        sv = QVBoxLayout(self.stats_card)
        sv.setContentsMargins(18, 17, 18, 16)
        sv.setSpacing(8)
        sv.addWidget(label("总体进度", "MutedSm"))
        self.big_pct = QLabel("0.0%")
        self.big_pct.setStyleSheet(
            f"font-size:32px; font-weight:800; color:{PRIMARY_DARK};"
            " padding:0;")
        sv.addWidget(self.big_pct)
        self.overall_bar = QProgressBar()
        self.overall_bar.setRange(0, 100)
        self.overall_bar.setValue(0)
        self.overall_bar.setFixedHeight(9)
        self.overall_bar.setTextVisible(False)
        sv.addWidget(self.overall_bar)
        self.state_lb = QLabel("暂时没有下载任务")
        self.state_lb.setWordWrap(True)
        self.state_lb.setStyleSheet("font-size:11px; color:#8B95A3;")
        sv.addWidget(self.state_lb)
        sv.addSpacing(3)
        sv.addWidget(HLine())
        sv.addSpacing(2)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        self.speed_val = self._stat_block(grid, 0, 0, "下载速度")
        self.files_val = self._stat_block(grid, 0, 1, "剩余文件")
        self.running_val = self._stat_block(grid, 1, 0, "运行中")
        self.total_val = self._stat_block(grid, 1, 1, "任务总数")
        sv.addLayout(grid)
        sv.addStretch(1)
        note = QLabel("任务结束后卡片会保留在这里，可点击右上角 × 移除。")
        note.setWordWrap(True)
        note.setStyleSheet("font-size:10.5px; color:#A0A9B5; line-height:1.4;")
        sv.addWidget(note)
        body.addWidget(self.stats_card)

        # ---------- 右：PCL PageSpeedRight 的逐任务卡片
        self.list_card = Card()
        cv = QVBoxLayout(self.list_card)
        cv.setContentsMargins(8, 8, 8, 8)
        cv.setSpacing(0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.container = QWidget()
        self.list_lay = QVBoxLayout(self.container)
        self.list_lay.setContentsMargins(6, 6, 6, 6)
        self.list_lay.setSpacing(9)
        self.empty_lb = QLabel("还没有下载任务\n\n从版本页或资源页开始下载后，这里会自动打开。")
        self.empty_lb.setAlignment(Qt.AlignCenter)
        self.empty_lb.setWordWrap(True)
        self.empty_lb.setMinimumHeight(230)
        self.empty_lb.setStyleSheet("font-size:12px; color:#98A2B3;")
        self.list_lay.addWidget(self.empty_lb)
        self.list_lay.addStretch(1)
        self.scroll.setWidget(self.container)
        cv.addWidget(self.scroll)
        body.addWidget(self.list_card, 1)

    @staticmethod
    def _stat_block(grid, row, col, name):
        box = QWidget()
        bl = QVBoxLayout(box)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(1)
        bl.addWidget(label(name, "MutedSm"))
        val = QLabel("—")
        val.setStyleSheet("font-size:15px; font-weight:700; color:#374151;")
        bl.addWidget(val)
        grid.addWidget(box, row, col)
        return val

    def _go_back(self):
        try:
            self.win.leave_download_manager()
        except Exception:
            pass

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        self.refresh()
        self._timer.start()

    def hideEvent(self, event):  # noqa: N802
        self._timer.stop()
        super().hideEvent(event)

    def clear_finished(self):
        self.manager.clear_finished()
        self.refresh()

    def remove_task(self, tid):
        self.manager.remove(tid)
        self.refresh()

    def refresh(self, *args):
        tasks = list(self.manager.tasks)
        overall = self.manager.overall()
        self.big_pct.setText(f"{overall * 100:.1f}%")
        self.overall_bar.setValue(int(round(overall * 100)))
        running = self.manager.running_count()
        total = len(tasks)
        speed = self.manager.total_speed()
        self.speed_val.setText((human_size(speed) + "/s") if speed > 0 else "0 B/s")
        remain = self.manager.remaining_files()
        self.files_val.setText(str(remain) if remain is not None else "—")
        self.running_val.setText(str(running))
        self.total_val.setText(str(total))
        if running:
            self.state_lb.setText(f"正在执行 {running} 个任务 · 共 {total} 个")
        elif total:
            bad = sum(1 for t in tasks if t.status == "error")
            self.state_lb.setText("全部任务已结束" + (f" · {bad} 个失败" if bad else ""))
        else:
            self.state_lb.setText("暂时没有下载任务")
        self.empty_lb.setVisible(not tasks)
        self.clear_btn.setEnabled(any(t.finished for t in tasks))

        live = {t.id for t in tasks}
        for tid in list(self._cards):
            if tid not in live:
                card = self._cards.pop(tid)
                card.setParent(None)
                card.deleteLater()
        for task in tasks:
            card = self._cards.get(task.id)
            if card is None:
                card = DownloadTaskCard(task, self.manager, self)
                self._cards[task.id] = card
                # 新任务放最上面，和 PCL 下载管理卡片从顶部插入一致
                self.list_lay.insertWidget(0, card)
            else:
                card.update_task(task)
        if tasks:
            self.empty_lb.lower()
