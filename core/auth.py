"""微软正版登录：设备码流程 + Xbox Live 令牌链。

流程：
    设备码(device code) -> 微软 token -> Xbox Live token -> XSTS token
    -> Minecraft access token -> 玩家档案(name / uuid)

需要用户自备一个 Azure 应用（客户端 ID），因为微软不提供通用公共客户端。
"""
import base64
import hashlib
import http.server
import json
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from .config import cfg

AUTHORITY = "https://login.microsoftonline.com/consumers/oauth2/v2.0"
# live.com 的公共客户端：不需要自己注册 Azure 应用即可走设备码登录
PUBLIC_CID = "00000000402b5328"
LIVE_DEVICE = "https://login.live.com/oauth20_connect.srf"
LIVE_TOKEN = "https://login.live.com/oauth20_token.srf"
SCOPE = "XboxLive.signin offline_access"
XBL_URL = "https://user.auth.xboxlive.com/user/authenticate"
XSTS_URL = "https://xsts.auth.xboxlive.com/xsts/authorize"
MC_LOGIN_URL = "https://api.minecraftservices.com/authentication/login_with_xbox"
MC_PROFILE_URL = "https://api.minecraftservices.com/minecraft/profile"
MC_ENTITLEMENTS = "https://api.minecraftservices.com/entitlements/mcstore"
UA = "JiaMCL/1.2 (Minecraft launcher)"

XSTS_HINTS = {
    "2148916233": "这个微软账号还没有 Xbox 档案，请先在 xbox.com 登录并创建档案。",
    "2148916235": "当前地区不支持 Xbox Live，请更换网络环境。",
    "2148916236": "该账号需要进行成人身份验证。",
    "2148916237": "该账号需要进行成人身份验证。",
    "2148916238": "这是未成年账号，需要由家长加入 Microsoft 家庭组后才能登录。",
    "2148916227": "该账号已被 Xbox Live 封禁。",
}

AAD_HINTS = {
    "AADSTS700016": "客户端 ID 无效：找不到这个应用。请确认复制的是「应用程序(客户端) ID」，"
                    "且账户类型选的是「仅个人 Microsoft 账户」。",
    "AADSTS7000218": "该应用没有开启「允许公共客户端流」。请到 Azure 门户 → 身份验证 → "
                     "允许公共客户端流，选择「是」后重试。",
    "AADSTS65001": "授权未完成，请重新登录并同意授权。",
    "AADSTS70011": "应用没有配置 XboxLive.signin 权限，请在 Azure 门户的 API 权限里添加。",
    "AADSTS50020": "这个账号不属于个人 Microsoft 账户目录，请换个人账号。",
}


def friendly_error(text: str) -> str:
    for code, hint in AAD_HINTS.items():
        if code in text:
            return hint
    return text


class AuthError(Exception):
    pass


def client_id() -> str:
    """用户自备的 Azure 应用 ID；没有就用内置公共客户端。"""
    return str(cfg.get("ms_client_id") or "").strip() or PUBLIC_CID


def using_public_client() -> bool:
    return not str(cfg.get("ms_client_id") or "").strip()


def set_client_id(value: str) -> None:
    cfg["ms_client_id"] = (value or "").strip()
    cfg.save()


