"""验证：e4mc「mod 版本」下拉按加载器分组、标 MC 版本、按所选文件精确安装。"""
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from ui import theme as _theme
from core.config import cfg

tmp = Path(tempfile.gettempdir()) / "jiamcl_mcdir"
cfg["game_dir"] = str(tmp)
cfg["glass"] = True

app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))
from ui.main_window import MainWindow

w = MainWindow()
w.resize(1240, 780)
w.show()
out = ROOT / "tools"
state = {"tries": 0}


def step1():
    w.goto_page(5)
    ov = w.online
    ov.refresh_inst()
    poll()


def poll():
    ov = w.online
    state["tries"] += 1
    if getattr(ov, "_e4_files", None) is None and state["tries"] < 30:
        QTimer.singleShot(1000, poll)
        return
    files = getattr(ov, "_e4_files", None)
    print("mod files", len(files or []))
    print("combo items", ov.e4_mod_ver.count())
    for i in range(ov.e4_mod_ver.count()):
        d = ov.e4_mod_ver.itemData(i)
        flag = "H" if d is None else "V"
        print(" ", flag, i, ov.e4_mod_ver.itemText(i))
    for i in range(ov.e4_ver.count()):
        if ov.e4_ver.itemData(i)["name"] == "1.21.1-fabric":
            ov.e4_ver.setCurrentIndex(i)
    print("after switch:", ov.e4_mod_ver.currentText())
    print("info:", ov.e4_info.text().replace("\n", " / "))
    w.grab().save(str(out / "online_e4_modver.png"))
    # 挑一个支持 1.21.1 的文件（如果有）
    pick = None
    for i in range(ov.e4_mod_ver.count()):
        d = ov.e4_mod_ver.itemData(i)
        if (isinstance(d, dict)
                and "1.21.1" in (d.get("game_versions") or [])
                and ov.e4_ver.currentData()["mc"] != "1.21.1"):
            pick = i
            break
    if pick is None:
        # 挑最后一个具体文件
        for i in range(ov.e4_mod_ver.count() - 1, -1, -1):
            if isinstance(ov.e4_mod_ver.itemData(i), dict):
                pick = i
                break
    ov.e4_mod_ver.setCurrentIndex(pick)
    ov._e4_info_for(ov.e4_ver.currentData())
    print("chosen:", ov.e4_mod_ver.currentText())
    print("info2:", ov.e4_info.text().replace("\n", " / "))
    w.grab().save(str(out / "online_e4_modver.png"))
    ov.install_e4mc()
    QTimer.singleShot(16000, step2)


def step2():
    ov = w.online
    print("state:", ov.e4_state.text().splitlines()[0])
    md = Path(ov.e4_ver.currentData()["dir"]) / "mods"
    print("files", [p.name for p in md.glob("*.jar")] if md.exists() else "none")
    app.quit()


QTimer.singleShot(900, step1)
app.exec()
