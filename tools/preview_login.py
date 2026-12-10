"""离屏渲染微软登录对话框（验证码为默认）的三种状态，不联网。"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QTimer, Qt  # noqa: E402
from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import core.auth as authmod  # noqa: E402
import ui.msa_dialog as md  # noqa: E402
from core.config import cfg  # noqa: E402
from ui import theme  # noqa: E402
from ui.msa_dialog import MSALoginDialog  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preview")
os.makedirs(OUT, exist_ok=True)

app = QApplication(sys.argv)
f = QFont("Microsoft YaHei UI")
f.setPointSize(9)
app.setFont(f)
app.setStyleSheet(theme.QSS)


def shot(widget, name):
    widget.setAttribute(Qt.WA_DontShowOnScreen, True)
    widget.show()
    app.processEvents()
    widget.grab().save(os.path.join(OUT, name))
    print("saved", name)


class _NoOpen:
    @staticmethod
    def openUrl(*_a, **_k):
        pass


md.QDesktopServices = _NoOpen


def fake_device(on_code=None, on_status=None, should_stop=None):
    on_code({"user_code": "3KHERCF9", "verification_uri": "https://www.microsoft.com/link",
             "expires_in": 900, "interval": 5})
    on_status("等待你在网页里确认…")
    time.sleep(30)
    raise authmod.AuthError("测试结束")


def fake_browser(on_status=None, should_stop=None, **_k):
    on_status("已在浏览器打开登录页面，完成登录后会自动继续…")
    time.sleep(30)
    raise authmod.AuthError("测试结束")


authmod.login = fake_device
authmod.login_browser = fake_browser
saved_cid = cfg.get("ms_client_id")

# 1) 未配置客户端 ID
cfg["ms_client_id"] = ""
dlg1 = MSALoginDialog()
shot(dlg1, "login_setup.png")
dlg1.close()

# 2) 默认：验证码已下发
cfg["ms_client_id"] = "11111111-2222-3333-4444-555555555555"
dlg2 = MSALoginDialog()
dlg2.setAttribute(Qt.WA_DontShowOnScreen, True)
dlg2.show()
QTimer.singleShot(2200, lambda: (shot(dlg2, "login_code.png"), app.quit()))
app.exec()
dlg2._stop = True

# 3) 切到浏览器授权
dlg3 = MSALoginDialog()
dlg3.setAttribute(Qt.WA_DontShowOnScreen, True)
dlg3.show()
QTimer.singleShot(600, dlg3._toggle_mode)
QTimer.singleShot(2400, lambda: (shot(dlg3, "login_waiting.png"), app.quit()))
app.exec()
dlg3._stop = True

cfg["ms_client_id"] = saved_cid
print("done")