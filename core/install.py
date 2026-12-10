"""版本安装流水线：客户端 jar、libraries、natives、assets、日志配置、Java 保障。"""
import json
import os
import re
import shutil
import zipfile
from pathlib import Path

from . import java as java_mod
from . import meta, net
from .config import cfg

VERSION_MANIFEST_ASSET = "https://resources.download.minecraft.net/{h2}/{h}"


class Stage:
    """把局部进度映射到整体进度区间。"""

    def __init__(self, cb, base, span):
        self.cb = cb
        self.base = base
        self.span = span

    def __call__(self, pct, text=""):
        if self.cb:
            try:
                self.cb(max(0.0, min(1.0, self.base + self.span * pct)), text)
            except Exception:
                pass


def version_dir(version_id: str) -> Path:
    return Path(cfg.game_dir) / "versions" / version_id


def is_installed(version_id: str) -> bool:
    d = version_dir(version_id)
    return (d / f"{version_id}.json").exists() and (d / f"{version_id}.jar").exists()


def _extract_natives(natives, natives_dir: Path, on_log=None):
    if natives_dir.exists():
        shutil.rmtree(natives_dir, ignore_errors=True)
    natives_dir.mkdir(parents=True, exist_ok=True)
    libs_root = Path(cfg.game_dir) / "libraries"
    count = 0
    for nat in natives:
        jar = libs_root / nat["path"]
        if not jar.exists():
            continue
        try:
            with zipfile.ZipFile(jar) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    name = info.filename
                    if name.startswith("META-INF/"):
                        continue
                    if "/" in name or "\\" in name:
                        # 少数包把 dll 放在子目录，仍按文件名落到根目录
                        name = name.replace("\\", "/").split("/")[-1]
                    if not name.lower().endswith((".dll", ".so", ".dylib", ".jnilib")):
                        continue
                    with zf.open(info) as src, open(natives_dir / name, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    count += 1
        except Exception as e:  # noqa: BLE001
            if on_log:
                on_log(f"解压 native 失败 {jar.name}: {e}")
    if on_log:
        on_log(f"已释放 {count} 个本地库文件")


def _install_assets(vj, gd: Path, stage, on_log=None, use_mirror=True):
    idx = vj.get("assetIndex") or {}
    idx_id = idx.get("id") or vj.get("assets") or "legacy"
    indexes_dir = gd / "assets" / "indexes"
    indexes_dir.mkdir(parents=True, exist_ok=True)
    index_file = indexes_dir / f"{idx_id}.json"
    if not index_file.exists():
        if not idx.get("url"):
            if on_log:
                on_log("该版本没有资源索引，跳过")
            return
        net.download_file(idx["url"], index_file, idx.get("size"),
                          use_mirror=use_mirror, sha1=idx.get("sha1"))

    try:
        index = json.loads(index_file.read_text("utf-8"))
    except Exception:
        raise RuntimeError("资源索引文件损坏，请重试")

    objects = index.get("objects") or {}
    objects_dir = gd / "assets" / "objects"
    tasks = []
    for name, obj in objects.items():
        h = obj["hash"]
        dest = objects_dir / h[:2] / h
        if dest.exists() and dest.stat().st_size == obj.get("size", -1):
            continue
        tasks.append({
            "url": VERSION_MANIFEST_ASSET.format(h2=h[:2], h=h),
            "path": str(dest),
            "size": obj.get("size"),
            "sha1": h,
        })
    if tasks and on_log:
        on_log(f"需要下载 {len(tasks)} 个资源文件")
    if tasks:
        net.download_many(tasks, on_progress=stage, on_log=on_log,
                          use_mirror=use_mirror, workers=24)

    if index.get("virtual"):
        virtual = gd / "assets" / "virtual" / idx_id
        for name, obj in objects.items():
            dest = virtual / name
            if dest.exists():
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            src = objects_dir / obj["hash"][:2] / obj["hash"]
            if src.exists():
                shutil.copyfile(src, dest)
        if on_log:
            on_log("已建立虚拟资源目录")


def install_version(version_id: str, on_progress=None, on_log=None,
                    use_mirror: bool = True, ensure_java: bool = True,
                    vj: dict = None) -> dict:
    gd = Path(cfg.game_dir)
    log = on_log or (lambda *_: None)
    prog = on_progress or (lambda *_: None)

    stage = Stage(prog, 0.0, 0.04)
    stage(0, "读取版本信息")
    log(f"正在准备 {version_id} …")
    if vj is None:
        vj = meta.load_full_version(version_id, use_mirror=use_mirror)
    else:
        vj = meta.full_from_json(dict(vj), use_mirror=use_mirror, root_id=version_id)

    vdir = version_dir(version_id)
    vdir.mkdir(parents=True, exist_ok=True)
    (vdir / f"{version_id}.json").write_text(
        json.dumps(vj, ensure_ascii=False), "utf-8"
    )

    # 客户端 jar
    downloads = vj.get("downloads") or {}
    client = downloads.get("client") or {}
    jar_path = vdir / f"{version_id}.jar"
    if not (jar_path.exists() and jar_path.stat().st_size > 0):
        stage = Stage(prog, 0.04, 0.08)
        stage(0, "下载客户端")
        if not client.get("url"):
            raise RuntimeError("该版本缺少客户端下载信息")
        net.download_file(client["url"], jar_path, client.get("size"),
                          use_mirror=use_mirror, sha1=client.get("sha1"))
    log("客户端核心已就绪")

    # libraries
    stage = Stage(prog, 0.12, 0.28)
    stage(0, "解析依赖库")
    artifacts, natives = meta.libraries_for(vj)
    lib_root = gd / "libraries"
    tasks = []
    for art in artifacts:
        dest = lib_root / art["path"]
        if dest.exists() and (not art.get("size") or dest.stat().st_size == art["size"]):
            continue
        tasks.append({"url": art["url"], "path": str(dest), "size": art.get("size"),
                      "sha1": art.get("sha1")})
    for nat in natives:
        dest = lib_root / nat["path"]
        if dest.exists() and dest.stat().st_size > 0:
            continue
        tasks.append({"url": nat["url"], "path": str(dest), "size": nat.get("size"),
                      "sha1": nat.get("sha1")})
    log(f"依赖库：{len(tasks)} 个待下载 / 共 {len(artifacts) + len(natives)} 个")
    if tasks:
        net.download_many(tasks, on_progress=stage, on_log=log,
                          use_mirror=use_mirror, workers=16)
    else:
        stage(1.0, "依赖库完整")

    # natives
    stage = Stage(prog, 0.40, 0.05)
    stage(0.2, "释放本地库")
    _extract_natives(natives, vdir / "natives", log)

    # assets
    stage = Stage(prog, 0.45, 0.42)
    stage(0, "同步资源文件")
    log("正在同步游戏资源（首次安装可能需要几分钟）…")
    _install_assets(vj, gd, stage, log, use_mirror)

    # 日志配置
    stage = Stage(prog, 0.87, 0.02)
    logging_cfg = (vj.get("logging") or {}).get("client") or {}
    if logging_cfg:
        fileinfo = logging_cfg.get("file") or {}
        if fileinfo.get("url"):
            dest = gd / "assets" / "log_configs" / (fileinfo.get("id") or "client.xml")
            if not dest.exists():
                net.download_file(fileinfo["url"], dest, fileinfo.get("size"),
                                  use_mirror=use_mirror)

    # Java
    java_exe = ""
    if ensure_java:
        stage = Stage(prog, 0.89, 0.11)
        major = (vj.get("javaVersion") or {}).get("majorVersion") or 8
        stage(0, f"检查 Java {major}")
        log(f"该版本需要 Java {major}")
        java_exe = java_mod.find_java(major, cfg.get("java_path", ""))
        if java_exe:
            log(f"使用已有 Java：{java_exe}")
        else:
            log(f"未找到 Java {major}，开始自动下载…")
            java_exe = java_mod.download_java(
                major, on_progress=lambda p, t: stage(p, f"下载 Java {major} {t}"), on_log=log
            )
            cfg["java_path"] = java_exe
            cfg.save()

    stage(1.0, "安装完成")
    log(f"✔ {version_id} 安装完成")
    return {"id": version_id, "dir": str(vdir), "java": java_exe, "version": vj}


def installed_versions() -> list:
    root = Path(cfg.game_dir) / "versions"
    out = []
    if not root.exists():
        return out
    for d in root.iterdir():
        if not d.is_dir():
            continue
        jf = d / f"{d.name}.json"
        if jf.exists():
            try:
                data = json.loads(jf.read_text("utf-8"))
            except Exception:
                data = {}
            out.append({"id": d.name, "type": data.get("type", "release"),
                        "mtime": jf.stat().st_mtime})
    out.sort(key=lambda x: x.get("mtime", 0), reverse=True)
    return out