def _request(url, payload, headers=None, form=False, method=None):
    if form:
        body = urllib.parse.urlencode(payload).encode()
        ctype = "application/x-www-form-urlencoded"
    else:
        body = json.dumps(payload).encode()
        ctype = "application/json"
    h = {"Content-Type": ctype, "Accept": "application/json",
         "User-Agent": UA, "Accept-Language": "zh-CN"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=body, headers=h, method=method or "POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            data = json.loads(raw)
        except Exception:
            data = {}
        err = data.get("error") or ""
        if err in ("authorization_pending", "slow_down"):
            raise AuthError(err) from None
        desc = data.get("error_description") or raw[:400]
        xerr = str(data.get("XErr") or "")
        if xerr and xerr in XSTS_HINTS:
            raise AuthError(XSTS_HINTS[xerr]) from None
        if xerr:
            raise AuthError(f"Xbox 授权失败（XErr {xerr}）：{desc.splitlines()[0][:160]}") from None
        raise AuthError(friendly_error(desc) if desc else f"HTTP {e.code}") from None
    except urllib.error.URLError as e:
        raise AuthError(f"网络连接失败：{e.reason}") from None
    try:
        return json.loads(raw)
    except Exception:
        return {}


def _get(url, token):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}", "Accept": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise AuthError("这个账号还没有购买 Minecraft（找不到游戏档案）。") from None
        body = e.read().decode("utf-8", "replace")[:300]
        raise AuthError(f"请求失败（HTTP {e.code}）：{body}") from None
    except urllib.error.URLError as e:
        raise AuthError(f"网络连接失败：{e.reason}") from None


# ---------------------------------------------------------------- 设备码

def start_device_flow(cid: str = "") -> dict:
    cid = cid or client_id()
    if using_public_client():
        data = _request(LIVE_DEVICE, {
            "client_id": cid,
            "scope": SCOPE,
            "response_type": "device_code",
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        }, form=True)
    else:
        data = _request(f"{AUTHORITY}/devicecode",
                        {"client_id": cid, "scope": SCOPE}, form=True)
    if "device_code" not in data:
        raise AuthError("获取设备码失败：" + str(data.get("error_description") or data)[:300])
    return data


def poll_device_token(device_code, interval=5, expires_in=900,
                      should_stop=None, on_status=None):
    cid = client_id()
    deadline = time.time() + max(60, int(expires_in))
    wait = max(2, int(interval))
    # 首次先等一个间隔，避免立刻拿到 authorization_pending
    time.sleep(wait)
    while time.time() < deadline:
        if should_stop and should_stop():
            raise AuthError("已取消登录")
        try:
            url = LIVE_TOKEN if using_public_client() else f"{AUTHORITY}/token"
            data = _request(url, {
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                "client_id": cid,
                "device_code": device_code,
            }, form=True)
            if data.get("access_token"):
                return data
        except AuthError as e:
            code = str(e)
            if code == "slow_down":
                wait += 5
            elif code != "authorization_pending":
                if "expired" in code.lower():
                    raise AuthError("设备码已过期，请重新登录") from None
                raise
        left = int(deadline - time.time())
        if on_status:
            on_status(f"等待网页确认…（还剩 {left // 60}:{left % 60:02d}）")
        time.sleep(wait)
    raise AuthError("等待超时，请重新登录")


def refresh_tokens(refresh_token: str) -> dict:
    cid = client_id()
    if not cid or not refresh_token:
        raise AuthError("缺少刷新令牌")
    url = LIVE_TOKEN if using_public_client() else f"{AUTHORITY}/token"
    return _request(url, {
        "grant_type": "refresh_token",
        "client_id": cid,
        "refresh_token": refresh_token,
        "scope": SCOPE,
    }, form=True)


# ---------------------------------------------------------------- Xbox 链

def xbox_live(ms_token: str) -> tuple:
    data = _request(XBL_URL, {
        "Properties": {"AuthMethod": "RPS", "SiteName": "user.auth.xboxlive.com",
                       "RpsTicket": f"d={ms_token}"},
        "RelyingParty": "http://auth.xboxlive.com",
        "TokenType": "JWT",
    })
    token = data.get("Token")
    claims = (data.get("DisplayClaims") or {}).get("xui") or [{}]
    uhs = claims[0].get("uhs", "")
    if not token or not uhs:
        raise AuthError("Xbox Live 授权失败")
    return token, uhs


def xsts(xbl_token: str) -> tuple:
    data = _request(XSTS_URL, {
        "Properties": {"SandboxId": "RETAIL", "UserTokens": [xbl_token]},
        "RelyingParty": "rp://api.minecraftservices.com/",
        "TokenType": "JWT",
    })
    token = data.get("Token")
    claims = (data.get("DisplayClaims") or {}).get("xui") or [{}]
    uhs = claims[0].get("uhs", "")
    xuid = claims[0].get("xid", "")
    if not token:
        raise AuthError("XSTS 授权失败")
    return token, uhs, xuid


