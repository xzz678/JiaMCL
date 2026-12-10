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
win.home.refresh()
win.show_toast("下载完成", "sodium-fabric-0.6.13.jar 已保存到 mods")
win.progress_toast("demo", "Complementary Reimagined", "42%  下载中 3.1 MB / 7.4 MB")


def shot():
    out = Path(__file__).resolve().parent / "preview" / "home_toast.png"
    out.parent.mkdir(exist_ok=True)
    win.grab().save(str(out))
    print("saved", out)
    app.quit()


QTimer.singleShot(4500, shot)
app.exec()