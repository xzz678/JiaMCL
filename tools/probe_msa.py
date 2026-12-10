import json
import urllib.parse
import urllib.request

CANDIDATES = [
    "00000000402b5328",  # 老版 Microsoft 账号客户端（多数启动器沿用）
    "000000004C12AE6F",  # 旧 Live SDK 桌面客户端
]

EP = "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode"

for cid in CANDIDATES:
    data = urllib.parse.urlencode({
        "client_id": cid,
        "scope": "XboxLive.signin offline_access",
    }).encode()
    req = urllib.request.Request(EP, data=data, method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            j = json.load(r)
        print(cid, "OK", j.get("verification_uri"), j.get("user_code"), "interval", j.get("interval"))
    except Exception as e:
        body = ""
        if hasattr(e, "read"):
            try:
                body = e.read().decode()[:300]
            except Exception:
                pass
        print(cid, "FAIL", type(e).__name__, e, body)