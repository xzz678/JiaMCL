"""应用内提交议题（GitHub Issue）：收集描述，生成脱敏报告，跳转议题表单。"""
from urllib.parse import quote

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QHBoxLayout,
                               QPlainTextEdit, QPushButton, QVBoxLayout)

from core import issue
from core.crash import latest_log

from .theme import CARD, MONO_FONT, PRIMARY_DARK, label, make_icon


class IssueDialog(QDialog):
    """「提交议题」对话框。崩溃弹窗与设置页共用。"""

    def __init__(self, win, kind="bug", crash_items=None, game_dir=None):
        super().__init__(win)
        self.win = win
        self.kind = kind if kind in issue.TEMPLATES else "bug"
        self.crash_items = list(crash_items or [])
        self.game_dir = game_dir
        has_log = bool(latest_log(game_dir, lines=1))

        self.setWindowTitle("提交议题")
        self.setMinimumSize(560, 540)
        self.setStyleSheet(f"QDialog{{background:{CARD};}}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(10)

        lay.addWidget(label("提交议题（GitHub）", "H1"))
        lay.addWidget(label(
            "报告只在本机生成：自动附上版本 / 系统 / 账号类型和日志尾部，"
            "令牌、口令、用户名路径都会打码，提交前可预览确认。", "Muted", wrap=True))

        trow = QHBoxLayout()
        trow.addWidget(label("类型", "Muted"))
        self.kind_box = QComboBox()
        self.kind_box.addItems(["Bug 报告", "功能建议"])
        self.kind_box.setCurrentIndex(0 if self.kind == "bug" else 1)
        self.kind_box.currentIndexChanged.connect(self._kind_changed)
        trow.addWidget(self.kind_box)
        trow.addStretch(1)
        lay.addLayout(trow)

        self.title_in = QPlainTextEdit()
        self.title_in.setFixedHeight(44)
        self.title_in.setPlaceholderText("标题（选填，留空会按内容自动起一个）")
        lay.addWidget(self.title_in)

        self.desc_in = QPlainTextEdit()
        self.desc_in.setPlaceholderText(
            "问题现象：你期望发生什么，实际发生了什么？")
        if self.crash_items:
            self.desc_in.setPlaceholderText(
                "问题现象（已按崩溃分析预填，可修改补充）")
            self.desc_in.setPlainText(self._crash_text())
        lay.addWidget(self.desc_in, 1)

        self.steps_in = QPlainTextEdit()
        self.steps_in.setFixedHeight(64)
        self.steps_in.setPlaceholderText("复现步骤（选填，每行一步，例如：\n1. 打开启动器\n2. 选择 1.20.1 Fabric 后点启动）")
        lay.addWidget(self.steps_in)

        opt_box = QVBoxLayout()
        opt_box.setSpacing(6)
        self.chk_env = QCheckBox("附上环境信息（启动器版本 / 系统 / 账号类型）")
        self.chk_env.setChecked(True)
        opt_box.addWidget(self.chk_env)
        self.chk_log = QCheckBox("附上最近日志尾部（60 行，自动脱敏）")
        self.chk_log.setChecked(has_log)
        self.chk_log.setEnabled(has_log)
        if not has_log:
            self.chk_log.setText("附上最近日志尾部（没找到 logs/latest.log）")
        opt_box.addWidget(self.chk_log)
        self.chk_hide = QCheckBox("隐藏路径里的用户名")
        self.chk_hide.setChecked(True)
        opt_box.addWidget(self.chk_hide)
        lay.addLayout(opt_box)

        brow = QHBoxLayout()
        brow.setSpacing(8)
        preview = QPushButton(" 预览报告")
        preview.setObjectName("Ghost")
        preview.setIcon(make_icon("search", PRIMARY_DARK, 15))
        preview.setCursor(Qt.PointingHandCursor)
        preview.clicked.connect(self._preview)
        brow.addWidget(preview)
        copy = QPushButton(" 复制报告")
        copy.setObjectName("Ghost")
        copy.setIcon(make_icon("mods", PRIMARY_DARK, 15))
        copy.setCursor(Qt.PointingHandCursor)
        copy.clicked.connect(self._copy)
        brow.addWidget(copy)
        brow.addStretch(1)
        submit = QPushButton("  打开 GitHub 提交页")
        submit.setObjectName("Primary")
        submit.setIcon(make_icon("issue", "#FFFFFF", 16))
        submit.setCursor(Qt.PointingHandCursor)
        submit.setMinimumHeight(36)
        submit.clicked.connect(self._submit)
        brow.addWidget(submit)
        lay.addLayout(brow)

    # ---- 内容拼装 -------------------------------------------------------

    def _crash_text(self) -> str:
        lines = ["启动失败，崩溃弹窗自动分析结果："]
        lines += [f"- {t}：{d}" for t, d in self.crash_items]
        return "\n".join(lines)

    def _kind(self) -> str:
        return "bug" if self.kind_box.currentIndex() == 0 else "suggestion"

    def _title(self) -> str:
        text = self.title_in.toPlainText().strip()
        if text:
            return text
        if self._kind() == "bug":
            if self.crash_items:
                return "启动失败：" + self.crash_items[0][0]
            if self.desc_in.toPlainText().strip():
                return self.desc_in.toPlainText().strip().splitlines()[0][:30]
            return "启动器异常"
        if self.desc_in.toPlainText().strip():
            return "建议：" + self.desc_in.toPlainText().strip().splitlines()[0][:30]
        return "功能建议"

    def _report(self) -> str:
        desc = self.desc_in.toPlainText().strip()
        crash_items = None
        if self.crash_items and desc == self._crash_text():
            desc = ""  # 没改过预填内容，走 build_report 的崩溃摘要排版
            crash_items = self.crash_items
        return issue.build_report(
            kind=self._kind(), desc=desc,
            steps=self.steps_in.toPlainText(),
            with_env=self.chk_env.isChecked(),
            with_log=self.chk_log.isChecked() and self.chk_log.isEnabled(),
            crash_items=crash_items,
            game_dir=self.game_dir,
            hide_user=self.chk_hide.isChecked())

    # ---- 动作 -----------------------------------------------------------

    def _kind_changed(self, _idx):
        self.kind = self._kind()

    def _copy(self):
        QGuiApplication.clipboard().setText(self._report())
        self._toast("报告已复制", "粘贴到 GitHub 表单对应输入框即可")

    def _preview(self):
        ReportPreviewDialog(self, self._title(), self._report()).exec()

    def _submit(self):
        QGuiApplication.clipboard().setText(self._report())
        url = issue.template_url(self._kind()) + "&title=" + quote(self._title())
        QDesktopServices.openUrl(QUrl(url))
        self._toast("报告已复制", "在打开的页面粘贴报告，标题已自动填好")

    def _toast(self, title, text):
        try:
            self.win.show_toast(title, text)
        except Exception:
            pass


class ReportPreviewDialog(QDialog):
    """只读报告预览 + 复制。"""

    def __init__(self, parent, title, report):
        super().__init__(parent)
        self.report = report
        self.setWindowTitle("报告预览")
        self.resize(560, 520)
        self.setStyleSheet(f"QDialog{{background:{CARD};}}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(10)
        lay.addWidget(label("将提交的内容", "H1"))
        lay.addWidget(label("标题：" + title, "MutedSm", wrap=True))
        box = QPlainTextEdit(report)
        box.setReadOnly(True)
        box.setStyleSheet(f"QPlainTextEdit{{font-family:{MONO_FONT}; font-size:12px;}}")
        lay.addWidget(box, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        copy = QPushButton("复制报告")
        copy.setObjectName("Primary")
        copy.clicked.connect(self._copy)
        row.addWidget(copy)
        close = QPushButton("关闭")
        close.setObjectName("Ghost")
        close.clicked.connect(self.reject)
        row.addWidget(close)
        lay.addLayout(row)

    def _copy(self):
        QGuiApplication.clipboard().setText(self.report)
