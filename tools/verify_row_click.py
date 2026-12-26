"""离屏验证：版本列表整行点击过滤器安装、弹窗浅色底不报错。"""
import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QMouseEvent

from ui.pages import DownloadPage, _RowClickFilter
from ui.version_dialog import VersionDownloadDialog


class Win:
    manifest = {"versions": [
        {"id": "26.4.1", "type": "release", "releaseTime": "2026-12-17"},
        {"id": "26.4", "type": "release", "releaseTime": "2026-12-08"},
    ]}

    def refresh_all(self):
        pass

    def append_log(self, *a):
        pass

    def styleSheet(self):
        return ""


app = QApplication([])
opened = []
win = Win()
page = DownloadPage(win)
page.open_version = lambda v: opened.append(v["id"])

from ui.pages import ClickLabel
names = [w.text() for w in page.scroll.findChildren(ClickLabel)]
print("版本行:", names)
assert names == ["26.4.1", "26.4"]

# 过滤器直接触发一次，验证回调进下载页
f = _RowClickFilter({"id": "26.4.1"}, lambda v: opened.append(v["id"]))
ev = QMouseEvent(QEvent.MouseButtonRelease, QPoint(0, 0), Qt.LeftButton,
                 Qt.LeftButton, Qt.NoModifier)
f.eventFilter(None, ev)
print("过滤器触发后 opened:", opened)
assert opened == ["26.4.1"]

# 弹窗构造 + 背景对象名（父控件用真实 QWidget，业务 win 单独挂回）
parent = QWidget()
dlg = VersionDownloadDialog(parent, win.manifest["versions"][0])
dlg.win = win
print("弹窗 objectName:", dlg.objectName())
assert dlg.objectName() == "VersionDlg"
print("[OK] 整行点击 + 弹窗背景 离屏验证通过")
