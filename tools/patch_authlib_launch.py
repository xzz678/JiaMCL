import pathlib

root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")


def patch(rel, pairs, marker=None):
    p = root / rel
    s = p.read_text("utf-8")
    if marker and marker in s:
        print("skip (already)", rel)
        return
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            raise SystemExit(f"{rel}: hit {n} for {old[:50]!r}")
        s = s.replace(old, new)
    p.write_text(s, "utf-8")
    print("patched", rel)


patch("core/launch.py", [
    ('''    account = cfg.get("account") or {}
    online = bool(account.get("access_token") and account.get("uuid"))''',
     '''    account = cfg.get("account") or {}
    acc_type = (account.get("type") or "").lower()
    is_authlib = acc_type == "authlib" and bool(account.get("access_token"))
    online = bool(account.get("access_token") and account.get("uuid"))'''),
    ('''        "user_type": "msa" if online else "legacy",''',
     '''        "user_type": "mojang" if is_authlib else ("msa" if online else "legacy"),'''),
    ('''    cmd.extend(jvm_args)
    if not has_cp:''',
     '''    cmd.extend(jvm_args)
    if is_authlib:
        # 外置登录：挂 authlib-injector，让游戏走皮肤站鉴权与皮肤
        from . import authlib
        for a in authlib.javaagent_args(account.get("api_root") or ""):
            cmd.insert(1, a)
    if not has_cp:'''),
    ('''    try:
        from . import auth
        if auth.is_logged_in():
            auth.ensure_valid()
    except Exception as e:  # noqa: BLE001
        log(f"[账号] 令牌续期失败，仍使用当前令牌：{e}")''',
     '''    try:
        account = cfg.get("account") or {}
        if (account.get("type") or "").lower() == "authlib" and account.get("access_token"):
            from . import authlib
            authlib.ensure_valid(account)
        else:
            from . import auth
            if auth.is_logged_in():
                auth.ensure_valid()
    except Exception as e:  # noqa: BLE001
        log(f"[账号] 令牌续期失败，仍使用当前令牌：{e}")'''),
], marker="is_authlib")

patch("core/skin.py", [
    ('''def _skin_url_from_profile(uuid: str) -> str:
    raw = _fetch(PROFILE_URL.format(uuid=uuid))''',
     '''def _skin_url_from_profile(uuid: str, api_root: str = "") -> str:
    url = PROFILE_URL.format(uuid=uuid)
    if api_root:
        url = api_root.rstrip("/") + "/sessionserver/session/minecraft/profile/" + uuid
    raw = _fetch(url)'''),
    ('''def ensure_head(uuid: str, name: str = "", skin_url: str = "", max_age_days=7) -> str:''',
     '''def ensure_head(uuid: str, name: str = "", skin_url: str = "", max_age_days=7,
                api_root: str = "") -> str:'''),
    ('''        official = _skin_url_from_profile(uuid.replace("-", ""))''',
     '''        official = _skin_url_from_profile(
            uuid.replace("-", "") if not api_root else uuid, api_root)'''),
], marker="api_root: str = \"\"")
print("ok")