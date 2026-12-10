import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\pages.py"
src = io.open(p, encoding="utf-8").read()

old = '''        lay.addWidget(self._music_card())
'''
new = '''        lay.addWidget(self._music_card())
        lay.addWidget(self._server_card())
'''
assert old in src
src = src.replace(old, new, 1)

old = '''    def _music_card(self):'''
new = '''    def _server_card(self):
        from ..core import account as _acc
        card = Card()
        sv = QVBoxLayout(card)
        sv.setContentsMargins(20, 18, 20, 20)
        sv.setSpacing(12)
        sv.addWidget(label("服务器与服务", "H2"))
        sv.addWidget(label(
            "填你自己 VPS 的站点地址（放好 version.json 和 api/ 就行）："
            "启动时自动比对版本弹更新提示；账号登录也走这个地址。", "MutedSm", wrap=True))

        r = QHBoxLayout()
        r.addWidget(label("服务器地址", "Muted"))
        self.server_base = QLineEdit()
        self.server_base.setPlaceholderText("例如 https://mc.jia520.top")
        r.addWidget(self.server_base, 1)
        sv.addLayout(r)

        br = QHBoxLayout()
        br.setSpacing(10)
        chk = QPushButton("  检查更新")
        chk.setObjectName("Ghost")
        chk.setIcon(make_icon("refresh", PRIMARY_DARK, 15))
        chk.setCursor(Qt.PointingHandCursor)
        chk.setMinimumHeight(34)
        chk.clicked.connect(self.check_update_now)
        br.addWidget(chk)
        acc_btn = QPushButton("  账号登录")
        acc_btn.setObjectName("Ghost")
        acc_btn.setIcon(make_icon("user", PRIMARY_DARK, 15))
        acc_btn.setCursor(Qt.PointingHandCursor)
        acc_btn.setMinimumHeight(34)
        acc_btn.clicked.connect(self.open_account)
        br.addWidget(acc_btn)
        br.addStretch(1)
        sv.addLayout(br)

        a = _acc.current()
        self.server_state = label(
            (f"已登录：{a.get('username')}" if _acc.is_logged_in() else "未登录 JiaMC 账号"), "MutedSm")
        sv.addWidget(self.server_state)
        return card

    def check_update_now(self):
        base = self.server_base.text().strip().rstrip("/")
        if base and base != (cfg.get("server_base") or ""):
            cfg["server_base"] = base
            cfg.save()
        self.win.check_update(silent=False)
        self.tip.setText("正在检查更新…")

    def open_account(self):
        from .account_dialog import SiteAccountDialog
        from ..core import account as _acc
        dlg = SiteAccountDialog(self.win)
        if dlg.exec():
            a = _acc.current()
            self.server_state.setText(f"已登录：{a.get('username')}")
            self.win.refresh_site_account()
            self.win.show_toast("账号登录成功")

    def _music_card(self):'''
assert old in src
src = src.replace(old, new, 1)

old = '''        self.ms_cid.setText(str(cfg.get("ms_client_id") or ""))'''
new = '''        self.ms_cid.setText(str(cfg.get("ms_client_id") or ""))
        self.server_base.setText(str(cfg.get("server_base") or ""))'''
assert old in src
src = src.replace(old, new, 1)

old = '''        cfg["music_volume"] = int(self.music_vol.value())'''
new = '''        cfg["music_volume"] = int(self.music_vol.value())
        base = self.server_base.text().strip().rstrip("/")
        if base != (cfg.get("server_base") or ""):
            cfg["server_base"] = base'''
assert old in src
src = src.replace(old, new, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("settings server card ok")
