import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "windows")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import Qt, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv[:1])
from ui import theme  # noqa: E402

app.setStyleSheet(theme.build_qss())
from ui.main_window import MainWindow  # noqa: E402

win = MainWindow()
win.setAttribute(Qt.WA_DontShowOnScreen)
win.show()


def shot():
    out = Path(__file__).resolve().parent / "preview"
    out.mkdir(exist_ok=True)
    win.grab(0, 0, 320, 130).save(str(out / "square_avatar_corner.png"))
    win.grab().save(str(out / "square_avatar.png"))
    print("saved")
    app.quit()


QTimer.singleShot(4000, shot)
app.exec()