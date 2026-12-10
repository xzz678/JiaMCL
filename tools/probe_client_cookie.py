import io
import os
import re

base = os.path.join(os.environ["APPDATA"], "Tencent", "QQMusic")
for name in ("SetCookie.dat", "_SetCookie.dat"):
    p = os.path.join(base, name)
    b = io.open(p, "rb").read()
    print("==", name, len(b))
    txt = b.decode("utf-8", "ignore")
    for kw in ("qqmusic_key", "qm_keyst", "uin", "wxuin", "wxopenid", "p_skey", "skey",
               "psrf_qqunionid", "euin", "login_type"):
        hits = [m.start() for m in re.finditer(kw, txt)][:3]
        for h in hits:
            print("  ", kw, "|", txt[max(0, h - 60): h + 160].replace("\x00", "").replace("\n", " ")[:200])
