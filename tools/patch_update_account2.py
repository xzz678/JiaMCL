import io

root = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"

p = root + r"\ui\main_window.py"
src = io.open(p, encoding="utf-8").read()

src = src.replace("from PySide6.QtCore import QPoint, Qt",
                  "from PySide6.QtCore import QPoint, Qt, QTimer", 1)

old = '''        self.sidebar.refresh_user()
        self.ensure_manifest()
        self._init_music()'''
new = '''        self.sidebar.refresh_user()
        self.refresh_site_account()
        self.ensure_manifest()
        self._init_music()
        # 启动 2 秒后静默查一次新版本（设置过服务器地址才查）
        self._updating = False
        self._upd_job = None
        QTimer.singleShot(2000, lambda: self.check_update(silent=True))'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("main_window init ok")
