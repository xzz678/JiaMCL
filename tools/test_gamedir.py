import os, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
os.chdir(HERE)
from core import gamedir

mc = pathlib.Path(os.environ["APPDATA"]) / ".minecraft"
info = gamedir.detect(mc)
print("ok:", info["ok"], "| kind:", info["kind"], "| versions:", len(info["versions"]))
for v in info["versions"][:5]:
    print("  ", v["id"], v["loader"])
print("bad dir:", gamedir.detect(HERE / "tools")["reason"])
print("sub version dir:", gamedir.detect(mc / "versions" / info["versions"][0]["id"])["path"] if info["versions"] else "-")