def minecraft_token(uhs: str, xsts_token: str) -> dict:
    data = _request(MC_LOGIN_URL, {"identityToken": f"XBL3.0 x={uhs};{xsts_token}"})
    if not data.get("access_token"):
        raise AuthError("Minecraft 授权失败")
    return data


def profile(access_token: str) -> dict:
    return _get(MC_PROFILE_URL, access_token)


def owns_game(access_token: str) -> bool:
    try:
        data = _get(MC_ENTITLEMENTS, access_token)
        return bool(data.get("items"))
    except AuthError:
        return False


# ---------------------------------------------------------------- 一站登录

def login(on_code=None, on_status=None, should_stop=None) -> dict:
    """完整登录。on_code(device_info) 用于把验证码展示给用户。"""
    flow = start_device_flow()
    if on_code:
        on_code(flow)
    tok = poll_device_token(flow["device_code"],
                            interval=flow.get("interval", 5),
                            expires_in=flow.get("expires_in", 900),
                            should_stop=should_stop, on_status=on_status)
    return complete_login(tok)


def complete_login(tok: dict) -> dict:
    """把微软 token 换成 Minecraft 账号并写入配置。"""
    ms_token = tok.get("access_token")
    if not ms_token:
        raise AuthError("微软授权失败")
    xbl_token, _uhs = xbox_live(ms_token)
    xsts_token, uhs, xuid = xsts(xbl_token)
    mc = minecraft_token(uhs, xsts_token)
    access = mc.get("access_token")
    if not access:
        raise AuthError("Minecraft 授权失败")
    prof = profile(access)
    if not prof.get("id"):
        raise AuthError("找不到 Minecraft 档案，请确认账号已购买游戏")
    account = {
        "type": "msa",
        "name": prof.get("name") or "Player",
        "uuid": prof.get("id"),
        "access_token": access,
        "refresh_token": tok.get("refresh_token", ""),
        "expires_at": int(time.time()) + int(mc.get("expires_in") or 86400),
        "xuid": xuid or "",
        "skin": prof.get("skins", [{}])[0].get("url", "") if prof.get("skins") else "",
    }
    cfg["account"] = account
    cfg["username"] = account["name"]
    cfg.save()
    return account


def refresh_account() -> dict:
    """用刷新令牌续期，成功返回新账号信息。"""
    acc = cfg.get("account") or {}
    rt = acc.get("refresh_token")
    if not rt:
        raise AuthError("没有可用的刷新令牌，请重新登录")
    tok = refresh_tokens(rt)
    new = complete_login(tok)
    # 微软有时不返回新的 refresh_token，沿用旧的
    if not tok.get("refresh_token") and rt:
        new["refresh_token"] = rt
        cfg["account"] = new
        cfg.save()
    return new


def ensure_valid() -> dict:
    """启动前调用：token 快过期就续期。失败不抛错，回退到现有 token。"""
    acc = cfg.get("account") or {}
    if not acc.get("access_token"):
        raise AuthError("未登录微软账号")
    if int(acc.get("expires_at") or 0) - 300 > time.time():
        return acc
    try:
        return refresh_account()
    except Exception:
        return acc


def current_account() -> dict:
    return cfg.get("account") or {}


def logout():
    cfg["account"] = {}
    cfg.save()


def is_logged_in() -> bool:
    acc = cfg.get("account") or {}
    return bool(acc.get("access_token") and acc.get("uuid"))


# ---------------------------------------------------------------- 浏览器授权码

