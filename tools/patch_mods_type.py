import pathlib, re
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

m = root / "core/mods.py"
s = m.read_text("utf-8")

s = s.replace(
    '''def search(query: str, mc_version: str = "", loader: str = "", limit: int = 18,
           offset: int = 0, sort: str = "relevance") -> dict:
    facets = [["project_type:mod"]]''',
    '''def search(query: str, mc_version: str = "", loader: str = "", limit: int = 18,
           offset: int = 0, sort: str = "relevance", project_type: str = "mod") -> dict:
    facets = [[f"project_type:{project_type or 'mod'}"]]''')

s = s.replace('''    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"模组搜索失败：{e}")''',
              '''    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"搜索失败：{e}")''')

s = s.replace('''def install_mod(project_id: str, mc_version: str = "", loader: str = "",
                mods_dir=None, on_log=None) -> Path:
    log = on_log or (lambda *_: None)''',
              '''def install_mod(project_id: str, mc_version: str = "", loader: str = "",
                mods_dir=None, on_log=None, project_type: str = "mod") -> Path:
    log = on_log or (lambda *_: None)''')

s = s.replace('''    if mods_dir:
        mods_dir = Path(mods_dir)
    else:
        from .config import cfg
        mods_dir = Path(cfg.game_dir) / "mods"''',
              '''    if mods_dir:
        mods_dir = Path(mods_dir)
    else:
        from .config import cfg
        sub = {"mod": "mods", "resourcepack": "resourcepacks",
               "shader": "shaderpacks", "datapack": "datapacks"}.get(project_type, "mods")
        mods_dir = Path(cfg.game_dir) / sub''')

s = s.replace('raise RuntimeError("该模组没有匹配当前游戏版本 / 加载器的文件")',
              'raise RuntimeError("没有匹配当前游戏版本 / 加载器的文件")')

m.write_text(s, "utf-8")
print("mods ok:", "project_type: str = \"mod\"" in s)