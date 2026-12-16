"""多实例：每个实例独立游戏目录、mods、saves、配置与图标备注。"""
import json
import shutil
import time
import uuid
from pathlib import Path

from .config import DATA_DIR, cfg, DEFAULT_GAME_DIR

INST_ROOT = DATA_DIR / "instances"
INDEX = INST_ROOT / "instances.json"


def root_dir() -> Path:
    """实例根目录：放在所选启动文件夹下（PCL 式独立实例，不埋在 AppData）。"""
    return Path(cfg.get("game_dir") or DEFAULT_GAME_DIR) / "instances"
SUBDIRS = ("mods", "resourcepacks", "shaderpacks", "saves", "config", "datapacks",
           "crash-reports", "logs", "screenshots")


def _blank() -> dict:
    return {"instances": [], "current": ""}


def load() -> dict:
    INST_ROOT.mkdir(parents=True, exist_ok=True)
    if not INDEX.exists():
        data = _blank()
        data["instances"].append(_default_instance())
        data["current"] = data["instances"][0]["id"]
        save(data)
        return data
    try:
        data = json.loads(INDEX.read_text("utf-8"))
    except Exception:
        data = _blank()
    data.setdefault("instances", [])
    if not data["instances"]:
        data["instances"].append(_default_instance())
        data["current"] = data["instances"][0]["id"]
    return data


def _default_instance() -> dict:
    return {"id": "default", "name": "默认实例", "version": cfg.get("last_version") or "",
            "loader": "", "loader_version": "", "dir": str(cfg.game_dir), "icon": "",
            "note": "全局 .minecraft 目录", "created": int(time.time()), "builtin": True}


def save(data: dict) -> None:
    INST_ROOT.mkdir(parents=True, exist_ok=True)
    INDEX.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")


def list_all() -> list:
    return load()["instances"]


def get(iid: str) -> dict:
    for it in list_all():
        if it["id"] == iid:
            return it
    return {}


def current() -> dict:
    data = load()
    it = get(data.get("current") or "")
    if it:
        return it
    insts = data["instances"]
    return insts[0] if insts else {}


def set_current(iid: str) -> dict:
    data = load()
    if any(i["id"] == iid for i in data["instances"]):
        data["current"] = iid
        save(data)
    return current()


def instance_dir(inst: dict) -> Path:
    d = inst.get("dir") or str(INST_ROOT / inst.get("id", "x"))
    return Path(d)


def ensure_layout(path: Path) -> None:
    for sub in SUBDIRS:
        try:
            (path / sub).mkdir(parents=True, exist_ok=True)
        except Exception:
            pass


def create(name: str, version: str = "", loader: str = "", icon: str = "",
           note: str = "", base_dir: str = "") -> dict:
    iid = "i" + uuid.uuid4().hex[:8]
    d = Path(base_dir) if base_dir else root_dir() / iid
    ensure_layout(d)
    inst = {"id": iid, "name": name or "新实例", "version": version, "loader": loader,
            "loader_version": "", "dir": str(d), "icon": icon, "note": note,
            "created": int(time.time())}
    data = load()
    data["instances"].append(inst)
    data["current"] = iid
    save(data)
    return inst


def update(iid: str, **kw) -> dict:
    data = load()
    for it in data["instances"]:
        if it["id"] == iid:
            it.update({k: v for k, v in kw.items() if k != "id"})
            save(data)
            return it
    return {}


def duplicate(iid: str, new_name: str = "") -> dict:
    src = get(iid)
    if not src:
        raise RuntimeError("实例不存在")
    new = create(new_name or (src["name"] + " 副本"), src.get("version", ""),
                 src.get("loader", ""), src.get("icon", ""), src.get("note", ""))
    src_dir, dst_dir = instance_dir(src), instance_dir(new)
    try:
        for item in src_dir.iterdir():
            if item.name == "libraries" or item.name == "versions":
                continue
            target = dst_dir / item.name
            if target.exists():
                continue
            if item.is_dir():
                shutil.copytree(item, target, dirs_exist_ok=True)
            else:
                shutil.copy2(item, target)
    except Exception:
        pass
    return new


def delete(iid: str, remove_files: bool = True) -> None:
    data = load()
    target = next((i for i in data["instances"] if i["id"] == iid), {})
    data["instances"] = [i for i in data["instances"] if i["id"] != iid]
    if data.get("current") == iid:
        data["current"] = data["instances"][0]["id"] if data["instances"] else ""
    save(data)
    if remove_files and iid != "default" and target:
        d = Path(target.get("dir") or (root_dir() / iid))
        try:
            if d.exists() and str(d).startswith(str(root_dir())):
                shutil.rmtree(d, ignore_errors=True)
        except Exception:
            pass


def sync_config() -> None:
    """把当前实例的版本号写回配置，供启动流程使用。"""
    inst = current()
    if inst and inst.get("version"):
        cfg["last_version"] = inst["version"]