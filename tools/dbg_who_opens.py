import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music_native.py"
src = io.open(p, encoding="utf-8").read()
old = '''    def open_immersive(self):
        if not self.songs:'''
new = '''    def open_immersive(self):
        import traceback
        print("[dbg] open_immersive called")
        traceback.print_stack(limit=8)
        if not self.songs:'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("dbg added")
