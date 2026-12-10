from pathlib import Path

p = Path(__file__).resolve().parent.parent / "ui" / "pages_extra.py"
t = p.read_text("utf-8")

old = '''        lay.addWidget(label("联机", "H1"))
        lay.addWidget(label("把局域网房间变成朋友能进的服务器地址", "Muted"))

        card = Card()'''
new = '''        lay.addWidget(label("联机", "H1"))
        lay.addWidget(label("装个 e4mc 模组，开房后自动生成公网地址，不用开端口", "Muted"))

        # ---------- e4mc 一键安装
        e4 = Card()
        ev = QVBoxLayout(e4)
        ev.setContentsMargins(20, 18, 20, 18)
        ev.setSpacing(10)
        eh = QHBoxLayout()
        eh.addWidget(label("e4mc 一键联机", "H2"))
        eh.addWidget(Badge("免端口", "pink"))
        eh.addStretch(1)
        ev.addLayout(eh)
        desc = label("自动从 Modrinth 下载和当前实例「游戏版本 + 加载器」完全匹配的 e4mc，"
                     "装进这个实例的 mods 目录。进游戏按 Esc → 对局域网开放，聊天栏会出现一条 "
                     "xxx.e4mc.link 地址，发给朋友即可。", "MutedSm")
        desc.setWordWrap(True)
        ev.addWidget(desc)

        self.e4_info = label("", "MutedSm")
        self.e4_info.setWordWrap(True)
        ev.addWidget(self.e4_info)

        e4row = QHBoxLayout()
        e4row.setSpacing(10)
        self.e4_btn = QPushButton("  下载并装到当前实例")
        self.e4_btn.setObjectName("Primary")
        self.e4_btn.setIcon(make_icon("download", "#FFFFFF", 15))
        self.e4_btn.setCursor(Qt.PointingHandCursor)
        self.e4_btn.setMinimumHeight(36)
        self.e4_btn.clicked.connect(self.install_e4mc)
        e4row.addWidget(self.e4_btn)
        e4row.addStretch(1)
        ev.addLayout(e4row)

        self.e4_state = label("", "MutedSm")
        self.e4_state.setWordWrap(True)
        ev.addWidget(self.e4_state)
        lay.addWidget(e4)

        card = Card()'''
assert old in t
t = t.replace(old, new, 1)

# refresh 里刷实例信息
old = '''    def refresh(self):
        st = netplay.status()
        room = st.get("room")'''
new = '''    def refresh(self):
        self.refresh_inst()
        st = netplay.status()
        room = st.get("room")'''
assert old in t
t = t.replace(old, new, 1)

old = '''    def copy_addr(self):'''
new = '''    # ---------------- e4mc
    @staticmethod
    def _loader_key(raw):
        s = str(raw or "").lower()
        for k in ("neoforge", "neo", "quilt", "fabric", "forge"):
            if k in s:
                return "neoforge" if k in ("neoforge", "neo") else k
        return ""

    def refresh_inst(self):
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
        self.e4_info.setText(text)

    def install_e4mc(self):
        from core import instances, mods

        inst = instances.current()
        if not inst:
            self.e4_state.setText("先创建一个实例，再去「版本」页装游戏版本。")
            return
        ver = str(inst.get("version") or "").strip()
        loader = self._loader_key(inst.get("loader"))
        if not ver:
            self.e4_state.setText("这个实例还没选游戏版本：去「版本」页装一个正式版再回来。")
            return
        if not loader or loader not in ("fabric", "forge", "neoforge", "quilt"):
            self.e4_state.setText("当前实例是原版，e4mc 需要加载器：先去「版本」页给它装 "
                                  "Fabric / Forge / NeoForge，再回来点这个按钮。")
            return
        base = instances.instance_dir(inst)
        self.e4_btn.setEnabled(False)
        self.e4_btn.setText("  正在下载…")
        self.e4_state.setText("正在从 Modrinth 找 %s / %s 的 e4mc…" % (ver, loader))
        job = run_job(lambda sig: mods.install_mod(
            "e4mc", ver, loader, mods_dir=base / "mods"))
        job.signals.done.connect(self._on_e4_done)
        job.signals.error.connect(self._on_e4_err)

    def _on_e4_done(self, path):
        self.e4_btn.setEnabled(True)
        self.e4_btn.setText("  下载并装到当前实例")
        name = Path(path).name if path else "e4mc"
        self.e4_state.setText("已装好：%s\\n进游戏 → Esc → 对局域网开放，聊天栏会给出 "
                             "xxx.e4mc.link 地址；朋友也必须装同一加载器的 e4mc。" % name)
        self.win.show_toast("e4mc 已装好", name, seconds=4)

    def _on_e4_err(self, err):
        self.e4_btn.setEnabled(True)
        self.e4_btn.setText("  下载并装到当前实例")
        self.e4_state.setText("安装失败：%s\\n换成正式版游戏版本 / 换个加载器再试。" % err)

    def copy_addr(self):'''
assert old in t
t = t.replace(old, new, 1)

# 底部说明改成 e4mc 口径
old = '''        nv.addWidget(label("关于 P2P", "H3"))
        n = label("启动器内置的是局域网识别与地址生成，不做打洞。跨公网请用 "
                  "ZeroTier / Tailscale 组虚拟局域网，或用 frp 把端口映射出去。", "MutedSm")'''
new = '''        nv.addWidget(label("关于联机方式", "H3"))
        n = label("① e4mc（推荐，上面一键装）：开房自动出公网地址，双方都要装同一个加载器的 e4mc；"
                  "② 同一个 Wi-Fi 直接用上面的局域网地址；③ 跨网也可以 ZeroTier / Tailscale 组网，"
                  "或用 frp 映射端口。启动器本身不做打洞。", "MutedSm")'''
assert old in t
t = t.replace(old, new, 1)

p.write_text(t, "utf-8")
print("e4mc card added")
