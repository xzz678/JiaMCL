import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from ui import theme as _theme
from core.config import cfg

cfg["game_dir"] = r"E:\PCL 正式版 2.12.1\.minecraft"
cfg["glass"] = True

app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))
from ui.main_window import MainWindow

w = MainWindow()
w.resize(1240, 780)
w.show()


def go():
    w.goto_page(5)
    w.online.refresh_inst()
    QTimer.singleShot(8000, shot)


def shot():
    ov = w.online
    print("pick", ov.e4_ver.currentText().replace("\u3000", " "))
    print("mod", ov.e4_mod_ver.currentText())
    print("info", ov.e4_info.text().replace("\n", " / "))
    w.grab().save(str(ROOT / "tools" / "online_e4_real.png"))
    app.quit()


QTimer.singleShot(900, go)
app.exec()
