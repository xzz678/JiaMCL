"""验证：联机页 e4mc 下拉列的是「游戏目录里的 MC 版本」，并装进该版本 mods。"""
import json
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
vers = tmp / "versions"
if vers.exists():
    import shutil
    shutil.rmtree(vers)
vers.mkdir(parents=True, exist_ok=True)

# 原版版本
v1 = vers / "1.20.1"
v1.mkdir()
(v1 / "1.20.1.json").write_text(json.dumps({"id": "1.20.1", "libraries": []}), "utf-8")

# fabric 版本
v2 = vers / "1.20.1-fabric-loader-0.15.1"
v2.mkdir()
(v2 / (v2.name + ".json")).write_text(json.dumps({
    "id": v2.name,
    "inheritsFrom": "1.20.1",
    "libraries": [{"name": "net.fabricmc:fabric-loader:0.15.1"}],
}), "utf-8")

# 另一个 fabric 档（1.21.1）
v3 = vers / "1.21.1-fabric"
v3.mkdir()
(v3 / "1.21.1-fabric.json").write_text(json.dumps({
    "id": "fabric-loader-0.16.5-1.21.1",
    "inheritsFrom": "1.21.1",
    "libraries": [{"name": "net.fabricmc:fabric-loader:0.16.5"}],
}), "utf-8")

cfg["game_dir"] = str(tmp)
cfg["glass"] = True

app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))
from ui.main_window import MainWindow

w = MainWindow()
w.resize(1200, 760)
w.show()
w.apply_visual_fx()
out = ROOT / "tools"


def step1():
    w.goto_page(5)
    ov = w.online
    ov.refresh_inst()
    print("combo count", ov.e4_ver.count())
    for i in range(ov.e4_ver.count()):
        ov.e4_ver.setCurrentIndex(i)
        print(" ", i, ov.e4_ver.currentText().replace("\u3000", " "),
              "|", ov.e4_ver.currentData()["mc"], ov.e4_ver.currentData()["loader"] or "原版")
    # 选 1.21.1-fabric
    for i in range(ov.e4_ver.count()):
        if ov.e4_ver.currentData()["name"] == "1.21.1-fabric":
            ov.e4_ver.setCurrentIndex(i)
            break
    print("pick:", ov.e4_ver.currentData())
    print("info:", ov.e4_info.text().replace("\n", " / "))
    w.grab().save(str(out / "online_e4_mcdir.png"))
    ov.install_e4mc()
    QTimer.singleShot(16000, step2)


def step2():
    ov = w.online
    print("state:", ov.e4_state.text().splitlines()[0])
    md = v3 / "mods"
    print("files", [p.name for p in md.glob("*.jar")] if md.exists() else "none")
    app.quit()


QTimer.singleShot(900, step1)
app.exec()
