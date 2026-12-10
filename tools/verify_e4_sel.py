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

cfg["glass"] = True
cfg.save()

app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))
from ui.main_window import MainWindow
from core import instances

tmp = Path(tempfile.gettempdir()) / "jiamcl_e4_sel"
inst = instances.create("e4mc下拉测试", "1.20.1", "fabric", base_dir=str(tmp))

w = MainWindow()
w.resize(1200, 760)
w.show()
w.apply_visual_fx()
out = ROOT / "tools"


def step1():
    w.goto_page(5)
    QTimer.singleShot(600, step2)


def step2():
    ov = w.online
    print("combo count", ov.e4_ver.count(), "current", ov.e4_ver.currentText().replace("\u3000", " "))
    idx = ov.e4_ver.findData(inst["id"])
    print("temp idx", idx)
    ov.e4_ver.setCurrentIndex(idx)
    w.grab().save(str(out / "online_e4_sel.png"))
    ov.install_e4mc()
    QTimer.singleShot(15000, step3)


def step3():
    ov = w.online
    print("state:", ov.e4_state.text().splitlines()[0])
    mods = tmp / "mods"
    print("files", [p.name for p in mods.glob("*.jar")] if mods.exists() else "none")
    instances.delete(inst["id"], remove_files=True)
    w.goto_page(7)
    QTimer.singleShot(700, step4)


def step4():
    s = w.settings
    print("blob btn gone", not hasattr(s, "blob_btn"))
    w.grab().save(str(out / "glass_set_merged.png"))
    s.glass_btn.setChecked(False)
    s.toggle_glass()
    print("glass off -> blobs", w.blobs.enabled, w.blobs.isVisible())
    s.glass_btn.setChecked(True)
    s.toggle_glass()
    print("glass on -> blobs", w.blobs.enabled, w.blobs.isVisible())
    w.goto_page(0)
    QTimer.singleShot(500, step5)


def step5():
    w.grab().save(str(out / "blob_strong2.png"))
    app.quit()


QTimer.singleShot(900, step1)
app.exec()
