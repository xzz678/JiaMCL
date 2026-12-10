import pathlib

p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\instance_page.py")
s = p.read_text("utf-8")

# --- imports
s = s.replace('''import os

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon''',
'''import os
import shutil

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QPixmap''')
s = s.replace('''from core.config import cfg
from core.net import human_size''',
'''from core.config import DATA_DIR, cfg
from core.net import human_size''')
s = s.replace('''from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QHBoxLayout,
                               QLabel, QLineEdit, QProgressBar, QPlainTextEdit,
                               QPushButton, QScrollArea, QVBoxLayout, QWidget)''',
'''from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog,
                               QHBoxLayout, QLabel, QLineEdit, QProgressBar,
                               QPlainTextEdit, QPushButton, QScrollArea,
                               QVBoxLayout, QWidget)''')

# --- 行内加图标/备注/编辑/打开目录
old = '''        icon = QLabel()
        icon.setFixedSize(46, 46)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(f"background:{PRIMARY_SOFT}; border-radius:12px;")
        icon.setPixmap(make_icon("pack", PRIMARY_DARK, 24).pixmap(24, 24))
        h.addWidget(icon)'''
new = '''        icon = QLabel()
        icon.setFixedSize(46, 46)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(f"background:{PRIMARY_SOFT}; border-radius:12px;")
        icon.setPixmap(make_icon("pack", PRIMARY_DARK, 24).pixmap(24, 24))
        custom = it.get("icon") or ""
        if custom and os.path.exists(custom):
            pm = QPixmap(custom)
            if not pm.isNull():
                icon.setPixmap(pm.scaled(40, 40, Qt.KeepAspectRatioByExpanding,
                                         Qt.SmoothTransformation))
        h.addWidget(icon)'''
assert s.count(old) == 1
s = s.replace(old, new)

old = '''        path_label = label(it.get("dir") or "", "MutedSm")
        path_label.setWordWrap(True)
        box.addWidget(path_label)
        h.addLayout(box, 1)'''
new = '''        if it.get("note"):
            note = label(it["note"], "MutedSm")
            note.setWordWrap(True)
            box.addWidget(note)
        path_label = label(it.get("dir") or "", "MutedSm")
        path_label.setWordWrap(True)
        box.addWidget(path_label)
        h.addLayout(box, 1)'''
assert s.count(old) == 1
s = s.replace(old, new)

old = '''        dup = icon_button("pack", PRIMARY_DARK, 15, "", "Soft", "复制实例")'''
new = '''        edit = icon_button("settings", PRIMARY_DARK, 15, "", "Soft", "编辑名称 / 备注 / 图标")
        edit.clicked.connect(lambda _=False, i=it: self.edit_instance(i))
        h.addWidget(edit)

        opend = icon_button("folder", PRIMARY_DARK, 15, "", "Soft", "打开实例目录")
        opend.clicked.connect(lambda _=False, i=it: self.open_dir(i))
        h.addWidget(opend)

        dup = icon_button("pack", PRIMARY_DARK, 15, "", "Soft", "复制实例")'''
assert s.count(old) == 1
s = s.replace(old, new)

# --- 新增方法
old = '''    def duplicate(self, it):'''
new = '''    def open_dir(self, it):
        d = instances.instance_dir(it)
        instances.ensure_layout(d)
        try:
            os.startfile(str(d))
        except Exception as e:  # noqa: BLE001
            self.sub.setText(f"打不开目录：{e}")

    def edit_instance(self, it):
        dlg = EditInstanceDialog(self.win, it)
        if dlg.exec() != QDialog.Accepted:
            return
        data = dlg.result_data()
        instances.update(it["id"], **data)
        if instances.current().get("id") == it["id"]:
            if data.get("version"):
                cfg["last_version"] = data["version"]
            cfg.save()
        self.refresh()
        self.win.refresh_all()

    def duplicate(self, it):'''
assert s.count(old) == 1
s = s.replace(old, new)

# --- 安装流：安装完成后把实例指向加载器版本 id
old = '''            if loader and loader != "原版":
                log(f"正在安装 {loader} …")
                loaders.install(loader, mc_version, loader_ver,
                                java_path=res.get("java") or "", on_progress=prog, on_log=log)
            return res'''
