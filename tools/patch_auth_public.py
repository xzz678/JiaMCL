"""把微软登录改为默认使用 live.com 公共客户端（免 Azure 注册），自备 ID 时仍走 AAD。"""
from pathlib import Path

p = Path("core/auth.py")
s = p.read_text("utf-8")

if "LIVE_DEVICE" in s:
    print("already patched")
    raise SystemExit

def rep(old, new, count=1):
    global s
    if old not in s:
        print("MISS:", old[:60])
        return
    s = s.replace(old, new, count)

rep('''AUTHORITY = "https://login.microsoftonline.com/consumers/oauth2/v2.0"
SCOPE = "XboxLive.signin offline_access"''',
'''AUTHORITY = "https://login.microsoftonline.com/consumers/oauth2/v2.0"
# live.com 的公共客户端：不需要自己注册 Azure 应用即可走设备码登录
PUBLIC_CID = "00000000402b5328"
LIVE_DEVICE = "https://login.live.com/oauth20_connect.srf"
LIVE_TOKEN = "https://login.live.com/oauth20_token.srf"
SCOPE = "XboxLive.signin offline_access"''')

rep('''def client_id() -> str:
    return str(cfg.get("ms_client_id") or "").strip()''',
'''def client_id() -> str:
    """用户自备的 Azure 应用 ID；没有就用内置公共客户端。"""
    return str(cfg.get("ms_client_id") or "").strip() or PUBLIC_CID


def using_public_client() -> bool:
    return not str(cfg.get("ms_client_id") or "").strip()''')

rep('''    cid = cid or client_id()
    if not cid:
        raise AuthError("还没有填写微软客户端 ID")
    data = _request(f"{AUTHORITY}/devicecode",
                    {"client_id": cid, "scope": SCOPE}, form=True)''',
'''    cid = cid or client_id()
    if using_public_client():
        data = _request(LIVE_DEVICE, {
            "client_id": cid,
            "scope": SCOPE,
            "response_type": "device_code",
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        }, form=True)
    else:
        data = _request(f"{AUTHORITY}/devicecode",
                        {"client_id": cid, "scope": SCOPE}, form=True)''')

rep('''            data = _request(f"{AUTHORITY}/token", {
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                "client_id": cid,
                "device_code": device_code,
            }, form=True)''',
'''            url = LIVE_TOKEN if using_public_client() else f"{AUTHORITY}/token"
            data = _request(url, {
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                "client_id": cid,
                "device_code": device_code,
            }, form=True)''')

rep('''    return _request(f"{AUTHORITY}/token", {
        "grant_type": "refresh_token",
        "client_id": cid,
        "refresh_token": refresh_token,
        "scope": SCOPE,
    }, form=True)''',
'''    url = LIVE_TOKEN if using_public_client() else f"{AUTHORITY}/token"
    return _request(url, {
        "grant_type": "refresh_token",
        "client_id": cid,
        "refresh_token": refresh_token,
        "scope": SCOPE,
    }, form=True)''')

p.write_text(s, "utf-8")
print("patched live.com public client")