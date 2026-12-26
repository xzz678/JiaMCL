"""联机页：陶瓦联机（Terracotta）入口。

界面按 PCL-Living-Fork / PCL CE 的陶瓦大厅挪到 JiaMCL：
- 左侧：创建房间 / 加入房间 / 组件更新
- 右侧：可选组件下载启用 → 陶瓦大厅 → 创建 / 加入房间 → 房间码 / 地址 / 成员
- 所有联机协议、组网和端口转发由上游 Terracotta 帮助进程负责。
"""
import json
import os
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QButtonGroup, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QVBoxLayout, QWidget)

from core import terracotta as tc
from core.config import cfg

from . import theme as _theme
from .pages_extra import _scroll_body
from .theme import Card, HLine, label, make_icon
from .workers import run_job


def _accent():
    return str(getattr(_theme, "PRIMARY", "#7DA2D6") or "#7DA2D6")


def _muted():
    return "#8FA3B9"


class OnlinePage(QWidget):
    """陶瓦联机大厅（替换旧的 e4mc 联机页）。"""

    FLOW_LABELS = {
        "host-scanning": "正在查找已对局域网开放的 Minecraft 存档…",
        "host-starting": "已找到存档，正在创建房间…",
        "guest-connecting": "正在连接房主…",
        "guest-starting": "正在连接房主…",
    }

    def __init__(self, win):
        super().__init__()
        self.win = win
        self._session = None
        self._gen = 0
        self._polling = False
        self._poll_fail = 0
        self._busy = ""
        self._room = None
        self._error = ""
        self._section = "create"
        self._join_code = ""
        self._last_sig = None
        self._component_state = tc.component_state()
        self._update_info = None
        self._update_error = ""
        self._update_checking = False
        self._closing = False

        _outer, lay = _scroll_body(self, 12)
        lay.addWidget(label("联机", "H1"))
        sub = label("陶瓦联机（Terracotta）—— 不用开端口，把房间码发给好友即可联机", "Muted")
        sub.setWordWrap(True)
        lay.addWidget(sub)
        self.status_line = label("", "MutedSm")
        self.status_line.setWordWrap(True)
        self.status_line.setVisible(False)
        lay.addWidget(self.status_line)

        row = QHBoxLayout()
        row.setSpacing(14)

        left_w = QWidget()
        left_w.setFixedWidth(150)
        lv = QVBoxLayout(left_w)
        lv.setContentsMargins(0, 2, 0, 0)
        lv.setSpacing(6)
        self.tab_group = QButtonGroup(self)
        self.tab_group.setExclusive(True)
        self.tabs = {}
        for key, text, icon in (
                ("create", "创建房间", "world"),
                ("join", "加入房间", "globe"),
                ("updates", "组件更新", "download")):
            b = QPushButton("  " + text)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(44)
            b.setIconSize(QSize(16, 16))
            b.clicked.connect(lambda _=False, k=key: self._select_section(k))
            lv.addWidget(b)
            self.tabs[key] = b
            self.tab_group.addButton(b)
        lv.addStretch(1)
        row.addWidget(left_w, 0, Qt.AlignTop)

        right = QVBoxLayout()
        right.setSpacing(10)
        self.right_host = QWidget()
        self.right_l = QVBoxLayout(self.right_host)
        self.right_l.setContentsMargins(0, 0, 0, 0)
        self.right_l.setSpacing(10)
        right.addWidget(self.right_host, 1)
        self.footer = QLabel("")
        self.footer.setAlignment(Qt.AlignCenter)
        self.footer.setWordWrap(True)
        self.footer.setTextFormat(Qt.RichText)
        self.footer.setOpenExternalLinks(True)
        self.footer.setTextInteractionFlags(Qt.TextBrowserInteraction)
        self.footer.setStyleSheet("background:transparent; font-size:11px;")
        # 不加 AlignHCenter，让自动换行 / 链接的 footer 使用完整宽度与高度
        right.addWidget(self.footer)
        row.addLayout(right, 1)
        lay.addLayout(row)
        lay.addStretch(1)

        self.content_card = None
        self.tabs["create"].setChecked(True)
        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(500)
        self.poll_timer.timeout.connect(self._poll)
        self._apply_tab_styles()
        self._update_footer()
        self._render()

    # ------------------------------------------------------------ 外观
    def _tab_qss(self, active):
        accent = _accent()
        if active:
            return ("QPushButton{background:rgba(255,255,255,24); color:#F2F7FF;"
                    " border:none; border-radius:10px; text-align:left; padding:0 12px;"
                    f" font-size:14px; font-weight:700; border-left:3px solid {accent};}}"
                    "QPushButton:hover{background:rgba(255,255,255,30);}")
        return ("QPushButton{background:transparent; color:#93A5BB; border:none;"
                " border-radius:10px; text-align:left; padding:0 12px; font-size:14px;}"
                "QPushButton:hover{background:rgba(255,255,255,14); color:#E8F0FA;}"
                "QPushButton:disabled{color:#556274;}")

    def _apply_tab_styles(self):
        for key, b in self.tabs.items():
            on = (key == self._section)
            b.setChecked(on)
            b.setStyleSheet(self._tab_qss(on))
            icon = {"create": "world", "join": "globe", "updates": "download"}[key]
            b.setIcon(make_icon(icon, "#EDF4FF" if on else "#93A5BB", 16))

    def _update_footer(self):
        color = _accent()
        self.footer.setText(
            f"<span style='color:{_muted()}; font-size:11px;'>{tc.ATTRIBUTION}</span><br>"
            f"<a style='color:{color};' href='{tc.HELP_URL}'>联机帮助</a>"
            f" <span style='color:{_muted()};'>·</span> "
            f"<a style='color:{color};' href='{tc.PROJECT_URL}'>项目与许可</a>")

    def retheme(self):
        self._apply_tab_styles()
        self._update_footer()
        self._render()

    def _set_status(self, text):
        self.status_line.setText(str(text or ""))
        self.status_line.setVisible(bool(text))

    def _select_section(self, key):
        self._section = key
        self._apply_tab_styles()
        self._render()

    # ------------------------------------------------------------ 状态
    def _player_name(self):
        acc = cfg.get("account") or {}
        try:
            if isinstance(acc, dict) and acc.get("access_token") and acc.get("name"):
                return str(acc["name"])
        except Exception:
            pass
        return str(cfg.get("username") or "Steve")

    def _state_text(self, room):
        if not room:
            return "陶瓦联机已就绪"
        st = room.get("state")
        if st == "waiting":
            return "陶瓦联机已就绪"
        if st in self.FLOW_LABELS:
            return self.FLOW_LABELS[st]
        if st == "host-ok":
            return "把房间码发给好友，对方在陶瓦、HMCL 或 PCL CE 中输入即可加入。"
        if st == "guest-ok":
            return "在 Minecraft 的多人游戏中添加下面的地址，或直接从列表进入。"
        if st == "exception":
            return self._exception_text(room.get("type"))
        return "正在等待陶瓦联机返回状态…"

    @staticmethod
    def _exception_text(code):
        mapping = {
            0: "无法连接房主，请确认房间还在开放。",
            1: "与房主的连接已中断。",
            2: "联机组网进程已退出。",
            3: "联机组网进程已退出。",
            4: "房主的 Minecraft 存档已关闭。",
            5: "房间未能完成 Scaffolding 协议协商。",
        }
        return mapping.get(code, "陶瓦联机会话遇到异常。")

    def _room_members(self, room):
        names = []
        for p in (room or {}).get("profiles") or []:
            if isinstance(p, dict):
                n = str(p.get("name") or "").strip()
                if n:
                    names.append(n)
        return names

    def _new_card(self):
        old = self.content_card
        if old is not None:
            try:
                self.right_l.removeWidget(old)
                old.setParent(None)
                old.deleteLater()
            except Exception:
                pass
        card = Card()
        card.setMinimumHeight(360)
        v = QVBoxLayout(card)
        v.setContentsMargins(26, 22, 26, 22)
        v.setSpacing(12)
        self.content_card = card
        self.right_l.insertWidget(0, card, 1)
        return v

    def _add_centered(self, v, widget):
        # 自动换行的 QLabel 不能带 AlignHCenter（否则只按单行 sizeHint 裁切），
        # 让它占满卡片宽度、由 label 自己居中文字。
        if isinstance(widget, QLabel) and widget.wordWrap():
            v.addWidget(widget)
        else:
            v.addWidget(widget, 0, Qt.AlignHCenter)

    # ------------------------------------------------------------ 渲染
    def _render(self):
        self._component_state = tc.component_state()
        v = self._new_card()
        self._error = self._error or ""
        if self._session is None:
            self._fill_setup(v)
        elif self._busy:
            self._fill_busy(v)
        else:
            room = self._room or {}
            st = str(room.get("state") or "waiting")
            if st == "waiting":
                if self._section == "join":
                    self._fill_join(v)
                elif self._section == "updates":
                    self._fill_updates(v)
                else:
                    self._fill_create(v)
            else:
                self._fill_room(v, room)
        self._last_sig = self._signature()
        # 状态行：错误优先，其次 busy / 普通房间状态说明。房间卡片自己会显示说明，
        # 只有 busy / 错误 / 组件准备阶段需要顶部状态行。
        if self._error:
            self._set_status("错误：" + self._error)
        elif self._busy:
            if not self.status_line.text().startswith(("正在下载", "正在下载陶瓦", "正在准备", "正在启动")):
                self._set_status(self._busy)
        else:
            self._set_status("")

    def _signature(self):
        try:
            room = json.dumps(self._room or {}, sort_keys=True, ensure_ascii=False)
        except Exception:
            room = str(self._room)
        return (self._section, room, self._busy, self._component_state,
                json.dumps(self._update_info or {}, sort_keys=True, ensure_ascii=False),
                self._update_error, self._update_checking, self._error)

    def _fill_setup(self, v):
        v.addStretch(1)
        ic = QLabel()
        ic.setFixedSize(132, 132)
        ic.setAlignment(Qt.AlignCenter)
        ic.setPixmap(make_icon("globe", "#EEF5FF", 56).pixmap(58, 58))
        ic.setStyleSheet(
            "QLabel{background:rgba(255,255,255,16); border:2px solid rgba(255,255,255,34);"
            " border-radius:66px;}")
        self._add_centered(v, ic)
        title = QLabel("和好友一起联机")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color:#F4F8FF; font-size:22px; font-weight:800; background:transparent;")
        self._add_centered(v, title)
        state = self._component_state
        if state == "unsupported":
            desc = "当前系统架构不支持陶瓦联机（仅支持 Windows x64 / ARM64）。"
            btn_text = "当前系统不支持"
        elif state == "damaged":
            desc = "陶瓦联机组件文件已损坏，重新下载即可修复。"
            btn_text = "修复并启用"
        elif state == "intact":
            desc = "陶瓦联机组件已在本机，启用后即可创建或加入房间。"
            btn_text = "启用陶瓦联机"
        else:
            desc = "陶瓦联机为可选组件，下载启用后即可创建或加入房间。"
            btn_text = "下载并启用"
        dl = QLabel(desc)
        dl.setAlignment(Qt.AlignCenter)
        dl.setWordWrap(True)
        dl.setStyleSheet("color:#C9D5E4; font-size:13px; background:transparent;")
        self._add_centered(v, dl)
        btn = QPushButton("  " + btn_text)
        btn.setObjectName("Primary")
        btn.setIcon(make_icon("download", "#FFFFFF", 16))
        btn.setCursor(Qt.PointingHandCursor)
        btn.setMinimumHeight(44)
        btn.setMinimumWidth(220)
        btn.clicked.connect(self._enable)
        if self._busy or state == "unsupported":
            btn.setEnabled(False)
            btn.setText("  正在准备陶瓦联机…" if self._busy else "  " + btn_text)
        self._add_centered(v, btn)
        note = QLabel("创建房间前，请先在 Minecraft 中打开一个世界并对局域网开放。")
        note.setAlignment(Qt.AlignCenter)
        note.setWordWrap(True)
        note.setStyleSheet("color:#8194AC; font-size:11px; background:transparent;")
        self._add_centered(v, note)
        v.addStretch(1)

    def _fill_busy(self, v):
        v.addStretch(1)
        t = QLabel(self._busy)
        t.setAlignment(Qt.AlignCenter)
        t.setWordWrap(True)
        t.setStyleSheet("color:#F1F6FF; font-size:19px; font-weight:700; background:transparent;")
        self._add_centered(v, t)
        d = QLabel("请稍候，正在与陶瓦联机交互…")
        d.setAlignment(Qt.AlignCenter)
        d.setStyleSheet("color:#9FB1C7; font-size:12px; background:transparent;")
        self._add_centered(v, d)
        v.addStretch(1)

    def _page_title(self, v, text, desc):
        t = QLabel(text)
        t.setStyleSheet("color:#F4F8FF; font-size:20px; font-weight:800; background:transparent;")
        v.addWidget(t)
        d = QLabel(desc)
        d.setWordWrap(True)
        d.setStyleSheet("color:#C5D2E2; font-size:13px; background:transparent;")
        v.addWidget(d)
        v.addWidget(HLine())

    def _fill_create(self, v):
        self._page_title(v, "创建房间",
                         "在 Minecraft 中打开一个世界，按 Esc 选择「对局域网开放」，然后点下面的按钮。"
                         "陶瓦会自动找到已开放的存档并创建房间。")
        v.addSpacing(10)
        btn = QPushButton("  创建房间")
        btn.setObjectName("Primary")
        btn.setIcon(make_icon("world", "#FFFFFF", 16))
        btn.setCursor(Qt.PointingHandCursor)
        btn.setMinimumHeight(42)
        btn.setMinimumWidth(210)
        btn.clicked.connect(self._create_room)
        v.addWidget(btn, 0, Qt.AlignLeft)
        v.addSpacing(6)
        tip = QLabel("找不到存档？请确认游戏已经进入世界，并且在暂停菜单里打开了「对局域网开放」。"
                     "创建时会自动附加 EasyTier 社区在线中继节点，提高连接成功率。")
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#8194AC; font-size:11px; background:transparent;")
        v.addWidget(tip)
        v.addStretch(1)

    def _fill_join(self, v):
        self._page_title(v, "加入房间",
                         "把好友发来的房间码粘贴到下面，点「加入房间」。陶瓦会自动建立到房主的连接。")
        self.join_input = QLineEdit()
        self.join_input.setPlaceholderText("粘贴好友发来的房间码")
        self.join_input.setMinimumHeight(40)
        self.join_input.setText(self._join_code)
        self.join_input.textChanged.connect(self._on_join_text)
        self.join_input.returnPressed.connect(self._join_room)
        v.addWidget(self.join_input)
        row = QHBoxLayout()
        btn = QPushButton("  加入房间")
        btn.setObjectName("Primary")
        btn.setIcon(make_icon("globe", "#FFFFFF", 16))
        btn.setCursor(Qt.PointingHandCursor)
        btn.setMinimumHeight(40)
        btn.clicked.connect(self._join_room)
        row.addWidget(btn)
        paste = QPushButton("粘贴")
        paste.setObjectName("Ghost")
        paste.setCursor(Qt.PointingHandCursor)
        paste.setMinimumHeight(40)
        paste.clicked.connect(self._paste_code)
        row.addWidget(paste)
        row.addStretch(1)
        v.addLayout(row)
        tip = QLabel("房间码由房主在创建房间后生成，不是局域网端口地址。"
                     "加入时会自动附加与房主相同的社区在线中继节点，请双方使用同一个最新版启动器。")
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#8194AC; font-size:11px; background:transparent;")
        v.addWidget(tip)
        v.addStretch(1)

    def _fill_updates(self, v):
        self._page_title(v, "组件更新",
                         "陶瓦联机由独立组件提供。启动器当前固定使用 PCL 适配的 "
                         f"{tc.VERSION}，也可以检查上游最新版本或重新下载当前组件。")
        row = QHBoxLayout()
        state_cn = {"intact": "正常", "damaged": "文件损坏", "missing": "未安装",
                    "unsupported": "系统不支持"}.get(self._component_state, self._component_state)
        st = QLabel(f"当前组件：陶瓦联机 {tc.VERSION}（{state_cn}）")
        st.setStyleSheet("color:#D7E1EF; font-size:13px; background:transparent;")
        row.addWidget(st, 1)
        check = QPushButton("检查更新")
        check.setObjectName("Ghost")
        check.setCursor(Qt.PointingHandCursor)
        check.setMinimumHeight(36)
        check.clicked.connect(self._check_updates)
        check.setEnabled(not self._update_checking)
        if self._update_checking:
            check.setText("检查中…")
        row.addWidget(check)
        v.addLayout(row)
        if self._update_error:
            e = QLabel("检查更新失败：" + self._update_error)
            e.setWordWrap(True)
            e.setStyleSheet("color:#FFB4B4; font-size:12px; background:transparent;")
            v.addWidget(e)
        elif self._update_info:
            info = self._update_info
            if info.get("newer"):
                msg = (f"上游最新版本：{info.get('version')}（尚未由启动器适配，暂不自动安装；"
                       f"当前继续使用 {tc.VERSION}）")
            else:
                msg = f"上游最新版本：{info.get('version')}，当前已是最新适配版本。"
            u = QLabel(msg)
            u.setWordWrap(True)
            u.setStyleSheet("color:#D7E1EF; font-size:12px; background:transparent;")
            v.addWidget(u)
        v.addSpacing(6)
        brow = QHBoxLayout()
        repair = QPushButton("重新下载 / 修复组件")
        repair.setObjectName("Ghost")
        repair.setCursor(Qt.PointingHandCursor)
        repair.setMinimumHeight(36)
        repair.clicked.connect(self._repair_component)
        brow.addWidget(repair)
        stop = QPushButton("停用陶瓦联机")
        stop.setObjectName("Ghost")
        stop.setCursor(Qt.PointingHandCursor)
        stop.setMinimumHeight(36)
        stop.clicked.connect(self._stop_session)
        brow.addWidget(stop)
        brow.addStretch(1)
        v.addLayout(brow)
        tip = QLabel("创建 / 加入房间时会自动从 EasyTier 社区监测站取在线公共节点并附加到请求中，"
                     "与陶瓦内置节点合并使用；这一步只影响本启动器的联机，不会修改游戏文件。"
                     "如果对方一直正在连接，可以点「复制联机日志」把日志发给开发者排查。")
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#8194AC; font-size:11px; background:transparent;")
        v.addWidget(tip)
        v.addStretch(1)

    def _fill_room(self, v, room):
        st = str(room.get("state") or "")
        if st in self.FLOW_LABELS:
            v.addStretch(1)
            t = QLabel(self.FLOW_LABELS[st])
            t.setAlignment(Qt.AlignCenter)
            t.setWordWrap(True)
            t.setStyleSheet("color:#F1F6FF; font-size:19px; font-weight:700; background:transparent;")
            self._add_centered(v, t)
            d = QLabel("请保持 Minecraft 世界开放，稍等片刻…")
            d.setAlignment(Qt.AlignCenter)
            d.setWordWrap(True)
            d.setStyleSheet("color:#9FB1C7; font-size:12px; background:transparent;")
            self._add_centered(v, d)
            cancel = QPushButton("返回大厅")
            cancel.setObjectName("Ghost")
            cancel.setCursor(Qt.PointingHandCursor)
            cancel.setMinimumHeight(36)
            cancel.clicked.connect(self._leave_room)
            self._add_centered(v, cancel)
            self._add_centered(v, self._log_button())
            v.addStretch(1)
            return
        if st == "exception":
            v.addSpacing(20)
            t = QLabel("连接失败")
            t.setStyleSheet("color:#FFD1D1; font-size:20px; font-weight:800; background:transparent;")
            v.addWidget(t)
            d = QLabel(self._exception_text(room.get("type")))
            d.setWordWrap(True)
            d.setStyleSheet("color:#D7E1EF; font-size:13px; background:transparent;")
            v.addWidget(d)
            back = QPushButton("返回大厅")
            back.setObjectName("Primary")
            back.setCursor(Qt.PointingHandCursor)
            back.setMinimumHeight(40)
            back.setMinimumWidth(160)
            back.clicked.connect(self._leave_room)
            v.addWidget(back, 0, Qt.AlignLeft)
            v.addWidget(self._log_button(), 0, Qt.AlignLeft)
            v.addStretch(1)
            return
        host = st == "host-ok"
        if not host and st != "guest-ok":
            return
        v.addSpacing(6)
        t = QLabel("房间已创建" if host else "已加入房间")
        t.setStyleSheet("color:#F4F8FF; font-size:21px; font-weight:800; background:transparent;")
        self._add_centered(v, t)
        desc = QLabel(self._state_text(room))
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        desc.setStyleSheet("color:#C8D5E6; font-size:13px; background:transparent;")
        self._add_centered(v, desc)
        value = str((room.get("room") or "") if host else (room.get("url") or "")).strip()
        if not value:
            value = "（等待陶瓦返回）"
        val = QLabel(value)
        val.setAlignment(Qt.AlignCenter)
        val.setWordWrap(True)
        val.setTextInteractionFlags(Qt.TextSelectableByMouse)
        val.setStyleSheet(
            "QLabel{color:%s; font-size:%dpx; font-weight:800;"
            " background:rgba(255,255,255,18); border:1px solid rgba(255,255,255,26);"
            " border-radius:14px; padding:16px 18px;}" % (_accent(), 22 if host else 18))
        self._add_centered(v, val)
        copy = QPushButton("复制房间码" if host else "复制地址")
        copy.setObjectName("Primary")
        copy.setCursor(Qt.PointingHandCursor)
        copy.setMinimumHeight(38)
        copy.setMinimumWidth(150)
        copy.clicked.connect(lambda _=False, text=value, b=copy: self._copy(text, b))
        self._add_centered(v, copy)
        members = self._room_members(room)
        if members:
            ml = QLabel("房间成员：" + "、".join(members))
            ml.setAlignment(Qt.AlignCenter)
            ml.setWordWrap(True)
            ml.setStyleSheet("color:#B7C7DB; font-size:12px; background:transparent;")
            self._add_centered(v, ml)
        leave = QPushButton("退出房间" if host else "退出房间")
        leave.setObjectName("Ghost")
        leave.setCursor(Qt.PointingHandCursor)
        leave.setMinimumHeight(36)
        leave.clicked.connect(self._leave_room)
        self._add_centered(v, leave)
        self._add_centered(v, self._log_button())
        v.addStretch(1)

    def _log_button(self):
        b = QPushButton("复制联机日志")
        b.setObjectName("Ghost")
        b.setCursor(Qt.PointingHandCursor)
        b.setMinimumHeight(32)
        b.setToolTip("读取陶瓦帮助进程的 application.log 并复制到剪贴板，便于排查连接失败")
        b.clicked.connect(self._copy_log)
        return b

    # ------------------------------------------------------------ 输入 / 复制
    def _on_join_text(self, text):
        self._join_code = text

    def _paste_code(self):
        try:
            text = QGuiApplication.clipboard().text() or ""
        except Exception:
            text = ""
        if text:
            self._join_code = text.strip()
            if getattr(self, "join_input", None) is not None:
                self.join_input.setText(self._join_code)

    def _copy(self, text, button=None):
        try:
            QGuiApplication.clipboard().setText(text)
        except Exception:
            pass
        if button is not None:
            try:
                old = button.text()
                button.setText("已复制")
                QTimer.singleShot(1300, lambda b=button, t=old: self._restore_btn(b, t))
            except Exception:
                pass

    @staticmethod
    def _restore_btn(button, text):
        try:
            button.setText(text)
        except RuntimeError:
            pass

    def _copy_log(self):
        if self._session is None:
            return
        session = self._session
        gen = self._gen
        job = run_job(lambda sig: session.read_log(timeout=3))

        def done(text):
            if gen != self._gen:
                return
            text = str(text or "")
            try:
                QGuiApplication.clipboard().setText(text)
            except Exception:
                pass
            try:
                self.win.show_toast("已复制陶瓦联机日志", f"{len(text)} 字符 · 可直接发给开发者", seconds=3)
            except Exception:
                pass

        def failed(err):
            try:
                self.win.show_toast("读取联机日志失败", str(err).splitlines()[0][:80], seconds=3)
            except Exception:
                pass

        job.signals.done.connect(done)
        job.signals.error.connect(failed)

    # ------------------------------------------------------------ 后台动作
    def _set_busy(self, text):
        self._busy = str(text or "")
        if self._busy:
            self._error = ""
            self._set_status(self._busy)
        self._render()

    def _enable(self):
        if self._busy or self._closing:
            return
        self._error = ""
        self._busy = "正在准备陶瓦联机组件…"
        self._set_status(self._busy)
        self._render()
        gen = self._gen

        def work(sig):
            def cb(pct, text):
                try:
                    sig.progress.emit(int(pct), str(text))
                except Exception:
                    pass
            return tc.start_session(progress=cb)

        job = run_job(work)
        job.signals.progress.connect(self._on_enable_progress)
        job.signals.done.connect(lambda session, g=gen: self._on_enabled(session, g))
        job.signals.error.connect(lambda msg, g=gen: self._on_action_error(msg, g))

    def _on_enable_progress(self, pct, text):
        if not self._busy:
            return
        if text:
            self._busy = text
            self._set_status(text)

    def _on_enabled(self, session, gen):
        if gen != self._gen or self._closing:
            try:
                session.stop()
            except Exception:
                pass
            return
        self._session = session
        self._busy = ""
        self._error = ""
        self._room = None
        self._poll_fail = 0
        self._component_state = tc.component_state()
        self.poll_timer.start(500)
        self._render()
        QTimer.singleShot(0, self._poll)

    def _on_action_error(self, msg, gen=None):
        if gen is not None and gen != self._gen:
            return
        self._busy = ""
        self._error = str(msg or "操作失败")
        self._set_status("错误：" + self._error)
        self._render()

    def _do_session_action(self, label, fn, gen):
        if self._closing or gen != self._gen:
            return
        self._busy = ""
        self._error = ""
        self._render()
        QTimer.singleShot(0, self._poll)

    def _start_action(self, busy_text, fn, need_nodes=False):
        if self._busy or self._session is None or self._closing:
            return
        self._error = ""
        self._busy = busy_text
        self._render()
        self._set_status(busy_text)
        gen = self._gen
        session = self._session

        def work(sig):
            if need_nodes:
                # public_nodes 非 refresh 调用立即返回（动态缓存 / 兜底在线节点）
                nodes = tc.public_nodes()
                return fn(session, nodes)
            return fn(session)

        job = run_job(work)
        job.signals.done.connect(lambda *_, g=gen: self._do_session_action("", None, g))
        job.signals.error.connect(lambda msg, g=gen: self._on_action_error(msg, g))

    def _create_room(self):
        self._start_action("正在发起建房…",
                           lambda s, ns: s.create(self._player_name(), public_nodes=ns),
                           need_nodes=True)

    def _join_room(self):
        code = str(self._join_code or "").strip()
        if not code:
            self._error = "请输入好友发来的房间码。"
            self._render()
            return
        self._start_action("正在加入房间…",
                           lambda s, ns: s.join(code, self._player_name(), public_nodes=ns),
                           need_nodes=True)

    def _leave_room(self):
        self._start_action("正在退出房间…", lambda s: s.leave())

    def _poll(self):
        if self._session is None or self._polling or self._busy or self._closing:
            return
        session = self._session
        gen = self._gen
        self._polling = True
        job = run_job(lambda sig: session.read_state(timeout=2.5))

        def done(state):
            self._polling = False
            if gen != self._gen or session is not self._session or self._closing:
                return
            self._poll_fail = 0
            self._room = state if isinstance(state, dict) else {}
            if self._error.startswith("与陶瓦联机通信失败"):
                self._error = ""
            if self._signature() != self._last_sig:
                self._render()
            else:
                self._maybe_clear_busy_room_message()

        def failed(err):
            self._polling = False
            if gen != self._gen or session is not self._session or self._closing:
                return
            self._poll_fail += 1
            if self._poll_fail >= 3:
                self._error = "与陶瓦联机通信失败：" + str(err).splitlines()[0][:100]
                self._render()
            else:
                QTimer.singleShot(500, self._poll)

        job.signals.done.connect(done)
        job.signals.error.connect(failed)

    def _maybe_clear_busy_room_message(self):
        # 房间状态没变化时清掉旧的临时错误提示即可
        if self._error and not self._error.startswith("与陶瓦联机通信失败"):
            return
        txt = self.status_line.text()
        if txt.startswith(("正在查找", "正在发起", "正在加入", "正在退出")):
            self._set_status("")

    # ------------------------------------------------------------ 组件页 / 生命周期
    def _check_updates(self):
        if self._update_checking:
            return
        self._update_checking = True
        self._update_error = ""
        self._render()
        job = run_job(lambda sig: tc.check_latest(timeout=8))

        def done(info):
            self._update_checking = False
            self._update_info = info
            self._render()

        def failed(err):
            self._update_checking = False
            self._update_error = str(err).splitlines()[0][:120]
            self._render()

        job.signals.done.connect(done)
        job.signals.error.connect(failed)

    def _repair_component(self):
        if self._busy or self._closing:
            return
        self._stop_for_repair()
        self._busy = "正在重新下载陶瓦联机组件…"
        self._set_status(self._busy)
        self._render()
        gen = self._gen

        def work(sig):
            def cb(pct, text):
                try:
                    sig.progress.emit(int(pct), str(text))
                except Exception:
                    pass
            return tc.ensure_component(progress=cb, force=True)

        job = run_job(work)
        job.signals.progress.connect(self._on_enable_progress)
        job.signals.done.connect(lambda *_, g=gen: self._on_repaired(g))
        job.signals.error.connect(lambda msg, g=gen: self._on_action_error(msg, g))

    def _on_repaired(self, gen):
        if gen != self._gen:
            return
        self._busy = ""
        self._error = ""
        self._component_state = tc.component_state()
        self._render()

    def _stop_for_repair(self):
        self.poll_timer.stop()
        self._gen += 1
        sess = self._session
        self._session = None
        self._room = None
        self._polling = False
        if sess is not None:
            try:
                sess.stop()
            except Exception:
                pass

    def _stop_session(self):
        if self._closing:
            return
        self._stop_for_repair()
        self._busy = ""
        self._error = ""
        self._component_state = tc.component_state()
        self._render()

    def refresh(self):
        """进入联机页时调用：只刷新组件状态，不重启已有大厅或房间。"""
        if self._closing:
            return
        self._component_state = tc.component_state()
        if self._session is not None and not self._busy:
            QTimer.singleShot(0, self._poll)
        # 后台更新 EasyTier 社区公共节点缓存；不阻塞界面，拿不到就用内置兜底节点
        if os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen":
            try:
                job = run_job(lambda sig: tc.maybe_refresh_public_nodes(timeout=5))
                job.signals.error.connect(lambda _e: None)
            except Exception:
                pass
        if self._signature() != self._last_sig:
            self._render()

    def shutdown(self):
        """主窗口关闭时调用：停止轮询并结束由本启动器管理的陶瓦帮助进程。"""
        self._closing = True
        try:
            self.poll_timer.stop()
        except Exception:
            pass
        self._gen += 1
        self._polling = False
        sess = self._session
        self._session = None
        self._room = None
        if sess is not None:
            try:
                sess.stop()
            except Exception:
                pass
