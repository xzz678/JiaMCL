import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\wechat.py"
lines = io.open(p, encoding="utf-8").read().split("\n")
out = []
for ln in lines:
    if ln.startswith("_UUID_RE"):
        out.append('_UUID_RES = (re.compile(r"uuid\\s*[:=]\\s*[\\"\\\']([\\w\\-]{8,})[\\"\\\']"),')
        out.append('            re.compile(r"uuid=([\\w\\-]{8,})"),')
        out.append('            re.compile(r"[\\"\\\']uuid[\\"\\\']\\s*:\\s*[\\"\\\']([\\w\\-]+)[\\"\\\']"))')
        continue
    out.append(ln)
src = "\n".join(out)

old = '''        m = _UUID_RE.search(text)
        if not m:
            raise RuntimeError("没有从微信页面里拿到 uuid")
        self.uuid = m.group(1)'''
new = '''        uid = ""
        for pat in _UUID_RES:
            m = pat.search(text)
            if m:
                uid = m.group(1)
                break
        if not uid:
            raise RuntimeError("没有从微信页面里拿到 uuid")
        self.uuid = uid'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("wechat patched")
