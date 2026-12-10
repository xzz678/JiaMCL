"""联机页 e4mc 下拉改为「游戏目录里的 MC 版本」，装进对应版本的 mods。"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "ui" / "pages_extra.py"
t = P.read_text("utf-8")

start = t.index("    # ---------------- e4mc")
end = t.index("    def copy_addr(self):")
old = t[start:end]

NEW = '''    # ---------------- e4mc（按游戏目录里的版本安装）
    @staticmethod
    def _loader_key(raw):
        s = str(raw or "").lower()
        for k in ("neoforge", "neo", "quilt", "fabric", "forge"):
            if k in s:
                return "neoforge" if k in ("neoforge", "neo") else k
        return ""

    @staticmethod
    def _mc_of(folder, meta):
        cands = [str(meta.get("inheritsFrom") or ""), str(meta.get("jar") or ""),
                 str(meta.get("id") or ""), str(folder)]
        for c in cands:
            m = re.search(r"(\\d+\\.\\d+(?:\\.\\d+)?)", c)
            if m:
                return m.group(1)
        return ""

    def game_versions(self):
        """扫 <游戏目录>/versions，返回版本 + 加载器 + mods 目录。"""
        import json

        base = Path(str(cfg.game_dir)) / "versions"
        out = []
        if not base.exists():
            return out
        for d in sorted(base.iterdir(), key=lambda p: p.name.lower()):
            if not d.is_dir():
                continue
            jf = d / (d.name + ".json")
            if not jf.exists():
                js = list(d.glob("*.json"))
                if not js:
                    continue
                jf = js[0]
            try:
                meta = json.loads(jf.read_text("utf-8"))
            except Exception:
                meta = {}
            libs = json.dumps(meta.get("libraries") or [], ensure_ascii=False).lower()
            low = (d.name + " " + jf.name).lower()
            if "fabric-loader" in libs or "fabric" in low:
                loader = "fabric"
            elif "neoforged" in libs or "neoforge" in low:
                loader = "neoforge"
            elif "net.minecraftforge" in libs or "forge" in low:
                loader = "forge"
            elif "quilt" in libs or "quilt" in low:
                loader = "quilt"
            else:
                loader = ""
            out.append({"name": d.name, "mc": self._mc_of(d.name, meta),
                        "loader": loader, "dir": str(d)})
        return out

    def refresh_inst(self):
        vs = self.game_versions()
        self._e4_versions = vs
        keep = self.e4_ver.currentData() or {}
        keep_dir = keep.get("dir") if isinstance(keep, dict) else None

        self.e4_ver.blockSignals(True)
        self.e4_ver.clear()
        for v in vs:
            text = "%s　·　%s　·　%s" % (v["name"], v["mc"] or "未知版本",
                                        v["loader"] or "原版")
            self.e4_ver.addItem(text, v)
        if not vs:
            self.e4_ver.blockSignals(False)
            self.e4_info.setText("游戏目录里没扫到版本：先去「设置 → 游戏目录」选对 "
                                 "\.minecraft 文件夹（要含 versions 目录）。")
            return

        # 默认选中和当前实例名字对得上的那个版本
        target = None
        from core import instances

        cur = instances.current() or {}
        cur_name = str(cur.get("name") or "")
        idx = -1
        if keep_dir:
            idx = self.e4_ver.findData(keep)
        if idx < 0 and cur_name:
            for i, v in enumerate(vs):
                if v["name"] == cur_name or v["name"].lower() == cur_name.lower():
                    idx = i
                    break
        if idx < 0:
            idx = 0
        self.e4_ver.setCurrentIndex(idx)
        self.e4_ver.blockSignals(False)
        target = self.e4_ver.currentData()
        self._e4_info_for(target)

    def _e4_info_for(self, v):
        if not v:
            self.e4_info.setText("先选一个版本")
            return
        mods = Path(v["dir"]) / "mods"
        loaded = "%s　加载器 %s" % (v["mc"] or "未知版本", v["loader"] or "原版")
        self.e4_info.setText("选中：%s（%s）\n会装到：%s" % (v["name"], loaded, mods))

    def _on_e4_pick(self, _idx=0):
        self._e4_info_for(self.e4_ver.currentData())

    def install_e4mc(self):
        from core import mods as mods_api

        v = self.e4_ver.currentData()
        if not v:
            self.e4_state.setText("游戏目录里没扫到版本：先去「设置 → 游戏目录」选对文件夹。")
            return
        ver = str(v.get("mc") or "").strip()
        loader = self._loader_key(v.get("loader"))
        if not ver:
            self.e4_state.setText("这个版本的 json 里认不出游戏版本号：换个正式版再试。")
            return
        if loader not in ("fabric", "forge", "neoforge", "quilt"):
            self.e4_state.setText("「%s」是原版，e4mc 需要加载器：先用「版本」页给它装 "
                                 "Fabric / Forge / NeoForge，再回来点这个按钮。" % v["name"])
            return
        base = Path(v["dir"])
        self._e4_target = v["name"]
        self.e4_btn.setEnabled(False)
        self.e4_btn.setText("  正在下载…")
        self.e4_state.setText("正在从 Modrinth 找 e4mc（%s / %s），装进「%s」的 mods…"
                             % (ver, loader, v["name"]))
        job = run_job(lambda sig: mods_api.install_mod(
            "e4mc", ver, loader, mods_dir=base / "mods"))
        job.signals.done.connect(self._on_e4_done)
        job.signals.error.connect(self._on_e4_err)

    def _on_e4_done(self, path):
        self.e4_btn.setEnabled(True)
        self.e4_btn.setText("  下载并安装")
        name = Path(path).name if path else "e4mc"
        self.e4_state.setText("已装好：%s（%s）\\n进游戏 → Esc → 对局域网开放，聊天栏会给出 "
                             "xxx.e4mc.link 地址；朋友也要装同一加载器的 e4mc。"
                             % (name, getattr(self, "_e4_target", "") or ""))
        if hasattr(self.win, "show_toast"):
            self.win.show_toast("e4mc 已装好", name, seconds=4)

    def _on_e4_err(self, err):
        self.e4_btn.setEnabled(True)
        self.e4_btn.setText("  下载并安装")
        self.e4_state.setText("安装失败：%s\\n换成正式版游戏版本 / 换个加载器再试。" % err)

'''

assert "refresh_inst" in old and old.count("def ") >= 5, "old block unexpected"
t = t[:start] + NEW + t[end:]

# 文案与下拉提示
t = t.replace('label("自动从 Modrinth 下载和当前实例「游戏版本 + 加载器」完全匹配的 e4mc，"',
              'label("自动从 Modrinth 下载和所选版本「游戏版本 + 加载器」完全匹配的 e4mc，"')
t = t.replace('"装进这个实例的 mods 目录。进游戏按 Esc → 对局域网开放，聊天栏会出现一条 "',
              '"装进这个版本目录下的 mods。进游戏按 Esc → 对局域网开放，聊天栏会出现一条 "')
t = t.replace('self.e4_ver.setToolTip("选要装进哪个实例（和主页下拉里的是同一批）")',
              'self.e4_ver.setToolTip("选游戏目录里的哪个 MC 版本，装进它的 mods")')
t = t.replace('''        e4row.addWidget(self.e4_ver, 1)
        ev.addLayout(e4row)''',
              '''        e4row.addWidget(self.e4_ver, 1)
        self.e4_ver.currentIndexChanged.connect(self._on_e4_pick)
        ev.addLayout(e4row)''')

if "def _on_e4_pick" not in t:
    raise SystemExit("combo signal patch failed")
P.write_text(t, "utf-8")
print("patched ui/pages_extra.py -> game-dir versions")
print("refresh_inst ok:", "def game_versions" in t)
