import pathlib
p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\mods.py")
s = p.read_text("utf-8")

old = '''def install_mod(project_id: str, mc_version: str = "", loader: str = "",
                mods_dir=None, on_log=None) -> Path:
    log = on_log or (lambda *_: None)
    versions = project_versions(project_id, mc_version, loader)
    if not versions:
        raise RuntimeError("该模组没有匹配当前游戏版本 / 加载器的文件")'''
new = '''def install_mod(project_id: str, mc_version: str = "", loader: str = "",
                mods_dir=None, on_log=None, project_type: str = "mod",
                instance_dir=None) -> Path:
    """下载并安装到实例对应目录（mods / resourcepacks / shaderpacks / datapacks）。"""
    log = on_log or (lambda *_: None)
    versions = project_versions(project_id, mc_version, loader)
    if not versions:
        raise RuntimeError("没有匹配当前游戏版本的文件，换个版本或加载器再试")'''
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)

old2 = '''    if mods_dir:
        mods_dir = Path(mods_dir)
    else:
        from .config import cfg
        mods_dir = Path(cfg.game_dir) / "mods"'''
new2 = '''    sub = {"mod": "mods", "resourcepack": "resourcepacks",
           "shader": "shaderpacks", "datapack": "datapacks"}.get(project_type, "mods")
    if mods_dir:
        mods_dir = Path(mods_dir)
    else:
        base = None
        try:
            from . import instances
            inst = instances.current()
            if inst:
                base = instances.instance_dir(inst)
        except Exception:
            base = None
        if base is None:
            from .config import cfg
            base = Path(cfg.game_dir)
        mods_dir = Path(base) / sub'''
assert s.count(old2) == 1
s = s.replace(old2, new2)

p.write_text(s, "utf-8")
print("install_mod patched")