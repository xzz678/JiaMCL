import pathlib
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
p = root / "ui/pages.py"
s = p.read_text("utf-8")

old = '''        title_box.addWidget(label("版本下载", "H1"))
        title_box.addWidget(label("内置 Mojang 官方源与镜像加速，Java 运行时自动匹配", "Muted"))
        head.addLayout(title_box)
        head.addStretch(1)
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索版本号，例如 1.20.1")
        self.search.setFixedWidth(220)
        self.search.textChanged.connect(self._on_search)
        head.addWidget(self.search)
        refresh_btn = icon_button("download", PRIMARY_DARK, 16, "刷新列表", "Ghost")
        refresh_btn.clicked.connect(self.reload)
        head.addWidget(refresh_btn)
'''
new = '''        title_box.addWidget(label("版本下载", "H1"))
        self.sub_label = label("内置 Mojang 官方源与镜像加速，Java 运行时自动匹配", "Muted")
        title_box.addWidget(self.sub_label)
        head.addLayout(title_box)
        head.addStretch(1)
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索版本号，例如 1.20.1")
        self.search.setFixedWidth(200)
        self.search.textChanged.connect(self._on_search)
        head.addWidget(self.search)
        dir_btn = icon_button("folder", PRIMARY_DARK, 16, "已有文件夹", "Ghost",
                              "添加已有的 .minecraft 文件夹（同 PCL）")
        dir_btn.clicked.connect(self.add_existing_dir)
        head.addWidget(dir_btn)
        refresh_btn = icon_button("download", PRIMARY_DARK, 16, "刷新列表", "Ghost")
        refresh_btn.clicked.connect(self.reload)
        head.addWidget(refresh_btn)
'''
assert s.count(old) == 1
s = s.replace(old, new)

old2 = '''    def set_mode(self, key):'''
new2 = '''    def add_existing_dir(self):
        from .gamedir_dialog import pick_game_dir
        path = pick_game_dir(self.win)
        if not path:
            return
        try:
            self.win.refresh_all()
        except Exception:
            pass
        self.reload()
        self.sub_label.setText(f"当前目录：{path}")

    def set_mode(self, key):'''
assert s.count(old2) == 1
s = s.replace(old2, new2)

p.write_text(s, "utf-8")
print("ok:", "add_existing_dir" in s)