new = '''            if loader and loader != "原版":
                log(f"正在安装 {loader} …")
                vid = loaders.install(loader, mc_version, loader_ver,
                                      java_path=res.get("java") or "",
                                      on_progress=prog, on_log=log)
                inst = instances.current()
                if inst:
                    instances.update(inst["id"], version=vid or inst.get("version"),
                                     loader=loader, loader_version=loader_ver)
                    cfg["last_version"] = vid or mc_version
                    cfg.save()
                log(f"实例已指向 {vid}")
            return res'''
assert s.count(old) == 1
s = s.replace(old, new)

# --- 已有实例装加载器：传实例目录 + 回写版本
old = '''        def work(sig):
            log = log_to(sig)
            prog = progress_to(sig)
            return loaders.install(name, self.mc, ver, on_progress=prog, on_log=log)

        dlg = ProgressDialog(self.win, f"安装 {name} {ver or '最新'}", work,
                             on_done=lambda _r: self.page.refresh())
        dlg.exec()
        self.accept()'''
new = '''        inst = self.page.current_inst

        def work(sig):
            log = log_to(sig)
            prog = progress_to(sig)
            return loaders.install(name, self.mc, ver, on_progress=prog, on_log=log,
                                   game_dir=str(instances.instance_dir(inst)) if inst else "")

        def done(vid):
            if inst and vid:
                instances.update(inst["id"], version=vid, loader=name,
                                 loader_version=ver)
                if instances.current().get("id") == inst["id"]:
                    cfg["last_version"] = vid
                    cfg.save()
            self.page.refresh()

        dlg = ProgressDialog(self.win, f"安装 {name} {ver or '最新'}", work, on_done=done)
        dlg.exec()
        self.accept()'''
assert s.count(old) == 1
s = s.replace(old, new)

# LoaderDialog 需要知道是哪个实例
s = s.replace('''    def install_loader(self, it):
        mc = it.get("version") or ""
        if not mc:
            return
        LoaderDialog(self.win, self, mc).exec()''',
'''    def install_loader(self, it):
        mc = it.get("version") or ""
        if not mc:
            self.sub.setText("这个实例还没有绑定游戏版本，先编辑实例选一个版本")
            return
        dlg = LoaderDialog(self.win, self, mc)
        dlg.current_inst = it
        dlg.exec()''')
s = s.replace('''        self.mc = mc_version
        self.setWindowTitle("安装加载器")''',
'''        self.mc = mc_version
        self.current_inst = None
        self.setWindowTitle("安装加载器")''')

# --- 新建实例：版本变了也要刷新加载器版本
s = s.replace('''        self.loader.currentTextChanged.connect(self._on_loader)''',
'''        self.loader.currentTextChanged.connect(self._on_loader)
        self.version.currentTextChanged.connect(self._on_loader)''')
s = s.replace('''    def _on_loader(self, name):''',
'''    def _on_loader(self, *_a):
        name = self.loader.currentText()''')

