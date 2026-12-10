import io
import os
import zipfile

root = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"
zp = os.path.join(root, "JiaMCL-mac-src.zip")
z = zipfile.ZipFile(zp)
names = [n for n in z.namelist() if n.endswith("ui/pages.py") or n.endswith("ui/main_window.py")]
print("zip entries", names)
for n in names:
    tgt = os.path.join(root, "ui", os.path.basename(n))
    data = z.read(n)
    io.open(tgt, "wb").write(data)
    print("restored", tgt, len(data))
z.close()
