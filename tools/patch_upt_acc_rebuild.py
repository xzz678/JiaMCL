import io

root = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"

# ---------------- main_window ----------------
p = root + r"\ui\main_window.py"
src = io.open(p, encoding="utf-8").read()

src = src.replace("from PySide6.QtCore import QPoint, Qt",
                  "from PySide6.QtCore import QPoint, Qt, QTimer", 1)

old = '''        lay.addWidget(title)
        lay.addStretch(1)
        if not IS_MAC:'''
new = '''        lay.addWidget(title)
        lay.addStretch(1)
        self.account_btn = QPushButton("  登录")
        self.account_btn.setObjectName("Ghost")
        self.account_btn.setCursor(Qt.PointingHandCursor)
        self.account_btn.setIcon(make_icon("user", _theme.PRIMARY_DARK, 14))
        self.account_btn.setFixedHeight(28)
        self.account_btn.setToolTip("登录 / 注册 JiaMC 账号")
        self.account_btn.clicked.connect(win.open_account)
        lay.addWidget(self.account_btn)
        lay.addSpacing(4)
        if not IS_MAC:'''
assert old in src, "titlebar"
src = src.replace(old, new, 1)

old = '''        self.sidebar.refresh_user()
        self.ensure_manifest()
        self._init_music()'''
new = '''        self.sidebar.refresh_user()
        self.refresh_site_account()
        self.ensure_manifest()
        self._init_music()
        # 启动 2 秒后静默查一次新版本（设置过服务器地址才查）
        self._updating = False
        self._upd_job = None
        QTimer.singleShot(2000, lambda: self.check_update(silent=True))'''
assert old in src, "init"
src = src.replace(old, new, 1)

old = '''    def _place_music(self):'''
new = '''    # ---------- 账号 / 更新 ----------
    def refresh_site_account(self):
        from core import account as _acc
        if _acc.is_logged_in():
            self.titlebar.account_btn.setText("  " + str(_acc.current().get("username")))
        else:
            self.titlebar.account_btn.setText("  登录")

    def open_account(self):
        from .account_dialog import SiteAccountDialog
        dlg = SiteAccountDialog(self)
        if dlg.exec():
            self.refresh_site_account()
            self.show_toast("账号登录成功")

    def check_update(self, silent=False):
        base = cfg.get("server_base") or ""
        if not base:
            if not silent:
                self.show_toast("先去 设置 → 服务器与服务 填服务器地址")
            return
        if getattr(self, "_updating", False):
            return
        self._updating = True

        from core.update import check
        job = run_job(lambda _sig: check(base))
        self._upd_job = job

        def done(res):
            self._updating = False
            res = res or {}
            if not res.get("ok"):
                if not silent:
                    self.show_toast("检查更新失败：" + str(res.get("error")))
                return
            if not res.get("need"):
                if not silent:
                    self.show_toast(f"已是最新版本 v{res.get('current')}")
                return
            if cfg.get("update_skip") == res.get("version"):
                return
            from .update_dialog import UpdateDialog
            dlg = UpdateDialog(self, res)
            if not dlg.exec():
                cfg["update_skip"] = res.get("version")
                cfg.save()

        def fail(msg):
            self._updating = False
            if not silent:
                self.show_toast("检查更新失败：" + str(msg))

        job.signals.done.connect(done)
        job.signals.error.connect(fail)

    def _place_music(self):'''
assert old in src, "methods"
src = src.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("main_window ok")

# ---------------- pages.py ----------------
p = root + r"\ui\pages.py"
src = io.open(p, encoding="utf-8").read()

old = '''        lay.addWidget(self._music_card())
'''
new = '''        lay.addWidget(self._music_card())
        lay.addWidget(self._server_card())
'''
assert old in src, "add card"
src = src.replace(old, new, 1)

old = '''    def _music_card(self):'''
new = '''    def _server_card(self):
        from core import account as _acc
        card = Card()
        sv = QVBoxLayout(card)
        sv.setContentsMargins(20, 18, 20, 20)
        sv.setSpacing(12)
        sv.addWidget(label("服务器与服务", "H2"))
        sv.addWidget(label(
            "填你自己 VPS 的站点地址（放好 version.json 和 api/ 就行）："
            "启动时自动比对版本弹更新提示，账号登录也走这个地址。", "MutedSm", wrap=True))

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

        self.server_state = label(
            (f"已登录：{_acc.current().get('username')}" if _acc.is_logged_in()
             else "未登录 JiaMC 账号"), "MutedSm")
        sv.addWidget(self.server_state)
        return card

    def check_update_now(self):
        base = self.server_base.text().strip().rstrip("/")
        if base != (cfg.get("server_base") or ""):
            cfg["server_base"] = base
            cfg.save()
        self.win.check_update(silent=False)
        self.tip.setText("正在检查更新…")

    def open_account(self):
        from .account_dialog import SiteAccountDialog
        from core import account as _acc
        dlg = SiteAccountDialog(self.win)
        if dlg.exec():
            self.server_state.setText(f"已登录：{_acc.current().get('username')}")
            self.win.refresh_site_account()
            self.win.show_toast("账号登录成功")

    def _music_card(self):'''
assert old in src, "server card"
src = src.replace(old, new, 1)

old = '''        self.ms_cid.setText(str(cfg.get("ms_client_id") or ""))'''
new = '''        self.ms_cid.setText(str(cfg.get("ms_client_id") or ""))
        self.server_base.setText(str(cfg.get("server_base") or ""))'''
assert old in src, "load values"
src = src.replace(old, new, 1)

old = '''        cfg["music_volume"] = int(self.music_vol.value())'''
new = '''        cfg["music_volume"] = int(self.music_vol.value())
        cfg["server_base"] = self.server_base.text().strip().rstrip("/")'''
assert old in src, "save"
src = src.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("pages ok")
