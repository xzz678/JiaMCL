import pathlib

p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\loaders.py")
s = p.read_text("utf-8")

old = '''    target = Path(game_dir or cfg.game_dir)
    target.mkdir(parents=True, exist_ok=True)
    name = f"forge-{mc_version}-{version}"'''
new = '''    target = Path(game_dir or cfg.game_dir)
    target.mkdir(parents=True, exist_ok=True)
    _ensure_profiles(target)
    name = f"forge-{mc_version}-{version}"'''
print("forge hit", s.count(old))
s = s.replace(old, new)

old2 = '''    target = Path(game_dir or cfg.game_dir)
    target.mkdir(parents=True, exist_ok=True)
    name = f"neoforge-{version}"'''
new2 = '''    target = Path(game_dir or cfg.game_dir)
    target.mkdir(parents=True, exist_ok=True)
    _ensure_profiles(target)
    name = f"neoforge-{version}"'''
print("neo hit", s.count(old2))
s = s.replace(old2, new2)

helper = '''

def _ensure_profiles(target: Path) -> None:
    """安装器要求目录里存在 launcher_profiles.json，缺了就补空壳。"""
    import json as _json
    f = target / "launcher_profiles.json"
    if not f.exists():
        try:
            f.write_text(_json.dumps({"profiles": {}, "settings": {}, "version": 3}),
                         "utf-8")
        except Exception:
            pass
'''
if "_ensure_profiles(target: Path)" not in s:
    s = s.replace("\n\ndef _run_installer(", helper + "\n\ndef _run_installer(", 1)

p.write_text(s, "utf-8")
print("ok", "_ensure_profiles" in s)