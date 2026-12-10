from pathlib import Path

root = Path(__file__).resolve().parent.parent

# ---------------- 1) 联机页：版本下拉 + 按所选实例安装
p = root / "ui" / "pages_extra.py"
t = p.read_text("utf-8")

old = '''        e4row = QHBoxLayout()
        e4row.setSpacing(10)
        self.e4_btn = QPushButton("  下载并装到当前实例")
        self.e4_btn.setObjectName("Primary")
        self.e4_btn.setIcon(make_icon("download", "#FFFFFF", 15))
        self.e4_btn.setCursor(Qt.PointingHandCursor)
        self.e4_btn.setMinimumHeight(36)
        self.e4_btn.clicked.connect(self.install_e4mc)
        e4row.addWidget(self.e4_btn)
        e4row.addStretch(1)
        ev.addLayout(e4row)'''
new = '''        e4row = QHBoxLayout()
        e4row.setSpacing(10)
        self.e4_btn = QPushButton("  下载并安装")
        self.e4_btn.setObjectName("Primary")
        self.e4_btn.setIcon(make_icon("download", "#FFFFFF", 15))
        self.e4_btn.setCursor(Qt.PointingHandCursor)
        self.e4_btn.setMinimumHeight(36)
        self.e4_btn.clicked.connect(self.install_e4mc)
        e4row.addWidget(self.e4_btn)

        self.e4_ver = QComboBox()
        self.e4_ver.setMinimumHeight(36)
        self.e4_ver.setMinimumWidth(240)
        self.e4_ver.setToolTip("选要装进哪个实例（和主页下拉里的是同一批）")
        e4row.addWidget(self.e4_ver, 1)
        ev.addLayout(e4row)'''
assert old in t
t = t.replace(old, new, 1)

old = '''    def refresh_inst(self):
        try:
            from core import instances
            inst = instances.current()
        except Exception:
            inst = None
        if not inst:
            self.e4_info.setText("当前没有实例：先去「实例」页建一个")
            return
        ver = str(inst.get("version") or "").strip()
        loader = str(inst.get("loader") or "").strip()
        if loader:
            text = "当前实例：%s　·　%s　·　%s" % (inst.get("name") or "-", ver or "未选版本", loader)
        else:
            text = "当前实例：%s　·　%s　·　原版（没有加载器）" % (
                inst.get("name") or "-", ver or "未选版本")
        self.e4_info.setText(text)'''
new = '''    def refresh_inst(self):
        from core import instances

        cur = instances.current()
        if not cur:
            self.e4_info.setText("当前没有实例：先去「实例」页建一个")
            return

        # 下拉列全部实例（和主页版本下拉同源），默认选中当前实例
        keep = self.e4_ver.currentData()
        self.e4_ver.blockSignals(True)
        self.e4_ver.clear()
        for it in instances.list_all():
            ver = str(it.get("version") or "").strip()
            loader = str(it.get("loader") or "").strip()
            text = "%s　·　%s　·　%s" % (it.get("name") or "-", ver or "未选版本",
                                         loader or "原版")
            self.e4_ver.addItem(text, it.get("id"))
        if keep:
            idx = self.e4_ver.findData(keep)
            if idx >= 0:
                self.e4_ver.setCurrentIndex(idx)
        else:
            idx = self.e4_ver.findData(cur.get("id"))
            if idx >= 0:
                self.e4_ver.setCurrentIndex(idx)
        self.e4_ver.blockSignals(False)

        ver = str(cur.get("version") or "").strip()
        loader = str(cur.get("loader") or "").strip()
        if loader:
            text = "当前选中的实例：%s　·　%s　·　%s" % (cur.get("name") or "-", ver or "未选版本", loader)
        else:
            text = "当前选中的实例：%s　·　%s　·　原版（没有加载器）" % (
                cur.get("name") or "-", ver or "未选版本")
        self.e4_info.setText(text)'''
assert old in t
t = t.replace(old, new, 1)

old = '''    def install_e4mc(self):
        from core import instances, mods

        inst = instances.current()
        if not inst:
            self.e4_state.setText("先创建一个实例，再去「版本」页装游戏版本。")
            return'''
