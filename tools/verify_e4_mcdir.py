"""验证：联机页 e4mc 下拉 = 游戏目录 versions，并装进所选版本 mods。"""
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
w.resize(1200, 760)
w.show()
out = ROOT / "tools"


def step1():
    w.goto_page(5)
    ov = w.online
    ov.refresh_inst()
    print("count", ov.e4_ver.count())
    for i in range(ov.e4_ver.count()):
        print(i, ov.e4_ver.itemText(i).replace("\u3000", " "), ov.e4_ver.itemData(i))
    QTimer.singleShot(900, step2)


def step2():
    ov = w.online
    idx = -1
    for i in range(ov.e4_ver.count()):
        if ov.e4_ver.itemData(i)["name"] == "1.21.1-fabric":
            idx = i
    print("idx", idx)
    ov.e4_ver.setCurrentIndex(idx)
    print("pick", ov.e4_ver.currentData()["name"], ov.e4_ver.currentData()["mc"])
    print('info vis', ov.e4_info.isVisible(), ov.e4_info.geometry(), repr(ov.e4_info.text()[:40]))
    w.grab().save(str(out / "online_e4_mcdir.png"))
    ov.install_e4mc()
    QTimer.singleShot(16000, step3)


def step3():
    ov = w.online
    print("state:", ov.e4_state.text().splitlines()[0])
    md = Path(ov.e4_ver.currentData()["dir"]) / "mods"
    print("files", [p.name for p in md.glob("*.jar")] if md.exists() else "none")
    app.quit()


QTimer.singleShot(900, step1)
app.exec()
