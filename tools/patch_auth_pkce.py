"""给 auth.py 追加浏览器授权码（PKCE + 本地回环）登录方式。"""
from pathlib import Path

p = Path("core/auth.py")
s = p.read_text("utf-8")

if "def login_browser" in s:
    print("already patched")
    raise SystemExit

addition = '''

# ---------------------------------------------------------------- 浏览器授权码

_PAGE_OK = b"""<!doctype html><meta charset=utf-8><title>JiaMCL</title>
<style>body{font-family:'Microsoft YaHei UI',sans-serif;background:#F6F7F9;color:#1F2937;
display:flex;align-items:center;justify-content:center;height:100vh;margin:0}
.box{background:#fff;border:1px solid #E9EDF3;border-radius:14px;padding:36px 44px;text-align:center}
h1{font-size:18px;margin:0 0 8px}p{color:#8B95A3;font-size:13px;margin:0}</style>
<div class=box><h1>登录成功</h1><p>可以关闭这个页面，回到 JiaMCL 了。</p></div>"""

_PAGE_FAIL = b"""<!doctype html><meta charset=utf-8><title>JiaMCL</title>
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
        body = _PAGE_OK if ok else _PAGE_FAIL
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
'''

s = s.rstrip() + "\n" + addition
p.write_text(s, "utf-8")
print("appended login_browser")