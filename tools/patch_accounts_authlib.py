import pathlib
import re

root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
p = root / "core/accounts.py"
s = p.read_text("utf-8")

if "api_root" not in s:
    s = s.replace('''        "server": acc.get("server") or "",''',
                  '''        "server": acc.get("server") or "",
        "api_root": acc.get("api_root") or "",
        "client_token": secure.encrypt(acc.get("client_token", "")),''', 1)
    s = s.replace('''    out["refresh_token"] = secure.decrypt(acc.get("refresh_token", ""))''',
                  '''    out["refresh_token"] = secure.decrypt(acc.get("refresh_token", ""))
    out["client_token"] = secure.decrypt(acc.get("client_token", ""))''', 1)
    s = s.replace('''"expires_at", "xuid", "skin", "server")}''',
                  '''"expires_at", "xuid", "skin", "server",
                               "api_root", "client_token")}''', 1)
p.write_text(s, "utf-8")
print("accounts api_root:", s.count("api_root"), "client_token:", s.count("client_token"))