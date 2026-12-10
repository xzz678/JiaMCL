from pathlib import Path

root = Path(__file__).resolve().parent.parent

# ---- Root：静态光斑退场，交给动态光斑
p = root / "ui" / "main_window.py"
t = p.read_text("utf-8")
start = t.index("            p.fillPath(path, g)\n            p.setClipPath(path)")
end = t.index("        else:\n            p.fillPath(path, QColor(PAGE_BG))")
new = '''            p.fillPath(path, g)
            p.setClipPath(path)
            # 静态只留一层很淡的顶部提亮，动效交给 GlassBlobs
            top = QLinearGradient(rect.topLeft(), QPointF(rect.center().x(), rect.center().y()))
            t0 = QColor(255, 255, 255, 90)
            t1 = QColor(255, 255, 255, 0)
            top.setColorAt(0.0, t0)
            top.setColorAt(1.0, t1)
            p.fillRect(rect, top)
'''
t = t[:start] + new + t[end:]
p.write_text(t, "utf-8")

# ---- settings：光斑动画开关
p2 = root / "ui" / "pages.py"
t2 = p2.read_text("utf-8")
old = '''        fv.addWidget(label("灵动视效", "H2"))
        fv.addWidget(label("液态玻璃质感：半透明面板、渐变高光、切页淡入。点开关立即生效。", "MutedSm"))
        frow = QHBoxLayout()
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
new = '''        fv.addWidget(label("灵动视效", "H2"))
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
assert old in t2
t2 = t2.replace(old, new, 1)

old = '''        self._sync_glass_btn()
'''
new = '''        self._sync_glass_btn()
        self._sync_blob_btn()
'''
assert old in t2
t2 = t2.replace(old, new, 1)

old = '''    def toggle_glass(self):
        on = _theme.set_glass(self.glass_btn.isChecked())
        cfg["glass"] = bool(on)
        cfg.save()
        self._sync_glass_btn()
        self.tip.setText("灵动视效已%s" % ("开启" if on else "关闭"))
        QTimer.singleShot(2200, lambda: self.tip.setText(""))'''
new = '''    def toggle_glass(self):
        on = _theme.set_glass(self.glass_btn.isChecked())
        cfg["glass"] = bool(on)
        cfg.save()
        self._sync_glass_btn()
        if hasattr(self.win, "apply_visual_fx"):
            self.win.apply_visual_fx()
        self.tip.setText("灵动视效已%s" % ("开启" if on else "关闭"))
        QTimer.singleShot(2200, lambda: self.tip.setText(""))

    def toggle_blobs(self):
        on = bool(self.blob_btn.isChecked())
        cfg["glass_blobs"] = on
        cfg.save()
        self._sync_blob_btn()
        if hasattr(self.win, "apply_visual_fx"):
            self.win.apply_visual_fx()
        self.tip.setText("光斑动画已%s" % ("开启" if on else "关闭"))
        QTimer.singleShot(2200, lambda: self.tip.setText(""))

    def _sync_blob_btn(self):
        on = bool(cfg.get("glass_blobs", True))
        self.blob_btn.setChecked(on)
        self.blob_btn.setText("光斑动画：已开启" if on else "光斑动画：已关闭")
        self.blob_btn.setStyleSheet(
            "QPushButton{background:rgba(255,255,255,0.72); color:%s; border:1px solid %s;"
            " border-radius:13px; padding:0 16px; font-size:13px; font-weight:600;}"
            % (PRIMARY, PRIMARY) if on else
            "QPushButton{background:rgba(255,255,255,0.5); color:%s; border:1px solid %s;"
            " border-radius:13px; padding:0 16px; font-size:13px;}" % (MUTED, BORDER))'''
assert old in t2
t2 = t2.replace(old, new, 1)
p2.write_text(t2, "utf-8")

# ---- config 默认
p3 = root / "core" / "config.py"
t3 = p3.read_text("utf-8")
t3 = t3.replace('"glass": False,', '"glass": False,\n        "glass_blobs": True,', 1)
p3.write_text(t3, "utf-8")

# ---- main.py 启动时同步光斑
p4 = root / "main.py"
t4 = p4.read_text("utf-8")
old = "theme.set_glass(bool(cfg.get('glass')))"
assert old in t4
i = t4.index(old)
print(t4[max(0, i - 400):i + 300])