# --- 编辑实例弹窗
s = s.rstrip() + '''


class EditInstanceDialog(QDialog):
    """编辑实例：名称、备注、版本、加载器、图标。"""

    def __init__(self, win, inst):
        super().__init__(win)
        self.win = win
        self.inst = dict(inst)
        self.icon_path = inst.get("icon") or ""
        self.setWindowTitle("编辑实例")
        self.setFixedWidth(520)
        self.setStyleSheet(f"QDialog{{background:{CARD};}}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(12)
        lay.addWidget(label("编辑实例", "H1"))

        top = QHBoxLayout()
        top.setSpacing(12)
        self.preview = QLabel()
        self.preview.setFixedSize(52, 52)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setStyleSheet(f"background:{PRIMARY_SOFT}; border-radius:13px;")
        top.addWidget(self.preview)
        pick = QPushButton("选择图标")
        pick.setObjectName("Ghost")
        pick.clicked.connect(self._pick_icon)
        top.addWidget(pick)
        reset = QPushButton("恢复默认")
        reset.setObjectName("Ghost")
        reset.clicked.connect(self._reset_icon)
        top.addWidget(reset)
        top.addStretch(1)
        lay.addLayout(top)

        lay.addWidget(label("名称", "H3"))
        self.name = QLineEdit(inst.get("name") or "")
        lay.addWidget(self.name)

        lay.addWidget(label("备注", "H3"))
        self.note = QLineEdit(inst.get("note") or "")
        self.note.setPlaceholderText("例如：和朋友联机用的整合 / 只装光影")
        lay.addWidget(self.note)

        row = QHBoxLayout()
        row.setSpacing(10)
        c1 = QVBoxLayout()
        c1.setSpacing(4)
        c1.addWidget(label("游戏版本", "H3"))
        self.version = QComboBox()
        self.version.setEditable(True)
        self.version.setMinimumWidth(160)
        c1.addWidget(self.version)
        row.addLayout(c1)
        c2 = QVBoxLayout()
        c2.setSpacing(4)
        c2.addWidget(label("加载器", "H3"))
        self.loader = QComboBox()
        self.loader.addItems(LOADER_NAMES)
        c2.addWidget(self.loader)
        row.addLayout(c2)
        c3 = QVBoxLayout()
        c3.setSpacing(4)
        c3.addWidget(label("加载器版本", "H3"))
        self.loader_ver = QComboBox()
        c3.addWidget(self.loader_ver)
        row.addLayout(c3)
        lay.addLayout(row)

        row2 = QHBoxLayout()
        row2.addStretch(1)
        cancel = QPushButton("取消")
        cancel.setObjectName("Ghost")
        cancel.clicked.connect(self.reject)
        row2.addWidget(cancel)
        ok = QPushButton("保存")
        ok.setObjectName("Primary")
        ok.clicked.connect(self.accept)
        row2.addWidget(ok)
        lay.addLayout(row2)

        self._paint_icon()
        QTimer.singleShot(50, self._fill)

    def _paint_icon(self):
        if self.icon_path and os.path.exists(self.icon_path):
            pm = QPixmap(self.icon_path)
            if not pm.isNull():
                self.preview.setPixmap(pm.scaled(48, 48, Qt.KeepAspectRatioByExpanding,
                                                 Qt.SmoothTransformation))
                return
        self.preview.setPixmap(make_icon("pack", PRIMARY_DARK, 24).pixmap(24, 24))

    def _pick_icon(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择实例图标", "",
                                              "图片 (*.png *.jpg *.jpeg *.ico)")
        if not path:
            return
        try:
            icons_dir = DATA_DIR / "icons"
            icons_dir.mkdir(parents=True, exist_ok=True)
            dest = icons_dir / f"{self.inst['id']}.png"
            pm = QPixmap(path)
            if not pm.isNull():
                pm = pm.scaled(128, 128, Qt.KeepAspectRatioByExpanding,
                               Qt.SmoothTransformation)
                pm.save(str(dest), "PNG")
            else:
                shutil.copy2(path, dest)
            self.icon_path = str(dest)
        except Exception:
            self.icon_path = path
        self._paint_icon()

    def _reset_icon(self):
        self.icon_path = ""
        self._paint_icon()

    def _fill(self):
        if not self.win.manifest:
            self.win.ensure_manifest(lambda _: self._fill())
            return
        cur = self.inst.get("version") or ""
        self.version.clear()
        if cur:
            self.version.addItem(cur, cur)
        for v in (self.win.manifest.get("versions") or [])[:200]:
            if v["id"] != cur:
                self.version.addItem(v["id"], v["id"])
        self.version.setCurrentText(cur)
        lname = self.inst.get("loader") or "原版"
        idx = self.loader.findText({"": "原版"}.get(lname, lname))
        self.loader.setCurrentIndex(max(0, idx))
        QTimer.singleShot(50, self._load_loader_versions)

    def _load_loader_versions(self):
        name = self.loader.currentText()
        cur = self.inst.get("loader_version") or ""
        self.loader_ver.clear()
        self.loader_ver.addItem("最新", "")
        if cur:
            self.loader_ver.addItem(cur, cur)
            self.loader_ver.setCurrentIndex(1)
        if name == "原版":
            return
        mc = self.version.currentText().strip()

        def work(sig):
            return loaders.versions_for(name, mc)

        job = run_job(work)
        job.signals.done.connect(self._add_loader_versions)

    def _add_loader_versions(self, vers):
        cur = self.loader_ver.currentData() or ""
        seen = {self.loader_ver.itemData(i) for i in range(self.loader_ver.count())}
        for v in (vers or [])[:40]:
            if v not in seen:
                self.loader_ver.addItem(v, v)

    def result_data(self):
        name = self.loader.currentText()
        return {
            "name": self.name.text().strip() or self.inst.get("name"),
            "note": self.note.text().strip(),
            "icon": self.icon_path,
            "version": self.version.currentText().strip(),
            "loader": "" if name == "原版" else name,
            "loader_version": self.loader_ver.currentData() or "",
        }
'''
p.write_text(s, "utf-8")
print("instance page patched")