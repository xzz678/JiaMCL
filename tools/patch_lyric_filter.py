import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\immersive.py"
src = io.open(p, encoding="utf-8").read()

old = '''    out = []
    tag = re.compile(r"\\[(\\d{1,3}):(\\d{1,2})(?:[.:](\\d{1,3}))?\\]")
    meta = re.compile(r"^\\[[a-zA-Z]+:")
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or meta.match(line):
            continue'''
new = '''    out = []
    tag = re.compile(r"\\[(\\d{1,3}):(\\d{1,2})(?:[.:](\\d{1,3}))?\\]")
    meta = re.compile(r"^\\[[a-zA-Z]+:")
    staff = re.compile(r"^(作词|作曲|编曲|词|曲|演唱|制作人|监制|出品|录音|混音|"
                       r"和声|吉他|贝斯|鼓|弦乐|统筹|企划|发行|OP|SP|母带|文案)\\s*[：:]")
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or meta.match(line):
            continue
        if staff.match(tag.sub("", line).strip()):
            continue'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("lyric filter ok")
