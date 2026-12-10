import io

root = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"

# ---------- 1) config 默认项
p = root + r"\core\config.py"
src = io.open(p, encoding="utf-8").read()
old = '''    "music_volume": 70,
}'''
new = '''    "music_volume": 70,
    "server_base": "",
    "site_account": {},
    "update_skip": "",
}'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("config ok")

# ---------- 2) account.py 补 import
p = root + r"\core\account.py"
src = io.open(p, encoding="utf-8").read()
src = src.replace("import urllib.request\n", "import urllib.error\nimport urllib.request\n", 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("account import ok")

# ---------- 3) main_window：标题栏账号按钮 + 启动检查更新
p = root + r"\ui\main_window.py"
src = io.open(p, encoding="utf-8").read()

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
assert old in src
src = src.replace(old, new)

old = '''    def _place_music(self):'''
new = '''    # ---------- 账号 / 更新 ----------
    def refresh_site_account(self):
        from ..core import account as _acc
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
        if self._updating:
            return
        self._updating = True

        def work(_sig):
            from ..core.update import check
            return check(base)

        job = run_job(work)
        self._upd_job = job

        def done(res):
            self._updating = False
            res = res or {}
            if not res.get("ok") or not res.get("need"):
                if not silent:
                    if res.get("ok"):
                        self.show_toast(f"已是最新版本 v{res.get('current')}")
                    else:
                        self.show_toast("检查更新失败：" + str(res.get("error")))
                return
            if cfg.get("update_skip") == res.get("version"):
                return
            from .update_dialog import UpdateDialog
            dlg = UpdateDialog(self, res)
            if not dlg.exec():
                cfg["update_skip"] = res.get("version")
                cfg.save()
        job.signals.done.connect(done)
        job.signals.error.connect(lambda m: (setattr(self, "_updating", False),
                                             self.show_toast("检查更新失败：" + str(m))))

    def _place_music(self):'''
assert old in src
src = src.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("main_window ok")
