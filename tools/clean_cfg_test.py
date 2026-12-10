import io
import json
import os

p = os.path.join(os.environ["APPDATA"], "JiaMCL", "config.json")
d = json.loads(io.open(p, encoding="utf-8").read())
print("before:", d.get("server_base"), (d.get("site_account") or {}).get("username"))
d["server_base"] = ""
d["site_account"] = {}
d["update_skip"] = ""
io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=2))
print("cleaned")
