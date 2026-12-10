class ModpackPage(QWidget):
    """整合包：名称/来源/版本/类型筛选 + 列表 + 一键建实例。"""

    SOURCES = [("", "全部"), ("modrinth", "Modrinth")]

    def __init__(self, win, embedded=True):
        super().__init__()
        self.win = win
        self.rows = []
        self._loaded_versions = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        # ---- 筛选区（照参考启动器的「搜索整合包」）----
        fcard = Card()
        fl = QGridLayout(fcard)
        fl.setContentsMargins(18, 16, 18, 16)
        fl.setHorizontalSpacing(12)
        fl.setVerticalSpacing(10)
        fl.addWidget(label("搜索整合包", "H3"), 0, 0, 1, 4)

        fl.addWidget(label("名称", "MutedSm"), 1, 0)
        self.search = QLineEdit()
        self.search.setPlaceholderText("可以留空，直接看热门")
        self.search.setMinimumHeight(32)
        self.search.returnPressed.connect(self.reload)
        fl.addWidget(self.search, 1, 1, 1, 2)

        fl.addWidget(label("来源", "MutedSm"), 1, 3)
        self.source_combo = QComboBox()
        for _k, _t in self.SOURCES:
            self.source_combo.addItem(_t, _k)
        self.source_combo.setMinimumHeight(32)
        fl.addWidget(self.source_combo, 1, 4)

        fl.addWidget(label("版本", "MutedSm"), 2, 0)
        self.mc_combo = QComboBox()
        self.mc_combo.setMinimumHeight(32)
        self.mc_combo.addItem("全部（也可自行输入）", "")
        self.mc_combo.setEditable(True)
        self.mc_combo.lineEdit().setPlaceholderText("全部（也可自行输入）")
        fl.addWidget(self.mc_combo, 2, 1, 1, 2)

        fl.addWidget(label("类型", "MutedSm"), 2, 3)
        self.cat_combo = QComboBox()
        from core.modpacks import CATEGORIES
        for _k, _t in CATEGORIES:
            self.cat_combo.addItem(_t, _k)
        self.cat_combo.setMinimumHeight(32)
        fl.addWidget(self.cat_combo, 2, 4)

        btns = QHBoxLayout()
        btns.setSpacing(10)
        go = QPushButton("搜索")
        go.setObjectName("Primary")
        go.setCursor(Qt.PointingHandCursor)
        go.setMinimumHeight(34)
        go.clicked.connect(self.reload)
        btns.addWidget(go, 1)
        reset = QPushButton("重置条件")
        reset.setCursor(Qt.PointingHandCursor)
        reset.setMinimumHeight(34)
        reset.clicked.connect(self.reset_filters)
        btns.addWidget(reset, 1)
        local = QPushButton("安装已有整合包")
        local.setCursor(Qt.PointingHandCursor)
        local.setMinimumHeight(34)
        local.clicked.connect(self.install_local)
        btns.addWidget(local, 1)
        fl.addLayout(btns, 3, 0, 1, 5)

        self.status = label("正在加载热门整合包…", "MutedSm")
        fl.addWidget(self.status, 4, 0, 1, 5)
        lay.addWidget(fcard)

        # ---- 列表 ----
        card = Card()
        cv = QVBoxLayout(card)
        cv.setContentsMargins(6, 6, 6, 6)
        cv.setSpacing(0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.container = QWidget()
        self.list_lay = QVBoxLayout(self.container)
        self.list_lay.setContentsMargins(8, 8, 8, 8)
        self.list_lay.setSpacing(6)
        self.list_lay.addStretch(1)
        self.scroll.setWidget(self.container)
        cv.addWidget(self.scroll)
        lay.addWidget(card, 1)

        QTimer.singleShot(300, self._fill_versions)
        QTimer.singleShot(600, self.reload)

    # ---- 版本下拉 ----
    def _fill_versions(self):
        if not self.win.manifest:
            self.win.ensure_manifest(lambda _: self._fill_versions())
            return
        cur = self.mc_combo.currentText()
        releases = [v["id"] for v in self.win.manifest.get("versions", [])
                    if v.get("type") == "release"]
        self.mc_combo.blockSignals(True)
        self.mc_combo.clear()
        self.mc_combo.addItem("全部（也可自行输入）", "")
        for r in releases[:80]:
            self.mc_combo.addItem(r, r)
        if cur:
            idx = self.mc_combo.findText(cur)
            if idx >= 0:
                self.mc_combo.setCurrentIndex(idx)
            else:
                self.mc_combo.setEditText(cur)
        self.mc_combo.blockSignals(False)
        self._loaded_versions = True

    def _filters(self):
        query = self.search.text().strip()
        mc = self.mc_combo.currentText().strip()
        if mc == "全部（也可自行输入）":
            mc = ""
        cat = self.cat_combo.currentData() or ""
        return query, mc, cat

    def reset_filters(self):
        self.search.clear()
        self.mc_combo.setCurrentIndex(0)
        self.mc_combo.setEditText("")
        self.cat_combo.setCurrentIndex(0)
        self.source_combo.setCurrentIndex(0)
        self.reload()

    # ---- 搜索 ----
    def reload(self):
        query, mc, cat = self._filters()
        self.status.setText("正在搜索整合包…")
        self._clear()

        def work(sig):
            from core import modpacks
            return modpacks.search(query, mc, limit=30, sort="downloads", category=cat)

        job = run_job(work)
        job.signals.done.connect(self._on_results)
        job.signals.error.connect(lambda msg: self.status.setText(
            "加载失败：" + str(msg).splitlines()[0][:80]))

    def _clear(self):
        while self.list_lay.count() > 1:
            item = self.list_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.rows = []

    def _on_results(self, data):
        hits = data.get("hits", [])
        query, mc, cat = self._filters()
        tag = " · ".join(x for x in (mc, dict(
            [(k, t) for k, t in self._cat_items()]).get(cat, "")) if x)
        self.status.setText(
            f"找到 {data.get('total', len(hits))} 个整合包，显示前 {len(hits)} 个"
            + (f"（{tag}）" if tag else ""))
        if not hits:
            empty = label("没有找到整合包，换个条件再试", "Muted")
            empty.setAlignment(Qt.AlignCenter)
            empty.setMinimumHeight(200)
            self.list_lay.insertWidget(0, empty)
            return
        for i, hit in enumerate(hits):
            self.list_lay.insertWidget(i, self._row(hit))

    def _cat_items(self):
        from core.modpacks import CATEGORIES
        return CATEGORIES

    # ---- 单行 ----
    def _row(self, hit):
        w = Card(soft=True, shadow=False, radius=12)
        w.setFixedHeight(78)
        h = QHBoxLayout(w)
        h.setContentsMargins(12, 10, 14, 10)
        h.setSpacing(12)

        icon = QLabel()
        icon.setFixedSize(52, 52)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(f"background:{PRIMARY_SOFT}; border-radius:12px;"
                           f"color:{PRIMARY_DARK}; font-size:20px; font-weight:800;")
        icon.setText((hit.get("title") or "?")[:2].upper())
        h.addWidget(icon)

        mid = QVBoxLayout()
        mid.setSpacing(3)
        title = (hit.get("title") or "").strip() or "未命名"
        row1 = QHBoxLayout()
        row1.setSpacing(8)
        row1.addWidget(label(title[:40], "H3"))

        cats = [c for c in (hit.get("categories") or []) if c]
        loader = ""
        for c in cats:
            if c in ("fabric", "forge", "neoforge", "quilt"):
                loader = c.capitalize()
                break
        tags = [c for c in cats if c not in ("fabric", "forge", "neoforge", "quilt")][:3]
        for t in ([loader] if loader else []) + tags:
            row1.addWidget(Badge(t, "pink" if t == loader else "gray"))
        row1.addStretch(1)
        mid.addLayout(row1)

        desc = (hit.get("description") or "").strip().replace("\n", " ")
        if len(desc) > 78:
            desc = desc[:78].rstrip() + "…"
        mid.addWidget(label(desc or "（没有简介）", "MutedSm"))

        meta = QHBoxLayout()
        meta.setSpacing(14)
        vers = [v for v in (hit.get("versions") or []) if v][:3]
        if vers:
            meta.addWidget(label(("◎ " + " / ".join(vers)), "MutedSm"))
        meta.addWidget(label("⤓ " + self._fmt_downloads(hit.get("downloads", 0)), "MutedSm"))
        when = self._ago(hit.get("updated"))
        if when:
            meta.addWidget(label("↑ " + when, "MutedSm"))
        meta.addWidget(label("☍ " + (hit.get("source") or "Modrinth"), "MutedSm"))
        meta.addStretch(1)
        mid.addLayout(meta)
        h.addLayout(mid, 1)

        btn = QPushButton("安装")
        btn.setObjectName("Primary")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedSize(76, 34)
        btn.clicked.connect(lambda _=False, hh=hit, b=btn: self.install(hh, b))
        h.addWidget(btn)
        return w

    @staticmethod
    def _fmt_downloads(n):
        try:
            n = int(n)
        except Exception:
            return "-"
        if n >= 100000000:
            return f"{n / 100000000:.1f} 亿"
        if n >= 10000:
            return f"{n / 10000:.0f} 万"
        return str(n)

    @staticmethod
    def _ago(stamp):
        if not stamp:
            return ""
        try:
            from datetime import datetime, timezone
            s = stamp.replace("Z", "+00:00")
            t = datetime.fromisoformat(s)
            if t.tzinfo is None:
                t = t.replace(tzinfo=timezone.utc)
            sec = (datetime.now(timezone.utc) - t).total_seconds()
        except Exception:
            return ""
        if sec < 3600:
            return f"{max(1, int(sec // 60))} 分钟前"
        if sec < 86400:
            return f"{int(sec // 3600)} 小时前"
        if sec < 86400 * 30:
            return f"{int(sec // 86400)} 天前"
        if sec < 86400 * 365:
            return f"{int(sec // (86400 * 30))} 个月前"
        return f"{int(sec // (86400 * 365))} 年前"

    # ---- 安装 ----
    def install(self, hit, btn):
        name = hit.get("title") or "整合包"
        btn.setEnabled(False)
        btn.setText("安装中")
        key = "modpack:" + str(hit.get("id"))
        self.win.progress_toast(key, f"安装整合包 · {name}", "准备中…")

        def work(sig):
            from core import modpacks
            return modpacks.install(hit.get("id"), "",
                                    on_progress=lambda pct, text="": sig.progress.emit(pct),
                                    on_log=lambda line: sig.log.emit(line))

        job = run_job(work)
        job.signals.log.connect(self.win.home.append_log)
        job.signals.progress.connect(
            lambda pct: self.win.progress_toast(key, f"安装整合包 · {name}", f"{int(pct * 100)}%"))
        job.signals.done.connect(lambda inst: self._done(key, btn, inst))
        job.signals.error.connect(lambda msg: self._failed(key, btn, msg))

    def install_local(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择整合包文件", "", "Modrinth 整合包 (*.mrpack *.zip)")
        if not path:
            return
        name = os.path.basename(path)
        key = "modpack:local"
        self.win.progress_toast(key, f"安装整合包 · {name}", "读取中…")

        def work(sig):
            from core import modpacks
            return modpacks.install_file(path,
                                         on_progress=lambda pct, text="": sig.progress.emit(pct),
                                         on_log=lambda line: sig.log.emit(line))

        job = run_job(work)
        job.signals.log.connect(self.win.home.append_log)
        job.signals.progress.connect(
            lambda pct: self.win.progress_toast(key, f"安装整合包 · {name}", f"{int(pct * 100)}%"))
        job.signals.done.connect(lambda inst: self._done(key, None, inst))
        job.signals.error.connect(lambda msg: self._failed(key, None, msg))

    def _done(self, key, btn, inst):
        self.win.finish_progress(key, "整合包已就绪", seconds=4)
        if btn is not None:
            btn.setText("已安装")
            btn.setEnabled(False)
        self.status.setText("已建好实例：" + ((inst or {}).get("name") or ""))
        try:
            self.win.instances.refresh()
        except Exception:
            pass

    def _failed(self, key, btn, msg):
        self.win.finish_progress(key, "安装失败：" + str(msg).splitlines()[0][:60], seconds=6)
        if btn is not None:
            btn.setText("重试")
            btn.setEnabled(True)
        self.status.setText("安装失败：" + str(msg).splitlines()[0][:80])


