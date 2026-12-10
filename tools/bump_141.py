import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD, NEW = "1.4.0", "1.4.1"

for rel in ("core/config.py", "main.py"):
    p = os.path.join(ROOT, rel)
    with io.open(p, "r", encoding="utf-8") as f:
        s = f.read()
    s2 = s.replace(f'VERSION = "{OLD}"', f'VERSION = "{NEW}"')
    s2 = s2.replace(f"JiaMCL.{OLD}", f"JiaMCL.{NEW}")
    if s2 != s:
        with io.open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(s2)
        print("bumped", rel)
print("done")