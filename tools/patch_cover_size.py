import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music_native.py"
src = io.open(p, encoding="utf-8").read()

# 去掉调试打印
old = '''    def open_immersive(self):
        import traceback
        print("[dbg] open_immersive called")
        traceback.print_stack(limit=8)
        if not self.songs:'''
new = '''    def open_immersive(self):
        if not self.songs:'''
assert old in src
src = src.replace(old, new)

# 封面尺寸：接口只认 68 / 150 / 300
old = '''    def load_cover(self, albummid, size, cb):
        if not albummid:
            cb(None)
            return
        key = (albummid, size)'''
new = '''    def load_cover(self, albummid, size, cb):
        if not albummid:
            cb(None)
            return
        size = 68 if size <= 70 else (150 if size <= 200 else 300)
        key = (albummid, size)'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("cover size fixed")
