"""音乐目录：默认放到 C 盘根目录，并允许用户自改目录（设置页加打开 / 恢复默认）。"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(p):
    with io.open(p, "r", encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


# ---------------- main_window.py ----------------
MW = os.path.join(ROOT, "ui", "main_window.py")
s = read(MW)

old = '''    def _init_music(self):
        from .music import MusicDot

        self.music = MusicDot(self)
        self.music.hide()
        self._place_music()
        if cfg.get("music_enabled"):
            folder = cfg.get("music_dir") or ""
            if self.music.start(folder):
                self.music.raise_()'''
new = '''    def _init_music(self):
        from .music import MusicDot, ensure_music_dir

        self.music = MusicDot(self)
        self.music.hide()
        self._place_music()
        # 第一次启动就把目录建出来（默认 C:\\\\JiaMC音乐），用户自己改过的目录优先
        folder = ensure_music_dir()
        if cfg.get("music_enabled"):
            if self.music.start(folder):
                self.music.raise_()'''
assert s.count(old) == 1, "init_music anchor"
s = s.replace(old, new, 1)

old = '''    def music_toggle(self, enabled, folder=None):
        """设置页调用：开 / 关本地音乐。目录留空就用系统音乐文件夹。"""
        folder = folder if folder is not None else (cfg.get("music_dir") or "")'''
new = '''    def music_toggle(self, enabled, folder=None):
        """设置页调用：开 / 关本地音乐。目录留空就用默认目录。"""
        from .music import ensure_music_dir

        folder = (folder or "").strip() or ensure_music_dir()'''
assert s.count(old) == 1, "music_toggle anchor"
s = s.replace(old, new, 1)
write(MW, s)

# ---------------- pages.py ----------------
PG = os.path.join(ROOT, "ui", "pages.py")
s = read(PG)

old = '''        drow = QHBoxLayout()
        drow.addWidget(label("音乐目录", "Muted"))
        self.music_dir = QLineEdit()
        self.music_dir.setPlaceholderText("留空则扫默认音乐文件夹")
        drow.addWidget(self.music_dir, 1)
        mb = QPushButton("浏览")
        mb.setObjectName("Ghost")
        mb.setCursor(Qt.PointingHandCursor)
        mb.clicked.connect(self.browse_music)
        drow.addWidget(mb)
        mv.addLayout(drow)'''
new = '''        drow = QHBoxLayout()
        drow.addWidget(label("音乐目录", "Muted"))
        self.music_dir = QLineEdit()
        self.music_dir.setPlaceholderText("留空则用默认目录 C:\\\\" + ROOT_DIR_NAME)
        drow.addWidget(self.music_dir, 1)
        mb = QPushButton("浏览")
        mb.setObjectName("Ghost")
        mb.setCursor(Qt.PointingHandCursor)
        mb.clicked.connect(self.browse_music)
        drow.addWidget(mb)
        ob = QPushButton("打开")
        ob.setObjectName("Ghost")
        ob.setCursor(Qt.PointingHandCursor)
        ob.clicked.connect(self.open_music_dir)
        drow.addWidget(ob)
        rb = QPushButton("恢复默认")
        rb.setObjectName("Ghost")
        rb.setCursor(Qt.PointingHandCursor)
        rb.clicked.connect(self.reset_music_dir)
        drow.addWidget(rb)
        mv.addLayout(drow)
        self.music_hint = label("", "MutedSm")
        mv.addWidget(self.music_hint)'''
assert s.count(old) == 1, "music dir row anchor"
s = s.replace(old, new, 1)

old = '''    def browse_music(self):
        path = QFileDialog.getExistingDirectory(
            self, "选择音乐文件夹", self.music_dir.text().strip() or str(Path.home()))
        if path:
            self.music_dir.setText(path)'''
new = '''    def browse_music(self):
        path = QFileDialog.getExistingDirectory(
            self, "选择音乐文件夹",
            self.music_dir.text().strip() or default_music_dir())
        if path:
            self.music_dir.setText(path)
            self._refresh_music_hint()

    def open_music_dir(self):
        from PySide6.QtGui import QDesktopServices

        folder = self.music_dir.text().strip() or default_music_dir()
        try:
            Path(folder).mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
        except Exception as e:  # noqa: BLE001
            self.music_hint.setText(f"打不开：{e}")

    def reset_music_dir(self):
        path = default_music_dir()
        self.music_dir.setText(path)
        self._refresh_music_hint()

    def _refresh_music_hint(self):
        folder = self.music_dir.text().strip() or default_music_dir()
        from .music import scan_tracks

        try:
            n = len(scan_tracks(folder))
        except Exception:
            n = 0
        self.music_hint.setText(
            f"当前目录：{folder}　·　找到 {n} 首"
            + ("" if n else "（把 mp3 拖进去再点保存）"))'''
assert s.count(old) == 1, "browse_music anchor"
s = s.replace(old, new, 1)

old = '''        self.music_dir.setText(str(cfg.get("music_dir") or ""))'''
new = '''        self.music_dir.setText(str(cfg.get("music_dir") or default_music_dir()))
        self._refresh_music_hint()'''
assert s.count(old) == 1, "load music dir anchor"
s = s.replace(old, new, 1)
write(PG, s)

print("patched ok")