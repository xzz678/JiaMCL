import pathlib
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
p = root / "ui/pages.py"
s = p.read_text("utf-8")

# 1) 签名加 auto_popular
s = s.replace('    def __init__(self, win, project_type="mod", embedded=False, on_installed=None):',
              '    def __init__(self, win, project_type="mod", embedded=False, on_installed=None,\n'
              '                 auto_popular=True):')
s = s.replace('        self.on_installed = on_installed\n',
              '        self.on_installed = on_installed\n'
              '        self.auto_popular = auto_popular\n'
              '        self._started = False\n')

# 2) 排序下拉
s = s.replace('''        fl.addWidget(self.search, 1)
        fl.addWidget(self.search_btn)''',
              '''        fl.addWidget(self.search, 1)
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["热度优先", "最近更新", "相关度"])
        self.sort_combo.setFixedWidth(104)
        fl.addWidget(self.sort_combo)
        fl.addWidget(self.search_btn)''')

# 3) 加载完版本后自动拉热门
s = s.replace('''        self.mc_combo.addItems(releases[:80])
        self._loaded_versions = True''',
              '''        self.mc_combo.addItems(releases[:80])
        self._loaded_versions = True
        if self.auto_popular and not self._started:
            self._started = True
            QTimer.singleShot(120, self.do_search)''')

# 4) 搜索按排序走
s = s.replace('''        mc, loader = self.current_target()
        query = self.search.text().strip()''',
              '''        mc, loader = self.current_target()
        query = self.search.text().strip()
        sort_key = {"热度优先": "downloads", "最近更新": "updated",
                    "相关度": "relevance"}.get(self.sort_combo.currentText(), "downloads")''')

s = s.replace('''        def work(sig):
            return mods_api.search(query, mc, loader, limit=18, project_type=ptype)''',
              '''        def work(sig):
            return mods_api.search(query, mc, loader, limit=18, project_type=ptype,
                                   sort=sort_key)''')

# 5) 空关键词时的状态文案
s = s.replace('''        self.status.setText(f"搜索中…（{mc or '全部版本'}）")''',
              '''        kind_word = {"mod": "模组", "resourcepack": "资源包", "shader": "光影",
                     "datapack": "数据包"}.get(self.project_type, "内容")
        if not query:
            self.status.setText(f"正在加载热门{kind_word}…（{mc or '全部版本'}）")
        else:
            self.status.setText(f"搜索中…（{mc or '全部版本'}）")''')

p.write_text(s, "utf-8")
print("sort_combo:", "sort_combo" in s, "| auto:", "auto_popular" in s, "| sort_key:", "sort_key" in s)