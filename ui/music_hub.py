"""音乐总页：QQ 音乐 / 网易云音乐 两个子页，同一时间只显示一个。"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QButtonGroup, QHBoxLayout, QPushButton,
                               QStackedWidget, QVBoxLayout, QWidget)

from . import theme as _theme
from .motion import MotionStack

TABS = [("QQ 音乐", 0), ("网易云音乐", 1)]


class MusicHub(QWidget):
    def __init__(self, win, qq_page, netease_page):
        super().__init__(win)
        self.win = win
        self.qq_page = qq_page
        self.netease_page = netease_page

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons = []
        for text, idx in TABS:
            b = QPushButton(text)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(32)
            b.setStyleSheet(self._tab_qss())
            b.clicked.connect(lambda _=False, i=idx: self.show_tab(i))
            self.group.addButton(b, idx)
            self.buttons.append(b)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)

        self.stack = MotionStack()
        self.stack.addWidget(qq_page)
        self.stack.addWidget(netease_page)
        lay.addWidget(self.stack, 1)

        self.buttons[0].setChecked(True)

    @staticmethod
    def _tab_qss():
        p = _theme.PRIMARY
        return (
            f"QPushButton{{background:{_theme.CARD}; border:1px solid {_theme.BORDER};"
            f"border-radius:16px; padding:0 16px; font-size:13px; color:{_theme.MUTED};}}"
            f"QPushButton:hover{{background:{_theme.PRIMARY_SOFT}; color:{_theme.INK};}}"
            f"QPushButton:checked{{background:{p}; border:1px solid {p}; color:#FFFFFF;"
            "font-weight:700;}")

    def set_tabs_visible(self, visible: bool):
        """歌词整屏时临时隐藏顶部的 QQ 音乐 / 网易云音乐切换。"""
        self._tabs_hidden = not visible
        for b in self.buttons:
            b.setVisible(bool(visible))
        if visible:
            try:
                # 恢复后保持当前页对应的勾选态
                self.buttons[self.stack.currentIndex()].setChecked(True)
            except Exception:
                pass

    def retheme(self):
        """主题切换后重画两个音乐页，避免残留上一套强调色。"""
        for b in self.buttons:
            b.setStyleSheet(self._tab_qss())
        for page in (self.qq_page, self.netease_page):
            try:
                page.retheme()
            except Exception:
                pass

    def show_tab(self, idx: int):
        idx = 1 if idx == 1 else 0
        self.stack.setCurrentIndex(idx)
        self.buttons[idx].setChecked(True)
        page = self.stack.currentWidget()
        try:
            page.refresh()
        except Exception:
            pass

    def refresh(self):
        page = self.stack.currentWidget()
        try:
            page.refresh()
        except Exception:
            pass
