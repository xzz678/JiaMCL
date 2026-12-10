import pathlib
p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\pages.py")
s = p.read_text("utf-8")

# 底部按钮：加「详情」
old = '''        bottom.addStretch(1)
        btn = QPushButton("安装")
        btn.setObjectName("Primary")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedHeight(28)
        btn.setFixedWidth(64)
        btn.clicked.connect(lambda _=False, h=hit, b=btn: self.install(h, b))
        bottom.addWidget(btn)
        v.addLayout(bottom)
        return card'''
new = '''        bottom.addStretch(1)
        detail_btn = QPushButton("详情")
        detail_btn.setObjectName("Ghost")
        detail_btn.setCursor(Qt.PointingHandCursor)
        detail_btn.setFixedHeight(28)
        detail_btn.setFixedWidth(50)
        detail_btn.clicked.connect(lambda _=False, h=hit: self.open_detail(h))
        bottom.addWidget(detail_btn)
        btn = QPushButton("安装")
        btn.setObjectName("Primary")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedHeight(28)
        btn.setFixedWidth(64)
        btn.clicked.connect(lambda _=False, h=hit, b=btn: self.install(h, b))
        bottom.addWidget(btn)
        v.addLayout(bottom)

        # 双击卡片也能进详情
        card.mouseDoubleClickEvent = lambda e, h=hit: self.open_detail(h)
        return card

    def open_detail(self, hit):
        from .detail_dialog import ProjectDetailDialog
        mc, loader = self.current_target()
        dlg = ProjectDetailDialog(self.win, hit, self.project_type, mc, loader,
                                  on_installed=self._after_detail_install)
        dlg.exec()

    def _after_detail_install(self):
        if self.on_installed:
            try:
                self.on_installed()
            except Exception:
                pass'''
assert s.count(old) == 1
s = s.replace(old, new)
p.write_text(s, "utf-8")
print("pages wired")