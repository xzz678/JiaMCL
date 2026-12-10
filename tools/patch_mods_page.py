import pathlib
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
p = root / "ui/pages.py"
s = p.read_text("utf-8")

# ---- 1) ModsPage 参数化
old_head = '''class ModsPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.cards = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)

        head = QHBoxLayout()
        head.setSpacing(10)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(label("模组下载", "H1"))
        title_box.addWidget(label("数据来自 Modrinth，自动匹配游戏版本与加载器", "Muted"))
        head.addLayout(title_box)
        head.addStretch(1)
        lay.addLayout(head)
'''
new_head = '''class ModsPage(QWidget):
    """Modrinth 下载器，project_type 决定下载到 mods / resourcepacks / shaderpacks。"""

    TITLES = {
        "mod": ("模组下载", "数据来自 Modrinth，自动匹配游戏版本与加载器"),
        "resourcepack": ("资源包下载", "数据来自 Modrinth，按游戏版本筛选，一键装进实例"),
        "shader": ("光影下载", "数据来自 Modrinth，装进 shaderpacks（需要 Iris 或 OptiFine）"),
        "datapack": ("数据包下载", "数据来自 Modrinth，装进 datapacks"),
    }

    def __init__(self, win, project_type="mod", embedded=False, on_installed=None):
        super().__init__()
        self.win = win
        self.project_type = project_type
        self.embedded = embedded
        self.on_installed = on_installed
        self.cards = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)

        if not embedded:
            head = QHBoxLayout()
            head.setSpacing(10)
            title_box = QVBoxLayout()
            title_box.setSpacing(2)
            t, d = self.TITLES.get(project_type, self.TITLES["mod"])
            title_box.addWidget(label(t, "H1"))
            title_box.addWidget(label(d, "Muted"))
            head.addLayout(title_box)
            head.addStretch(1)
            lay.addLayout(head)
'''
assert s.count(old_head) == 1
s = s.replace(old_head, new_head)

s = s.replace('''        self.loader_combo = QComboBox()
        self.loader_combo.addItems(["Fabric", "原版"])
        self.loader_combo.setFixedWidth(110)
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索模组，例如 sodium / 机械动力")''',
              '''        self.loader_combo = QComboBox()
        self.loader_combo.addItems(["Fabric", "原版"])
        self.loader_combo.setFixedWidth(110)
        placeholders = {
            "mod": "搜索模组，例如 sodium / 机械动力",
            "resourcepack": "搜索资源包，例如 Faithful / 原版增强",
            "shader": "搜索光影，例如 Complementary / BSL",
            "datapack": "搜索数据包",
        }
        self.search = QLineEdit()
        self.search.setPlaceholderText(placeholders.get(project_type, placeholders["mod"]))''')

s = s.replace('''        fl.addWidget(label("版本", "Muted"))
        fl.addWidget(self.mc_combo)
        fl.addWidget(label("加载器", "Muted"))
        fl.addWidget(self.loader_combo)''',
              '''        fl.addWidget(label("版本", "Muted"))
        fl.addWidget(self.mc_combo)
        self.loader_label = label("加载器", "Muted")
        if project_type == "mod":
            fl.addWidget(self.loader_label)
            fl.addWidget(self.loader_combo)
        else:
            self.loader_label.hide()
            self.loader_combo.hide()''')

s = s.replace('''    def current_target(self):
        mc = self.mc_combo.currentText()
        loader = "fabric" if self.loader_combo.currentText() == "Fabric" else ""
        return mc, loader''',
              '''    def current_target(self):
        mc = self.mc_combo.currentText()
        if self.project_type != "mod":
            return mc, ""
        loader = "fabric" if self.loader_combo.currentText() == "Fabric" else ""
        return mc, loader''')

s = s.replace('''        self.status.setText(f"搜索中…（{mc or '全部版本'} / {self.loader_combo.currentText()}）")''',
              '''        self.status.setText(f"搜索中…（{mc or '全部版本'}）")''')

s = s.replace('''        def work(sig):
            return mods_api.search(query, mc, loader, limit=18)''',
              '''        ptype = self.project_type

        def work(sig):
            return mods_api.search(query, mc, loader, limit=18, project_type=ptype)''')

s = s.replace('''        self.status.setText(f"共找到 {data.get('total', len(hits))} 个模组，显示前 {len(hits)} 个")''',
              '''        noun = {"mod": "个模组", "resourcepack": "个资源包",
                "shader": "个光影", "datapack": "个数据包"}.get(self.project_type, "个结果")
        self.status.setText(f"共找到 {data.get('total', len(hits))} {noun}，显示前 {len(hits)} 个")''')

s = s.replace('''            empty = label("没有找到匹配的模组，换个关键词或版本试试", "Muted")''',
              '''            empty = label("没有找到匹配的内容，换个关键词或版本试试", "Muted")''')

s = s.replace('''    def install(self, hit, btn):
        mc, loader = self.current_target()
        btn.setEnabled(False)
        btn.setText("…")
        self.status.setText(f"正在安装 {hit.get('title')}…")

        def work(sig):
            log = log_to(sig)
            return mods_api.install_mod(hit.get("id"), mc, loader,
                                        mods_dir=None, on_log=log)

        job = run_job(work)

        def done(path):
            btn.setText("已安装")
            self.status.setText(f"已保存到 {path}")
''',
              '''    def install(self, hit, btn):
        mc, loader = self.current_target()
        ptype = self.project_type
        btn.setEnabled(False)
        btn.setText("…")
        self.status.setText(f"正在安装 {hit.get('title')}…")

        def work(sig):
            log = log_to(sig)
            return mods_api.install_mod(hit.get("id"), mc, loader,
                                        mods_dir=None, on_log=log, project_type=ptype)

        job = run_job(work)

        def done(path):
            btn.setText("已安装")
            self.status.setText(f"已保存到 {path}")
            if self.on_installed:
                try:
                    self.on_installed()
                except Exception:
                    pass
''')

p.write_text(s, "utf-8")
print("mods page patched:", "project_type" in s, "| loader_label:", "loader_label" in s)