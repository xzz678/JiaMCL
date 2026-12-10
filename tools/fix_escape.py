from pathlib import Path

p = Path(__file__).resolve().parent.parent / "ui" / "pages_extra.py"
t = p.read_text("utf-8")
bad = '"' + chr(92) + '.minecraft 文件夹（要含 versions 目录）。")'
good = '".minecraft 文件夹（要含 versions 目录）。")'
print("found", t.count(bad))
t = t.replace(bad, good)
p.write_text(t, "utf-8")
print([l for l in t.split("\n") if "minecraft 文件夹" in l])
