"""头像取正版皮肤头部 + 设置页主题切换。"""
from pathlib import Path

# ---------------- pages.py ----------------
p = Path("ui/pages.py")
s = p.read_text("utf-8")

def rep(old, new, tag=""):
    global s
    if old not in s:
        print("MISS", tag or old[:50])
        return False
    s = s.replace(old, new, 1)
    return True

rep("from core import mods as mods_api\n",
    "from core import mods as mods_api\nfrom core import skin as skin_api\n", "import skin")

rep("""from .theme import (BORDER, MUTED, PRIMARY, PRIMARY_DARK, PRIMARY_SOFT, Avatar,
                    Badge, Card, GradientCard, HLine, icon_button, label,
                    make_icon)""",
    """from .theme import (BORDER, MUTED, PRIMARY, PRIMARY_DARK, PRIMARY_SOFT, Avatar,
                    Badge, Card, GradientCard, HLine, icon_button, label,
                    make_icon, theme_names)
from . import theme as _theme""", "theme import")

# 首页账户卡：登录后拉皮肤头像
rep("""            self.name_label.setText(name)
            self.mode_label.setText("微软正版")
            self.avatar.setText_initial(name)
            self.login_btn.setText("退出登录")""",
    """            self.name_label.setText(name)
            self.mode_label.setText("微软正版")
            self.avatar.setText_initial(name)
            self._load_skin(acc)
            self.login_btn.setText("退出登录")""", "home avatar")

rep("""            self.name_label.setText(name)
            self.mode_label.setText("离线模式")
            self.avatar.setText_initial(name)
            self.login_btn.setText("微软登录")""",
    """            self.name_label.setText(name)
            self.mode_label.setText("离线模式")
            self.avatar.setText_initial(name)
            self.avatar.clear_pixmap()
            self.login_btn.setText("微软登录")""", "home avatar offline")

rep("""    def on_account_click(self):
        from .msa_dialog import MSALoginDialog""",
    """    def _load_skin(self, acc):
        uuid = acc.get("uuid") or ""
        if not uuid:
            return
        name = acc.get("name") or ""
        url = acc.get("skin") or ""
        job = run_job(lambda sig: skin_api.ensure_head(uuid, name, url))
        job.signals.done.connect(self._on_skin)
        job.signals.error.connect(lambda _e: None)

    def _on_skin(self, path):
        if path:
            self.avatar.set_pixmap_path(path)

    def on_account_click(self):
        from .msa_dialog import MSALoginDialog""", "load skin method")

# 设置页：主题卡片
rep("""        lay.addWidget(card)

        foot = QHBoxLayout()""",
    """        lay.addWidget(card)

        theme_card = Card()
        tv = QVBoxLayout(theme_card)
        tv.setContentsMargins(20, 18, 20, 20)
        tv.setSpacing(12)
        tv.addWidget(label("主题配色", "H2"))
        tv.addWidget(label("点一下立即生效，会写进配置，下次启动沿用。", "MutedSm"))
        trow = QHBoxLayout()
        trow.setSpacing(10)
        self.theme_btns = []
        for key, text in theme_names():
            b = QPushButton(text)
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(34)
            b.clicked.connect(lambda _=False, k=key: self.apply_theme(k))
            trow.addWidget(b)
            self.theme_btns.append((key, b))
        trow.addStretch(1)
        tv.addLayout(trow)
        lay.addWidget(theme_card)

        foot = QHBoxLayout()""", "theme card")

rep("""        self.ms_cid.setText(str(cfg.get("ms_client_id") or ""))""",
    """        self.ms_cid.setText(str(cfg.get("ms_client_id") or ""))
        self._sync_theme_buttons()""", "load theme")

rep("""    def browse_dir(self):""",
    """    def _theme_chip_style(self, swatch, checked):
        if checked:
            return (f"QPushButton{{background:{swatch}; color:#FFFFFF; border:none;"
                    "border-radius:9px; padding:7px 16px; font-weight:600;}")
        return ("QPushButton{background:#FFFFFF; color:#4B5563; border:1px solid #E3E8EF;"
                "border-radius:9px; padding:7px 16px; font-weight:600;}"
                f"QPushButton:hover{{border-color:{swatch}; color:{swatch};}}")

    def _sync_theme_buttons(self):
        cur = _theme.current_theme()
        for key, btn in getattr(self, "theme_btns", []):
            swatch = _theme.PALETTES[key]["swatch"]
            btn.setStyleSheet(self._theme_chip_style(swatch, key == cur))

    def apply_theme(self, key):
        _theme.set_theme(key)
        cfg["theme"] = key
        cfg.save()
        self._sync_theme_buttons()
        self.tip.setText("主题已切换")
        QTimer.singleShot(2200, lambda: self.tip.setText(""))
        if hasattr(self.win, "retheme"):
            self.win.retheme()

    def browse_dir(self):""", "apply theme")

rep("""        cfg["ms_client_id"] = self.ms_cid.text().strip()""",
    """        cfg["ms_client_id"] = self.ms_cid.text().strip()
        cfg["theme"] = _theme.current_theme()""", "save theme")

p.write_text(s, "utf-8")
print("pages patched")

# ---------------- main_window.py ----------------
p = Path("ui/main_window.py")
s = p.read_text("utf-8")
rep("""        self.user_label.setText(name)
        self.avatar.setText_initial(name)""",
    """        self.user_label.setText(name)
        self.avatar.setText_initial(name)
        self._load_skin(acc)

    def _load_skin(self, acc):
        uuid = (acc or {}).get("uuid") or ""
        if not (acc or {}).get("access_token") or not uuid:
            self.avatar.clear_pixmap()
            return
        from core import skin as skin_api

        job = run_job(lambda sig: skin_api.ensure_head(uuid, acc.get("name") or "",
                                                       acc.get("skin") or ""))
        job.signals.done.connect(lambda p: self.avatar.set_pixmap_path(p) if p else None)
        job.signals.error.connect(lambda _e: None)""", "sidebar skin")

rep("""    def select(self, index):""",
    """    def retint(self):
        for idx, (_, icon) in enumerate(self.ITEMS):
            b = self.buttons[idx]
            b.setIcon(make_icon(icon, PRIMARY_DARK if b.isChecked() else "#8B95A3", 18))

    def select(self, index):""", "sidebar retint")

rep("""    def goto_page(self, index):""",
    """    def retheme(self):
        if hasattr(self, "sidebar"):
            self.sidebar.retint()
        for w in self.findChildren(Card):
            w.update()
        self.update()

    def goto_page(self, index):""", "main retheme")

p.write_text(s, "utf-8")
print("mainwindow patched")