import io

p = "ui/pages.py"
s = io.open(p, encoding="utf-8").read()
old = '''        for text, icon, page in (("下载新版本", "download", 2),
                                 ("浏览模组", "mods", 3),
                                 ("管理 Java", "java", 6)):'''
new = '''        for text, icon, page in (("下载新版本", "download", 2),
                                 ("浏览模组", "mods", 3),
                                 ("QQ 音乐", "music", 4),
                                 ("管理 Java", "java", 7)):'''
assert s.count(old) == 1, "quick entry anchor"
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("pages quick entry ok")
