import pathlib
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

# ---------- core/launch.py：记录当前进程 + 结束 ----------
lp = root / "core/launch.py"
s = lp.read_text("utf-8")

if "_CURRENT" not in s:
    s = s.replace("import subprocess", "import subprocess\nimport threading as _threading")
    marker = "def launch(version_id: str"
    tracker = '''_CURRENT = {"proc": None}


def current_proc():
    """当前正在运行的游戏进程（没有则 None）。"""
    p = _CURRENT.get("proc")
    if p is not None and p.poll() is not None:
        _CURRENT["proc"] = None
        return None
    return p


def stop_game(force: bool = True) -> bool:
    """一键关闭游戏（含子进程）。返回是否真的杀掉了一个进程。"""
    p = current_proc()
    if p is None:
        return False
    try:
        if os.name == "nt":
            flags = 0x08000000  # CREATE_NO_WINDOW
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"],
                           creationflags=flags, capture_output=True)
        else:
            p.terminate()
        try:
            p.wait(timeout=8)
        except Exception:
            p.kill()
        return True
    except Exception:
        try:
            p.kill()
            return True
        except Exception:
            return False
    finally:
        _CURRENT["proc"] = None


'''
    s = s.replace(marker, tracker + marker, 1)

s = s.replace('''    def reader():
        try:''',
              '''    _CURRENT["proc"] = proc

    def reader():
        try:''')
s = s.replace('''        code = proc.wait()
        if on_exit:''',
              '''        code = proc.wait()
        if _CURRENT.get("proc") is proc:
            _CURRENT["proc"] = None
        if on_exit:''')
lp.write_text(s, "utf-8")
print("launch:", "def stop_game" in s, "| _CURRENT set:", '_CURRENT["proc"] = proc' in s)

# ---------- ui/pages.py：关闭按钮 ----------
pp = root / "ui/pages.py"
t = pp.read_text("utf-8")

old_btn = '''        self.launch_btn.clicked.connect(self.on_launch)
        row.addWidget(self.version_combo)
        row.addWidget(self.launch_btn)
        row.addStretch(1)'''
new_btn = '''        self.launch_btn.clicked.connect(self.on_launch)
        self.kill_btn = QPushButton("关闭游戏")
        self.kill_btn.setCursor(Qt.PointingHandCursor)
        self.kill_btn.setFixedHeight(46)
        self.kill_btn.setMinimumWidth(96)
        self.kill_btn.setVisible(False)
        self.kill_btn.setStyleSheet(
            "QPushButton{background:#FFFFFF; color:#E9558A; border:1.5px solid #F3C9D8;"
            "border-radius:10px; font-size:13.5px; font-weight:600; padding:0 20px;}"
            "QPushButton:hover{background:#FFF4F8; border-color:#E9558A;}"
            "QPushButton:pressed{background:#FCE7EF;}"
        )
        self.kill_btn.clicked.connect(self.kill_game)
        row.addWidget(self.version_combo)
        row.addWidget(self.launch_btn)
        row.addWidget(self.kill_btn)
        row.addStretch(1)'''
assert t.count(old_btn) == 1
t = t.replace(old_btn, new_btn)

# 连接 done → 显示关闭按钮
t = t.replace('''        job = run_job(work)
        job.signals.log.connect(self.append_log)
        job.signals.progress.connect(self._on_progress)
        job.signals.error.connect(self._on_error)
        job.signals.exited.connect(self._on_exit)''',
              '''        job = run_job(work)
        job.signals.log.connect(self.append_log)
        job.signals.progress.connect(self._on_progress)
        job.signals.error.connect(self._on_error)
        job.signals.exited.connect(self._on_exit)
        job.signals.done.connect(self._on_launched)''')

t = t.replace('''    def _on_progress(self, pct, text):''',
              '''    def _on_launched(self, proc):
        self.bar.setValue(0)
        self.bar.setVisible(False)
        self.status.setText("游戏运行中，退出时这里会自动更新")
        self.launch_btn.setEnabled(True)
        self.launch_btn.setText("启动游戏")
        self.kill_btn.setVisible(True)
        self.append_log("游戏已启动，跑完想关就直接点「关闭游戏」")

    def kill_game(self):
        from core import launch as launch_mod
        self.kill_btn.setEnabled(False)
        self.kill_btn.setText("正在关闭…")
        ok = launch_mod.stop_game()
        self.append_log("已强制关闭游戏" if ok else "没有正在运行的游戏进程")
        self.kill_btn.setEnabled(True)
        self.kill_btn.setText("关闭游戏")
        if ok:
            QTimer.singleShot(1200, lambda: self.kill_btn.setVisible(False))
        else:
            self.kill_btn.setVisible(False)

    def _on_progress(self, pct, text):''')

# 退出/失败时隐藏
t = t.replace('''    def _on_error(self, msg):
        self.launch_btn.setEnabled(True)
        self.launch_btn.setText("启动游戏")''',
              '''    def _on_error(self, msg):
        self.kill_btn.setVisible(False)
        self.launch_btn.setEnabled(True)
        self.launch_btn.setText("启动游戏")''')
t = t.replace('''    def _on_exit(self, code):
        self.launch_btn.setEnabled(True)
        self.launch_btn.setText("启动游戏")''',
              '''    def _on_exit(self, code):
        self.kill_btn.setVisible(False)
        self.launch_btn.setEnabled(True)
        self.launch_btn.setText("启动游戏")''')

pp.write_text(t, "utf-8")
print("kill_btn:", "kill_game" in t)