import os, sys, tempfile, zipfile, json, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
os.chdir(HERE)

from core import content, skins_lib, netplay

tmp = pathlib.Path(tempfile.mkdtemp())
content.game_dir = lambda: tmp
(tmp / "resourcepacks").mkdir(parents=True, exist_ok=True)

z = tmp / "demo.zip"
with zipfile.ZipFile(z, "w") as zf:
    zf.writestr("pack.mcmeta", json.dumps({"pack": {"pack_format": 46, "description": "x"}}))
    zf.writestr("pack.png", b"")

content.install("resourcepacks", str(z))
items = content.list_items("resourcepacks")
print("after install:", [(i["name"], i["enabled"], i["format"], i["compatible"]) for i in items])

path = items[0]["path"]
np = content.set_enabled("resourcepacks", path, False)
print("disabled name:", os.path.basename(np))
items = content.list_items("resourcepacks")
print("after toggle:", [(i["name"], i["enabled"]) for i in items])

np = content.set_enabled("resourcepacks", items[0]["path"], True)
print("re-enabled:", os.path.basename(np))
content.remove("resourcepacks", np)
print("after remove count:", len(content.list_items("resourcepacks")))

print("expected format 1.21.4 ->", content.expected_format("1.21.4"),
      "| 26.2 ->", content.expected_format("26.2"))
print("shader support:", content.shader_support())

# 截图目录
print("shots:", len(skins_lib.list_shots()))
print("netplay:", netplay.status()["ip"], "room=", netplay.lan_room())
print("skins:", len(skins_lib.list_skins()))