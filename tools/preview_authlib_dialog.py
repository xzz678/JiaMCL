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
from ui.authlib_dialog import AuthlibLoginDialog  # noqa: E402

dlg = AuthlibLoginDialog()
dlg.setAttribute(Qt.WA_DontShowOnScreen)
dlg.show()


def shot():
    out = Path(__file__).resolve().parent / "preview" / "authlib_dialog.png"
    out.parent.mkdir(exist_ok=True)
    dlg.grab().save(str(out))
    print("saved", out)
    app.quit()


QTimer.singleShot(2500, shot)
app.exec()