new = '''    def install_e4mc(self):
        from core import instances, mods

        iid = self.e4_ver.currentData()
        inst = instances.get(iid) if iid else instances.current()
        if not inst:
            self.e4_state.setText("先创建一个实例，再去「版本」页装游戏版本。")
            return'''
assert old in t
t = t.replace(old, new, 1)

old = '''        self.e4_state.setText("正在从 Modrinth 找 %s / %s 的 e4mc…" % (ver, loader))'''
new = '''        self.e4_state.setText("正在从 Modrinth 找 e4mc（%s / %s），装进「%s」的 mods…"
                             % (ver, loader, inst.get("name") or "-"))'''
assert old in t
t = t.replace(old, new, 1)

old = '''        self.e4_state.setText("已装好：%s\\n进游戏 → Esc → 对局域网开放，聊天栏会给出 "
                             "xxx.e4mc.link 地址；朋友也必须装同一加载器的 e4mc。" % name)'''
new = '''        self.e4_state.setText("已装好：%s（%s）\\n进游戏 → Esc → 对局域网开放，聊天栏会给出 "
                             "xxx.e4mc.link 地址；朋友也必须装同一加载器的 e4mc。"
                             % (name, getattr(self, "_e4_target", "") or ""))'''
assert old in t
t = t.replace(old, new, 1)

old = '''        base = instances.instance_dir(inst)
        self.e4_btn.setEnabled(False)'''
new = '''        base = instances.instance_dir(inst)
        self._e4_target = inst.get("name") or ""
        self.e4_btn.setEnabled(False)'''
assert old in t
t = t.replace(old, new, 1)

t = t.replace('self.e4_btn.setText("  正在下载…")', 'self.e4_btn.setText("  正在下载…")')
t = t.replace('self.e4_btn.setText("  下载并装到当前实例")', 'self.e4_btn.setText("  下载并安装")')

p.write_text(t, "utf-8")
print("e4mc combo added")

# ---------------- 2) 光斑加强 + 开关随灵动视效
p2 = root / "ui" / "theme.py"
t2 = p2.read_text("utf-8")
old = '''        blobs = (
            # (x, y, 半径系数, 颜色, 中心透明度)
            (0.30 + 0.17 * math.sin(t * 0.85),
             0.20 + 0.15 * math.cos(t * 1.05), 0.72, primary, 66),
            (0.76 + 0.13 * math.cos(t * 0.65 + 1.2),
             0.80 + 0.11 * math.sin(t * 0.78 + 0.4), 0.62, light, 104),
            (0.58 + 0.15 * math.sin(t * 0.52 + 2.3),
             0.34 + 0.13 * math.cos(t * 0.61 + 1.7), 0.48, white, 82),
            (0.12 + 0.12 * math.cos(t * 0.72 + 0.9),
             0.74 + 0.13 * math.sin(t * 0.57 + 2.1), 0.52, deep, 40),
            (0.88 + 0.10 * math.sin(t * 0.47 + 3.1),
             0.14 + 0.10 * math.cos(t * 0.55 + 2.7), 0.40, white, 60),
        )'''
new = '''        blobs = (
            # (x, y, 半径系数, 颜色, 中心透明度)
            (0.30 + 0.18 * math.sin(t * 0.85),
             0.18 + 0.16 * math.cos(t * 1.05), 0.86, primary, 104),
            (0.76 + 0.14 * math.cos(t * 0.65 + 1.2),
             0.82 + 0.12 * math.sin(t * 0.78 + 0.4), 0.78, light, 148),
            (0.58 + 0.16 * math.sin(t * 0.52 + 2.3),
             0.32 + 0.14 * math.cos(t * 0.61 + 1.7), 0.62, white, 120),
            (0.10 + 0.13 * math.cos(t * 0.72 + 0.9),
             0.76 + 0.14 * math.sin(t * 0.57 + 2.1), 0.66, deep, 64),
            (0.90 + 0.11 * math.sin(t * 0.47 + 3.1),
             0.12 + 0.11 * math.cos(t * 0.55 + 2.7), 0.54, white, 96),
            (0.46 + 0.20 * math.sin(t * 0.38 + 4.2),
             0.62 + 0.18 * math.cos(t * 0.42 + 0.6), 0.70, primary, 58),
        )'''
