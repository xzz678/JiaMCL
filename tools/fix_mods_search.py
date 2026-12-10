import pathlib
p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\mods.py")
s = p.read_text("utf-8")
old = '''def search(query: str, mc_version: str = "", loader: str = "", limit: int = 18,
           offset: int = 0, sort: str = "relevance") -> dict:
    facets = [["project_type:mod"]]'''
new = '''def search(query: str, mc_version: str = "", loader: str = "", limit: int = 18,
           offset: int = 0, sort: str = "relevance", project_type: str = "mod") -> dict:
    pt = project_type or "mod"
    facets = [[f"project_type:{pt}"]]'''
print("hit", s.count(old))
s = s.replace(old, new)

# 光影/资源包的 loader facet 不支持 categories:fabric 这类，避免误过滤
s = s.replace('''    if loader:
        facets.append([f"categories:{loader}"])''',
              '''    if loader and pt == "mod":
        facets.append([f"categories:{loader}"])''')
p.write_text(s, "utf-8")
print("ok")