_PAGE_OK = """<!doctype html><meta charset=utf-8><title>JiaMCL</title>
<style>body{font-family:'Microsoft YaHei UI',sans-serif;background:#F6F7F9;color:#1F2937;
display:flex;align-items:center;justify-content:center;height:100vh;margin:0}
.box{background:#fff;border:1px solid #E9EDF3;border-radius:14px;padding:36px 44px;text-align:center}
h1{font-size:18px;margin:0 0 8px}p{color:#8B95A3;font-size:13px;margin:0}</style>
<div class=box><h1>登录成功</h1><p>可以关闭这个页面，回到 JiaMCL 了。</p></div>"""

_PAGE_FAIL = """<!doctype html><meta charset=utf-8><title>JiaMCL</title>
<style>body{font-family:'Microsoft YaHei UI',sans-serif;background:#F6F7F9;color:#1F2937;
display:flex;align-items:center;justify-content:center;height:100vh;margin:0}
.box{background:#fff;border:1px solid #E9EDF3;border-radius:14px;padding:36px 44px;text-align:center}
h1{font-size:18px;margin:0 0 8px}p{color:#8B95A3;font-size:13px;margin:0}</style>
<div class=box><h1>登录没有完成</h1><p>可以关闭这个页面，回到 JiaMCL 重试。</p></div>"""


def _pkce_pair():
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


class _CallbackHandler(http.server.BaseHTTPRequestHandler):
    result = {}
    done = None

    def do_GET(self):  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if not parsed.path.startswith("/callback"):
            self.send_response(404)
            self.end_headers()
            return
        qs = urllib.parse.parse_qs(parsed.query)
        ok = "code" in qs
        _CallbackHandler.result = {
            "code": (qs.get("code") or [""])[0],
            "state": (qs.get("state") or [""])[0],
            "error": (qs.get("error_description") or qs.get("error") or [""])[0],
        }
        body = (_PAGE_OK if ok else _PAGE_FAIL).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        if _CallbackHandler.done is not None:
            _CallbackHandler.done.set()

    def log_message(self, *args):  # 静音
        pass


def login_browser(on_status=None, should_stop=None, timeout: int = 300,
                  open_browser=None) -> dict:
    """打开系统浏览器完成授权，回调到 127.0.0.1 自动收尾。"""
    cid = client_id()
    if not cid:
        raise AuthError("还没有填写微软客户端 ID")
    status = on_status or (lambda *_: None)

    verifier, challenge = _pkce_pair()
    state = secrets.token_urlsafe(16)
    srv = http.server.HTTPServer(("127.0.0.1", 0), _CallbackHandler)
    port = srv.server_address[1]
    redirect = f"http://localhost:{port}/callback"

    params = {
        "client_id": cid,
        "response_type": "code",
        "redirect_uri": redirect,
        "response_mode": "query",
        "scope": SCOPE,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
        "prompt": "select_account",
    }
    url = f"{AUTHORITY}/authorize?" + urllib.parse.urlencode(params)

    _CallbackHandler.result = {}
    _CallbackHandler.done = threading.Event()
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    if open_browser:
        open_browser(url)
    status("已在浏览器打开登录页面，完成登录后会自动继续…")

    deadline = time.time() + timeout
    while time.time() < deadline:
        if should_stop and should_stop():
            srv.shutdown()
            raise AuthError("已取消登录")
        if _CallbackHandler.done.wait(0.4):
            break
    else:
        srv.shutdown()
        raise AuthError("等待授权超时，请重试")

    srv.shutdown()
    res = dict(_CallbackHandler.result)
    if res.get("error"):
        raise AuthError(friendly_error(res["error"]))
    if res.get("state") and res["state"] != state:
        raise AuthError("回调校验失败（state 不匹配），请重试")
    if not res.get("code"):
        raise AuthError("没有拿到授权码，请重试")

    status("正在换取 Minecraft 令牌…")
    tok = _request(f"{AUTHORITY}/token", {
        "grant_type": "authorization_code",
        "client_id": cid,
        "code": res["code"],
        "redirect_uri": redirect,
        "code_verifier": verifier,
        "scope": SCOPE,
    }, form=True)
    return complete_login(tok)