assert old in t2
t2 = t2.replace(old, new, 1)
t2 = t2.replace("self._t += 0.012", "self._t += 0.018", 1)
p2.write_text(t2, "utf-8")
print("blobs stronger")

# ---------------- 3) 光斑开关并入灵动视效
p3 = root / "ui" / "pages.py"
t3 = p3.read_text("utf-8")
old = '''        fv.addWidget(label("灵动视效", "H2"))
        fv.addWidget(label("液态玻璃质感：半透明面板、渐变高光、切页淡入。点开关立即生效。", "MutedSm"))
        frow = QHBoxLayout()
        frow.setSpacing(10)
        self.glass_btn = QPushButton()
        self.glass_btn.setCursor(Qt.PointingHandCursor)
        self.glass_btn.setCheckable(True)
        self.glass_btn.setChecked(bool(getattr(_theme, "GLASS", False)))
        self.glass_btn.setFixedHeight(34)
        self.glass_btn.setMinimumWidth(96)
        self.glass_btn.clicked.connect(self.toggle_glass)
        frow.addWidget(self.glass_btn)

        self.blob_btn = QPushButton()
        self.blob_btn.setCursor(Qt.PointingHandCursor)
        self.blob_btn.setCheckable(True)
        self.blob_btn.setFixedHeight(34)
        self.blob_btn.setMinimumWidth(118)
        self.blob_btn.setToolTip("背景里缓慢漂移的光斑；关掉就只剩静态渐变")
        self.blob_btn.clicked.connect(self.toggle_blobs)
        frow.addWidget(self.blob_btn)
        frow.addStretch(1)
        fv.addLayout(frow)
        fv.addWidget(label("光斑动画只在灵动视效开启时可见，可以单独关掉。", "MutedSm"))'''
new = '''        fv.addWidget(label("灵动视效", "H2"))
        fv.addWidget(label("液态玻璃质感：半透明面板、背景漂移光斑、切页淡入。"
                          "关掉就回到纯色界面（光斑一起消失）。点开关立即生效。", "MutedSm"))
        frow = QHBoxLayout()
        frow.setSpacing(10)
        self.glass_btn = QPushButton()
        self.glass_btn.setCursor(Qt.PointingHandCursor)
        self.glass_btn.setCheckable(True)
        self.glass_btn.setChecked(bool(getattr(_theme, "GLASS", False)))
        self.glass_btn.setFixedHeight(34)
        self.glass_btn.setMinimumWidth(96)
        self.glass_btn.clicked.connect(self.toggle_glass)
        frow.addWidget(self.glass_btn)
        frow.addStretch(1)
        fv.addLayout(frow)'''
assert old in t3
t3 = t3.replace(old, new, 1)

old = '''        self._sync_glass_btn()
        self._sync_blob_btn()
'''
new = '''        self._sync_glass_btn()
'''
assert old in t3
t3 = t3.replace(old, new, 1)

# 删掉 toggle_blobs / _sync_blob_btn 两个方法
start = t3.index("    def toggle_blobs(self):")
end = t3.index("    def apply_theme(self, key):")
t3 = t3[:start] + t3[end:]
p3.write_text(t3, "utf-8")
print("blob toggle merged")

# ---------------- 4) apply_visual_fx 只看 GLASS
p4 = root / "ui" / "main_window.py"
t4 = p4.read_text("utf-8")
old = '''        try:
            from core.config import cfg as _cfg
            want = bool(_cfg.get("glass_blobs", True))
        except Exception:
            want = True
        blobs.set_active(want and bool(getattr(_theme, "GLASS", False)))'''
new = '''        blobs.set_active(bool(getattr(_theme, "GLASS", False)))'''
assert old in t4
t4 = t4.replace(old, new, 1)
p4.write_text(t4, "utf-8")
print("visual fx simplified")
