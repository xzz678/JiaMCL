import pathlib

root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")


def patch(rel, pairs, marker=None):
    p = root / rel
    s = p.read_text("utf-8")
    if marker and marker in s:
        print("skip (already)", rel)
        return
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            raise SystemExit(f"{rel}: hit {n} for {old[:60]!r}")
        s = s.replace(old, new)
    p.write_text(s, "utf-8")
    print("patched", rel)


# ---------------- 账号管理弹窗：加“外置登录”按钮 + 账号类型显示
patch("ui/dialogs.py", [
    ('''        off = QPushButton("  添加离线账号")
        off.setObjectName("Ghost")
        off.setCursor(Qt.PointingHandCursor)
        off.clicked.connect(self.add_offline)
        row.addWidget(off)''',
     '''        off = QPushButton("  添加离线账号")
        off.setObjectName("Ghost")
        off.setCursor(Qt.PointingHandCursor)
        off.clicked.connect(self.add_offline)
        row.addWidget(off)
        ext = QPushButton("  外置登录")
        ext.setObjectName("Ghost")
        ext.setCursor(Qt.PointingHandCursor)
        ext.clicked.connect(self.add_authlib)
        row.addWidget(ext)'''),
    ('''            kind = "微软正版" if acc.get("access_token") else "离线"''',
     '''            acc_type = (acc.get("type") or "").lower()
            if acc_type == "authlib":
                kind = f"{acc.get('server') or '外置登录'} · 外置登录"
            elif acc.get("access_token"):
                kind = "微软正版"
            else:
                kind = "离线"'''),
    ('''    def add_offline(self):''',
     '''    def add_authlib(self):
        from .authlib_dialog import AuthlibLoginDialog
        dlg = AuthlibLoginDialog(self.win)
        if dlg.exec() == QDialog.Accepted and dlg.account:
            try:
                self.win.home.refresh_account()
                self.win.sidebar.refresh_user()
            except Exception:
                pass
        self._fill()

    def add_offline(self):'''),
], marker="add_authlib")

# ---------------- 首页账号卡：显示外置登录类型
patch("ui/pages.py", [
    ('''            self.name_label.setText(name)
            self.mode_label.setText("微软正版")
            self.avatar.setText_initial(name)
            self._load_skin(acc)''',
     '''            self.name_label.setText(name)
            if (acc.get("type") or "").lower() == "authlib":
                self.mode_label.setText(f"{acc.get('server') or '外置登录'} 正版")
            else:
                self.mode_label.setText("微软正版")
            self.avatar.setText_initial(name)
            self._load_skin(acc)'''),
    ('''            self.login_btn.setText("微软登录")''',
     '''            self.login_btn.setText("登录账号")'''),
    ('''        job = run_job(lambda sig: skin_api.ensure_head(uuid, name, url))''',
     '''        root = acc.get("api_root") or ""
        job = run_job(lambda sig: skin_api.ensure_head(uuid, name, url, api_root=root))'''),
], marker="外置登录\" or \"外置登录")

# ---------------- 侧栏：账号类型
patch("ui/main_window.py", [
    ('''        if acc.get("access_token") and acc.get("uuid"):
            name = acc.get("name") or "Player"
            self.mode_label.setText("微软正版")''',
     '''        if acc.get("access_token") and acc.get("uuid"):
            name = acc.get("name") or "Player"
            if (acc.get("type") or "").lower() == "authlib":
                self.mode_label.setText(f"{acc.get('server') or '外置登录'} 正版")
            else:
                self.mode_label.setText("微软正版")'''),
    ('''        job = run_job(lambda sig: skin_api.ensure_head(uuid, acc.get("name") or "",
                                                       acc.get("skin") or ""))''',
     '''        job = run_job(lambda sig: skin_api.ensure_head(
            uuid, acc.get("name") or "", acc.get("skin") or "",
            api_root=acc.get("api_root") or ""))'''),
], marker="外置登录\" or \"外置登录")
print("ok")