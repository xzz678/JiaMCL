"""多账号：微软 / 第三方 / 离线统一管理，令牌加密保存。"""
import time

from .config import cfg
from . import secure


def _norm(acc: dict) -> dict:
    return {
        "type": acc.get("type") or ("msa" if acc.get("access_token") else "offline"),
        "name": acc.get("name") or "Player",
        "uuid": acc.get("uuid") or "",
        "access_token": secure.encrypt(acc.get("access_token", "")),
        "refresh_token": secure.encrypt(acc.get("refresh_token", "")),
        "expires_at": acc.get("expires_at") or 0,
        "xuid": acc.get("xuid") or "",
        "skin": acc.get("skin") or "",
        "server": acc.get("server") or "",
        "api_root": acc.get("api_root") or "",
        "client_token": secure.encrypt(acc.get("client_token", "")),
        "added": int(time.time()),
    }


def list_accounts() -> list:
    return list(cfg.get("accounts") or [])


def _plain(acc: dict) -> dict:
    out = dict(acc)
    out["access_token"] = secure.decrypt(acc.get("access_token", ""))
    out["refresh_token"] = secure.decrypt(acc.get("refresh_token", ""))
    out["client_token"] = secure.decrypt(acc.get("client_token", ""))
    return out


def add(acc: dict, activate: bool = True) -> dict:
    items = [a for a in list_accounts() if a.get("uuid") != acc.get("uuid")]
    item = _norm(acc)
    items.insert(0, item)
    cfg["accounts"] = items
    if activate:
        activate_account(acc.get("uuid", ""))
    else:
        cfg.save()
    return item


def activate_account(uuid: str) -> dict:
    for acc in list_accounts():
        if acc.get("uuid") == uuid:
            plain = _plain(acc)
            cfg["account"] = {k: plain.get(k) for k in
                              ("type", "name", "uuid", "access_token", "refresh_token",
                               "expires_at", "xuid", "skin", "server",
                               "api_root", "client_token")}
            cfg["username"] = plain.get("name") or cfg.get("username")
            cfg.save()
            return plain
    return {}


def remove(uuid: str) -> None:
    items = [a for a in list_accounts() if a.get("uuid") != uuid]
    cfg["accounts"] = items
    if (cfg.get("account") or {}).get("uuid") == uuid:
        cfg["account"] = {}
        if items:
            activate_account(items[0].get("uuid"))
        else:
            cfg.save()
            return
    cfg.save()


def current() -> dict:
    uuid = (cfg.get("account") or {}).get("uuid")
    for acc in list_accounts():
        if acc.get("uuid") == uuid:
            return _plain(acc)
    return _plain(cfg.get("account") or {}) if cfg.get("account") else {}


def is_expired(acc: dict, margin=120) -> bool:
    exp = int(acc.get("expires_at") or 0)
    return bool(exp) and exp - margin <= int(time.time())


def sync_from_config() -> None:
    """把 cfg["account"]（登录后写入）同步进账号列表。"""
    acc = cfg.get("account") or {}
    if acc.get("uuid") and acc.get("access_token"):
        if not any(a.get("uuid") == acc.get("uuid") for a in list_accounts()):
            items = list_accounts()
            items.insert(0, _norm(acc))
            cfg["accounts"] = items
            cfg.save()