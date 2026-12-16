from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "ui" / "pages.py"
t = P.read_text("utf-8")

anchor = '''        lay.addWidget(fx_card)
        self._sync_glass_btn()
'''
new = '''        lay.addWidget(fx_card)
        self._sync_glass_btn()

        mini_card = Card()
        mv = QVBoxLayout(mini_card)
        mv.setContentsMargins(20, 18, 20, 20)
        mv.setSpacing(10)
        mv.addWidget(label("极简首页", "H2"))
        mv.addWidget(label("只留一个单屏启动页（左侧账号 + 启动游戏，右侧留白，"
                          "无侧栏）。想回到完整界面点右上角「退出极简」，或在这里关掉。", "MutedSm"))
        mrow = QHBoxLayout()
        mrow.setSpacing(10)
        self.min_btn = QPushButton()
        self.min_btn.setCursor(Qt.PointingHandCursor)
        self.min_btn.setCheckable(True)
        self.min_btn.setChecked(bool(cfg.get("minimal_home")))
        self.min_btn.setFixedHeight(34)
        self.min_btn.setMinimumWidth(96)
        self.min_btn.clicked.connect(self.toggle_minimal)
        mrow.addWidget(self.min_btn)
        mrow.addStretch(1)
        mv.addLayout(mrow)
        lay.addWidget(mini_card)
        self._sync_min_btn()
'''
assert anchor in t
t = t.replace(anchor, new, 1)

# 方法插在 toggle_glass 前面
old_def = '''    def toggle_glass(self):'''
add = '''    def _sync_min_btn(self):
        on = bool(cfg.get("minimal_home"))
        self.min_btn.setChecked(on)
        self.min_btn.setText("已开启" if on else "已关闭")
        self.min_btn.setStyleSheet(
            "QPushButton{background:%s; color:#FFFFFF; border:1px solid #FFFFFF; "
            "border-radius:13px; padding:0 18px; font-size:13px; font-weight:700;}" % PRIMARY
            if on else
            "QPushButton{background:rgba(255,255,255,0.6); color:%s; border:1px solid %s; "
            "border-radius:13px; padding:0 18px; font-size:13px;}" % (MUTED, BORDER))

    def toggle_minimal(self):
        on = bool(self.min_btn.isChecked())
        cfg["minimal_home"] = on
        cfg.save()
        self._sync_min_btn()
        if hasattr(self.win, "set_minimal"):
            self.win.set_minimal(on)
        self.tip.setText("极简首页已%s" % ("开启" if on else "关闭"))

    def toggle_glass(self):'''
assert old_def in t
t = t.replace(old_def, add, 1)
P.write_text(t, "utf-8")
print("settings card added")
