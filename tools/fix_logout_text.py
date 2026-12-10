import pathlib
p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\pages.py")
s = p.read_text("utf-8")
old = '''            ok = QMessageBox.question(self, "退出登录", "确定退出微软账号，切回离线模式吗？")
            if ok == QMessageBox.Yes:
                from core import auth
                auth.logout()
                self.append_log("[账号] 已退出微软账号")'''
new = '''            acc_now = cfg.get("account") or {}
            is_ext = (acc_now.get("type") or "").lower() == "authlib"
            ok = QMessageBox.question(
                self, "退出登录",
                "确定退出外置账号，切回离线模式吗？" if is_ext
                else "确定退出微软账号，切回离线模式吗？")
            if ok == QMessageBox.Yes:
                from core import auth
                auth.logout()
                self.append_log("[账号] 已退出外置账号" if is_ext else "[账号] 已退出微软账号")'''
assert s.count(old) == 1
p.write_text(s.replace(old, new), "utf-8")
print("ok")