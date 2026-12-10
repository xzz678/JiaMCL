"""联机页：e4mc 再加一个「mod 版本」下拉，按加载器分组，标出每个文件支持的 MC 版本。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "ui" / "pages_extra.py"
t = P.read_text("utf-8")

# 1) 加下拉控件
old_row = '''        e4row.addWidget(self.e4_ver, 1)
        self.e4_ver.currentIndexChanged.connect(self._on_e4_pick)
        ev.addLayout(e4row)'''
new_row = '''        e4row.addWidget(self.e4_ver, 1)

        self.e4_mod_ver = QComboBox()
        self.e4_mod_ver.setMinimumHeight(36)
        self.e4_mod_ver.setMinimumWidth(300)
        self.e4_mod_ver.setToolTip("选具体哪个 e4mc 版本（按加载器分组，标出它支持的 MC 版本）")
        e4row.addWidget(self.e4_mod_ver, 1)

        self.e4_ver.currentIndexChanged.connect(self._on_e4_pick)
        ev.addLayout(e4row)'''
assert old_row in t
t = t.replace(old_row, new_row, 1)

# 2) 插入 mod 版本相关方法（放在 _on_e4_pick 之前）
anchor = '''    def _on_e4_pick(self, _idx=0):
        self._e4_info_for(self.e4_ver.currentData())'''
methods = r'''    # ---------- e4mc 具体 mod 版本
    @staticmethod
    def _fmt_mc(vs):
        """把 ['1.20.1', ...] 缩成 1.20.1 ~ 1.21.11（共N个）"""
        if not vs:
            return "未知"

        def key(s):
            return [int(x) if x.isdigit() else 0 for x in str(s).split(".")]

        s = sorted(vs, key=key)
        if len(s) == 1:
            return s[0]
        if len(s) <= 3:
            return " / ".join(s)
        return "%s ~ %s（%d 个）" % (s[0], s[-1], len(s))

    def load_e4_mods(self, force=False):
        if getattr(self, "_e4_files", None) and not force:
            self.fill_e4_mods(self._e4_files)
            return
        if getattr(self, "_e4_loading", False):
            return
        self._e4_loading = True
        self.e4_mod_ver.blockSignals(True)
        self.e4_mod_ver.clear()
        self.e4_mod_ver.addItem("正在取 e4mc 版本列表…", None)
        self.e4_mod_ver.blockSignals(False)

        from core import mods as mods_api

        job = run_job(lambda sig: mods_api.all_versions("e4mc"))
        job.signals.done.connect(self._on_e4_files)
        job.signals.error.connect(self._on_e4_files_err)

    def _on_e4_files(self, files):
        self._e4_loading = False
        self._e4_files = files or []
        self.fill_e4_mods(self._e4_files)

    def _on_e4_files_err(self, err):
        self._e4_loading = False
        self.e4_mod_ver.blockSignals(True)
        self.e4_mod_ver.clear()
        self.e4_mod_ver.addItem("版本列表拉取失败（点「下载并安装」会自动选最新）", None)
        self.e4_mod_ver.blockSignals(False)
        self._e4_err = str(err)

    def fill_e4_mods(self, files):
        cur = self.e4_mod_ver.currentData()
        cur_id = (cur or {}).get("id") if isinstance(cur, dict) else None
        self.e4_mod_ver.blockSignals(True)
        self.e4_mod_ver.clear()
        groups = {}
        for f in files:
            for ld in (f.get("loaders") or ["?"]):
                groups.setdefault(ld, []).append(f)
        order = [k for k in ("fabric", "neoforge", "forge", "quilt") if k in groups]
        order += [k for k in groups if k not in order]
        for ld in order:
            rows = sorted(groups[ld], key=lambda v: v.get("date") or "", reverse=True)
            self.e4_mod_ver.addItem("—— %s（%d 个版本）——" % (ld.upper(), len(rows)), None)
            hi = self.e4_mod_ver.count() - 1
            for f in rows:
                text = "%s ｜ MC %s ｜ %s" % (
                    f.get("version_number") or "-", self._fmt_mc(f.get("game_versions")),
                    f.get("date") or "")
                self.e4_mod_ver.addItem(text, f)
        # 组标题设为不可选
        model = self.e4_mod_ver.model()
        for i in range(self.e4_mod_ver.count()):
            it = model.item(i) if hasattr(model, "item") else None
            if it is not None and self.e4_mod_ver.itemData(i) is None:
                it.setEnabled(False)
        self.e4_mod_ver.blockSignals(False)
        if cur_id:
            for i in range(self.e4_mod_ver.count()):
                d = self.e4_mod_ver.itemData(i)
                if isinstance(d, dict) and d.get("id") == cur_id:
                    self.e4_mod_ver.setCurrentIndex(i)
                    break
        self.auto_pick_mod()

    def auto_pick_mod(self):
        """按所选 MC 版本自动挑一个匹配的 e4mc 文件；没有就落到最新。"""
        v = self.e4_ver.currentData() or {}
        mc = str(v.get("mc") or "")
        loader = self._loader_key(v.get("loader"))
        first_any = None
        hit = None
        for i in range(self.e4_mod_ver.count()):
            d = self.e4_mod_ver.itemData(i)
            if not isinstance(d, dict):
                continue
            if first_any is None:
                first_any = i
            if mc and mc not in (d.get("game_versions") or []):
                continue
            if loader and loader not in [str(x).lower() for x in (d.get("loaders") or [])]:
                continue
            if hit is None:
                hit = i
        target = hit if hit is not None else first_any
        if target is not None:
            self.e4_mod_ver.setCurrentIndex(target)
        self._e4_info_for(v)

    def _mod_match_note(self):
        v = self.e4_ver.currentData() or {}
        d = self.e4_mod_ver.currentData()
        if not isinstance(d, dict):
            return ""
        mc = str(v.get("mc") or "")
        if mc and mc not in (d.get("game_versions") or []):
            return ("\n⚠ 这个 e4mc %s 不支持 MC %s，装了可能进不了游戏"
                    % (d.get("version_number") or "-", mc))
        return ""

    def _on_e4_pick(self, _idx=0):
        self.auto_pick_mod()'''
assert anchor in t
t = t.replace(anchor, methods, 1)

# 3) 选中/信息行带上 mod 版本
old_info = r'''    def _e4_info_for(self, v):
        if not v:
            self.e4_info.setText("先选一个版本")
            return
        mods = Path(v["dir"]) / "mods"
        loaded = "%s　加载器 %s" % (v["mc"] or "未知版本", v["loader"] or "原版")
        self.e4_info.setText("选中：%s（%s）%s会装到：%s" % (v["name"], loaded, "　", mods))'''
new_info = r'''    def _e4_info_for(self, v):
        if not v:
            self.e4_info.setText("先选一个版本")
            return
        mods = Path(v["dir"]) / "mods"
        loaded = "%s　加载器 %s" % (v["mc"] or "未知版本", v["loader"] or "原版")
        d = self.e4_mod_ver.currentData()
        mv = ""
        if isinstance(d, dict):
            mv = "　·　e4mc %s" % (d.get("version_number") or "-")
        self.e4_info.setText("选中：%s（%s）%s%s\n会装到：%s%s"
                             % (v["name"], loaded, mv, "　", mods, self._mod_match_note()))'''
assert old_info in t
t = t.replace(old_info, new_info, 1)

# 4) 安装时优先用选中的具体文件
old_inst = '''        base = Path(v["dir"])
        self._e4_target = v["name"]
        self.e4_btn.setEnabled(False)
        self.e4_btn.setText("  正在下载…")
        self.e4_state.setText("正在从 Modrinth 找 e4mc（%s / %s），装进「%s」的 mods…"
                             % (ver, loader, v["name"]))
        job = run_job(lambda sig: mods_api.install_mod(
            "e4mc", ver, loader, mods_dir=base / "mods"))'''
new_inst = '''        base = Path(v["dir"])
        self._e4_target = v["name"]
        chosen = self.e4_mod_ver.currentData()
        self.e4_btn.setEnabled(False)
        self.e4_btn.setText("  正在下载…")
        if isinstance(chosen, dict):
            self.e4_state.setText("正在下载 e4mc %s（MC %s），装进「%s」的 mods…"
                                 % (chosen.get("version_number") or "-",
                                    self._fmt_mc(chosen.get("game_versions")), v["name"]))
            job = run_job(lambda sig: mods_api.install_version_obj(
                chosen, "mod", mods_dir=base / "mods"))
        else:
            self.e4_state.setText("正在从 Modrinth 找 e4mc（%s / %s），装进「%s」的 mods…"
                                 % (ver, loader, v["name"]))
            job = run_job(lambda sig: mods_api.install_mod(
                "e4mc", ver, loader, mods_dir=base / "mods"))'''
assert old_inst in t
t = t.replace(old_inst, new_inst, 1)

# 5) refresh_inst 填完版本后拉 mod 版本列表
old_tail = '''        self.e4_ver.blockSignals(False)
        target = self.e4_ver.currentData()
        self._e4_info_for(target)'''
new_tail = '''        self.e4_ver.blockSignals(False)
        self._e4_info_for(self.e4_ver.currentData())
        self.load_e4_mods()'''
assert old_tail in t
t = t.replace(old_tail, new_tail, 1)

P.write_text(t, "utf-8")
print("patched mod-version combo")
