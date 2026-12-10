from core import ai

cases = [
    ("short", "Fabric 和 Forge 有什么区别？"),
    ("newline", "第一行\n第二行"),
    ("mid", "Minecraft " * 20 + "请一句话总结"),
    ("long", "Minecraft " * 80 + "请一句话总结"),
]
for name, p in cases:
    r = ai.ask(p, timeout=20)
    print(name, len(p), "->", r.get("ok"), (r.get("text") or r.get("error"))[:90])
