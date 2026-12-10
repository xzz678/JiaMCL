import http.server
import json
import os
import socketserver
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

VERSION_JSON = {
    "version": "1.6.4",
    "notes": "1. 歌词滚动更顺滑\n2. 音乐页自动推荐\n3. 新增账号登录与更新提示",
    "url": "http://m.jiamc.cc:35164",
    "force": False,
}


class H(http.server.BaseHTTPRequestHandler):
    def _send(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        if self.path.startswith("/version.json"):
            return self._send(VERSION_JSON)
        return self._send({"ok": False, "error": "not found"}, 404)

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        try:
            data = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            data = {}
        if self.path.startswith("/api/me.php"):
            return self._send({"ok": True, "user": {"id": 1, "username": "test"}})
        if self.path.startswith("/api/login.php"):
            if data.get("username") == "test" and data.get("password") == "123456":
                return self._send({"ok": True, "token": "T" * 48,
                                   "user": {"id": 1, "username": "test"}})
            return self._send({"ok": False, "error": "用户名或密码错误"})
        if self.path.startswith("/api/register.php"):
            return self._send({"ok": True, "token": "R" * 48,
                               "user": {"id": 2, "username": data.get("username")}})
        return self._send({"ok": False, "error": "not found"}, 404)

    def log_message(self, *a):
        pass


srv = socketserver.TCPServer(("127.0.0.1", 8799), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()

from PySide6.QtWidgets import QApplication  # noqa: E402
app = QApplication(sys.argv)

from core.config import cfg  # noqa: E402
from core import update, account  # noqa: E402
from ui import theme  # noqa: E402

theme.set_theme(cfg.get("theme", "mint"))

old_base = cfg.get("server_base") or ""
old_site = dict(cfg.get("site_account") or {})
old_skip = cfg.get("update_skip") or ""
base = "http://127.0.0.1:8799"
cfg["server_base"] = base
cfg["update_skip"] = ""
cfg["site_account"] = {}

r = update.check(base)
print("update check:", r.get("ok"), r.get("version"), "need", r.get("need"))
print("login bad:", account.login("test", "wrong").get("error"))
print("login ok:", account.login("test", "123456").get("ok"))
print("is_logged_in:", account.is_logged_in(), account.current().get("username"))
print("verify:", account.verify().get("ok"))

from ui.update_dialog import UpdateDialog  # noqa: E402
from ui.account_dialog import SiteAccountDialog  # noqa: E402

d1 = UpdateDialog(None, r)
d1.show()
for _ in range(6):
    app.processEvents(); time.sleep(0.05)
out1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shot_update.png")
d1.grab().save(out1)

d2 = SiteAccountDialog(None)
d2.show()
d2.set_mode("reg")
d2.user.setText("禾未")
d2.pwd.setText("123456")
for _ in range(6):
    app.processEvents(); time.sleep(0.05)
out2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shot_account.png")
d2.grab().save(out2)
print("shots ok")

cfg["server_base"] = old_base
cfg["site_account"] = old_site
cfg["update_skip"] = old_skip
cfg.save()
print("restored")
