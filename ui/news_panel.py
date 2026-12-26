"""首页右侧的 PCL2 新闻主页面板（深色版）。

内容来自 Light-Beacon/PCL2-NewsHomepage 生成的 News.xaml：解析 FlowDocument
并渲染成卡片；不执行 XAML。支持联网刷新、离线快照、图片缓存、链接打开。
"""
import os

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QScrollArea,
                               QSizePolicy, QVBoxLayout, QWidget)

from core import news as news_api
from . import theme as _theme
from .theme import Card
from .workers import run_job


class NewsPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("NewsPanel")
        self.setAttribute(Qt.WA_StyledBackground, False)
        self._gen = 0
        self._data = news_api.load_bundled()
        self._image_labels = []

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(10)

        head = QHBoxLayout()
        head.setSpacing(8)
        self.title_lb = QLabel("PCL2 新闻主页")
        self.title_lb.setStyleSheet(
            "color:#F1F5FA; font-size:19px; font-weight:800; background:transparent;")
        head.addWidget(self.title_lb)
        self.commit_lb = QLabel("")
        self.commit_lb.setStyleSheet(
            "color:#93A4BA; font-size:11px; background:transparent;")
        head.addWidget(self.commit_lb, 0, Qt.AlignBottom)
        head.addStretch(1)
        self.feedback_btn = QPushButton("反馈")
        self.feedback_btn.setObjectName("Ghost")
        self.feedback_btn.setCursor(Qt.PointingHandCursor)
        self.feedback_btn.setFixedHeight(30)
        self.feedback_btn.setToolTip("向 PCL2 新闻主页提交反馈")
        self.feedback_btn.clicked.connect(self._open_feedback)
        head.addWidget(self.feedback_btn)
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.setObjectName("Ghost")
        self.refresh_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_btn.setFixedHeight(30)
        self.refresh_btn.setToolTip("联网刷新 PCL2 新闻主页")
        self.refresh_btn.clicked.connect(self.refresh)
        head.addWidget(self.refresh_btn)
        root.addLayout(head)

        self.status = QLabel("正在读取新闻…")
        self.status.setStyleSheet(
            "color:#8FA1B8; font-size:11px; background:transparent;")
        root.addWidget(self.status)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet(
            "QScrollArea{background:transparent; border:none;}"
            "QScrollArea > QWidget > QWidget{background:transparent;}")
        self.content = QWidget()
        self.content.setObjectName("NewsContent")
        self.content.setStyleSheet("#NewsContent{background:transparent;}")
        self.cv = QVBoxLayout(self.content)
        self.cv.setContentsMargins(0, 0, 6, 0)
        self.cv.setSpacing(12)
        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll, 1)

        self._render(self._data)
        self.status.setText("已载入新闻快照 · 正在联网刷新…"
                            if os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"
                            else "已载入新闻快照")
        # 预览 / 自动化测试的 offscreen 平台不发起联网，避免测试退出时卡在请求上
        if os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen":
            QTimer.singleShot(700, self.refresh)

    # ------------------------------------------------------------ 渲染
    def _clear_cards(self):
        while self.cv.count():
            item = self.cv.takeAt(0)
            w = item.widget()
            if w is not None:
                try:
                    w.setParent(None)
                    w.deleteLater()
                except Exception:
                    pass
        self._image_labels.clear()

    def _accent_html(self, text):
        color = str(getattr(_theme, "PRIMARY", "#7DA2D6") or "#7DA2D6")
        return (text or "").replace("<a ", f'<a style="color:{color};" ')

    def _render(self, data):
        self._data = data or {}
        self._clear_cards()
        cards = self._data.get("cards") or []
        commit = str(self._data.get("commit") or "")
        self.commit_lb.setText(f"— {commit}" if commit else "")
        if not cards:
            empty = QLabel("暂时没有读到新闻内容，点右上角「刷新」再试一次。")
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet("color:#91A2B8; font-size:13px; padding:30px;")
            empty.setWordWrap(True)
            self.cv.addWidget(empty)
            self.cv.addStretch(1)
            return
        welcome = QLabel(str(self._data.get("welcome") or "📰 欢迎使用新闻主页"))
        welcome.setStyleSheet(
            "QLabel{color:#EEF3FB; font-size:13px; font-weight:600;"
            " background:rgba(255,255,255,16); border:1px solid rgba(255,255,255,18);"
            " border-radius:10px; padding:10px 14px;}")
        welcome.setWordWrap(True)
        self.cv.addWidget(welcome)
        for card in cards:
            if card.get("links"):
                self.cv.addWidget(self._make_link_card(card))
            elif card.get("title") or card.get("html"):
                self.cv.addWidget(self._make_card(card))
        self.cv.addWidget(self._make_footer())
        self.cv.addStretch(1)

    def _make_card(self, card):
        box = Card(soft=True, shadow=False, radius=18)
        v = QVBoxLayout(box)
        v.setContentsMargins(16, 14, 16, 14)
        v.setSpacing(8)

        title = str(card.get("title") or "").strip()
        if title:
            tl = QLabel(title)
            tl.setWordWrap(True)
            tl.setStyleSheet(
                "color:#F5F8FD; font-size:15px; font-weight:700; background:transparent;")
            v.addWidget(tl)

        image_url = str(card.get("image") or "").strip()
        if image_url:
            im = QLabel()
            im.setAlignment(Qt.AlignCenter)
            im.setWordWrap(True)
            im.setText("新闻图片加载中…")
            im.setFixedHeight(150)
            im.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            im.setStyleSheet(
                "QLabel{background:rgba(0,0,0,38); color:#8FA1B8;"
                " border:1px solid rgba(255,255,255,18); border-radius:10px;"
                " font-size:12px;}")
            v.addWidget(im)
            self._image_labels.append(im)
            self._load_image(im, image_url, str(card.get("fallback") or ""))

        version = str(card.get("version") or "").strip()
        if version:
            row = QHBoxLayout()
            row.addStretch(1)
            pill = QLabel(version)
            pill.setAlignment(Qt.AlignCenter)
            pill.setFixedHeight(27)
            pill.setMinimumWidth(100)
            accent = str(getattr(_theme, "PRIMARY", "#7DA2D6") or "#7DA2D6")
            pill.setStyleSheet(
                f"QLabel{{background:{accent}; color:#FFFFFF; border-radius:11px;"
                " padding:0 20px; font-size:14px; font-weight:700;}")
            row.addWidget(pill)
            row.addStretch(1)
            v.addLayout(row)

        html = str(card.get("html") or "").strip()
        if html:
            body = QLabel(self._accent_html(html))
            body.setTextFormat(Qt.RichText)
            body.setWordWrap(True)
            body.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            body.setStyleSheet(
                "color:#DCE4F0; font-size:13px; background:transparent;")
            body.setTextInteractionFlags(Qt.TextBrowserInteraction)
            body.setOpenExternalLinks(True)
            v.addWidget(body)

        updated = str(card.get("updated") or "").strip()
        if updated:
            up = QLabel(updated)
            up.setAlignment(Qt.AlignRight)
            up.setStyleSheet("color:#8FA1B8; font-size:11px; background:transparent;")
            v.addWidget(up)
        return box

    def _make_link_card(self, card):
        box = Card(soft=True, shadow=False, radius=16)
        v = QVBoxLayout(box)
        v.setContentsMargins(14, 10, 14, 10)
        v.setSpacing(4)
        for link in card.get("links") or []:
            title = str(link.get("title") or "").strip()
            info = str(link.get("info") or "").strip()
            url = str(link.get("url") or "").strip()
            row = QHBoxLayout()
            b = QPushButton("  " + title)
            b.setObjectName("Ghost")
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(32)
            b.setStyleSheet("text-align:left;")
            if url.startswith(("http://", "https://")):
                b.clicked.connect(lambda _=False, u=url: QDesktopServices.openUrl(QUrl(u)))
            row.addWidget(b)
            if info:
                il = QLabel(info)
                il.setStyleSheet("color:#8FA1B8; font-size:11px; background:transparent;")
                row.addWidget(il)
            row.addStretch(1)
            v.addLayout(row)
        return box

    def _make_footer(self):
        commit = str(self._data.get("commit") or "")
        color = str(getattr(_theme, "PRIMARY", "#7DA2D6") or "#7DA2D6")
        footer = QLabel(
            "<span style='color:#8FA1B8; font-size:11px;'>"
            f"PCL2 新闻主页{(' · ' + commit) if commit else ''} · Made By Nettiden · "
            "Powered By HomePage Builder · CC BY-NC-SA 4.0</span><br>"
            f"<a style='color:{color};' href='{news_api.SOURCE_URL}'>GitHub</a>"
            f" &nbsp;·&nbsp; <a style='color:{color};' href='{news_api.FEEDBACK_URL}'>反馈</a><br>"
            "<span style='color:#8FA1B8; font-size:11px;'>"
            "新闻内容版权归原作者所有；这里只做 PCL2 新闻主页的只读搬运显示。</span>")
        footer.setTextFormat(Qt.RichText)
        footer.setWordWrap(True)
        footer.setOpenExternalLinks(True)
        footer.setTextInteractionFlags(Qt.TextBrowserInteraction)
        footer.setStyleSheet("background:transparent; padding:2px 4px;")
        return footer

    # ------------------------------------------------------------ 图片
    def _load_image(self, label, url, fallback=""):
        try:
            from shiboken6 import isValid
        except Exception:
            isValid = None

        def work(sig):
            data = news_api.fetch_image(url)
            if not data and fallback:
                data = news_api.fetch_image(fallback)
            return data

        job = run_job(work)

        def done(data):
            if isValid is not None and not isValid(label):
                return
            try:
                pm = QPixmap()
                if data and pm.loadFromData(data) and not pm.isNull():
                    label._news_pm = pm
                    self._fit_image(label)
                else:
                    label.setText("新闻图片加载失败")
                    label.setFixedHeight(64)
            except RuntimeError:
                pass

        def failed(_err):
            try:
                label.setText("新闻图片加载失败")
                label.setFixedHeight(64)
            except RuntimeError:
                pass

        job.signals.done.connect(done)
        job.signals.error.connect(failed)

    def _fit_image(self, label):
        pm = getattr(label, "_news_pm", None)
        if pm is None or pm.isNull():
            return
        vw = self.scroll.viewport().width() if hasattr(self, "scroll") else 560
        target = max(160, min(660, int(vw) - 64))
        scaled = pm.scaledToWidth(target, Qt.SmoothTransformation)
        label.setPixmap(scaled)
        label.setText("")
        label.setFixedHeight(scaled.height())

    def _rescale_images(self):
        for label in list(self._image_labels):
            try:
                from shiboken6 import isValid
                if not isValid(label):
                    continue
            except Exception:
                pass
            if getattr(label, "_news_pm", None) is not None:
                self._fit_image(label)

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        QTimer.singleShot(30, self._rescale_images)

    # ------------------------------------------------------------ 刷新 / 链接
    def refresh(self):
        self._gen += 1
        gen = self._gen
        try:
            self.refresh_btn.setEnabled(False)
            self.refresh_btn.setText("刷新中…")
            self.status.setText("正在联网刷新 PCL2 新闻主页…")
        except Exception:
            pass
        job = run_job(lambda sig: news_api.fetch_news(timeout=18))

        def done(data):
            if gen != self._gen:
                return
            self._render(data)
            self.status.setText("已更新新闻" if not data.get("cached")
                                else "已载入最近一次新闻快照（离线缓存）")
            self.refresh_btn.setEnabled(True)
            self.refresh_btn.setText("刷新")

        def failed(err):
            if gen != self._gen:
                return
            self.status.setText("刷新失败：" + str(err).splitlines()[0][:90])
            self.refresh_btn.setEnabled(True)
            self.refresh_btn.setText("刷新")

        job.signals.done.connect(done)
        job.signals.error.connect(failed)

    def _open_feedback(self):
        QDesktopServices.openUrl(QUrl(news_api.FEEDBACK_URL))

    def retheme(self):
        self._render(self._data)

    def open_feedback(self):
        self._open_feedback()
