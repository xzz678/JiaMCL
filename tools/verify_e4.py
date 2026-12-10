import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

from ui import theme as _theme
app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))

# ---- 1) 用临时实例验证真实下载
from core import instances, mods

tmp = Path(os.environ.get("TEMP", ".")) / "jiamcl_e4_test"
inst = instances.create("e4mc测试", "1.20.1", "fabric", base_dir=str(tmp))
print("temp inst", inst["id"], inst["version"], inst["loader"])
try:
    path = mods.install_mod("e4mc", "1.20.1", "fabric", mods_dir=tmp / "mods")
    print("downloaded", Path(path).name, Path(path).stat().st_size)
except Exception as e:
    print("DOWNLOAD FAIL", e)
finally:
    instances.delete(inst["id"], remove_files=True)

# ---- 2) 联机页渲染
from ui.main_window import MainWindow

w = MainWindow()
w.resize(1200, 760)
w.show()
print("sidebar items", [t for t, _ in w.sidebar.ITEMS])
print("has java page", hasattr(w, "java_page"))
print("stack count", w.stack.count())


def go():
    w.goto_page(5)
    QTimer.singleShot(500, shot)


def shot():
    w.grab().save(str(ROOT / "tools" / "online_e4mc.png"))
    print("online refresh ok", w.online.e4_info.text())
    print("e4 btn", w.online.e4_btn.text())
    app.quit()


QTimer.singleShot(800, go)
app.exec()
