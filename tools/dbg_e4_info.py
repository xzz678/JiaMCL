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

cfg["game_dir"] = str(Path(tempfile.gettempdir()) / "jiamcl_mcdir")
app = QApplication(sys.argv)
app.setStyleSheet(_theme.build_qss(_theme._CURRENT))
from ui.main_window import MainWindow

w = MainWindow()
w.resize(1240, 780)
w.show()


def go():
    w.goto_page(5)
    ov = w.online
    ov.refresh_inst()
    QTimer.singleShot(6000, chk)


def chk():
    ov = w.online
    print("info geo", ov.e4_info.geometry(), "vis", ov.e4_info.isVisible(),
          "h", ov.e4_info.height(), "min", ov.e4_info.minimumHeight())
    print("text", repr(ov.e4_info.text()))
    print("btn geo", ov.e4_btn.geometry())
    w.grab().save(str(ROOT / "tools" / "online_e4_dbg.png"))
    app.quit()


QTimer.singleShot(900, go)
app.exec()
