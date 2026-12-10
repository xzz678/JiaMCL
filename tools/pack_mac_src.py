import os
import zipfile

ROOT = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"
OUT = os.path.join(ROOT, "JiaMCL-mac-src.zip")
SKIP_DIRS = {"build", "dist", "__pycache__", ".venv", "venv", ".git", ".idea", ".vscode"}
SKIP_EXT = {".exe", ".pyd", ".pyc", ".zip", ".log"}

count = 0
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    for dirpath, dirnames, files in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in files:
            ext = os.path.splitext(name)[1].lower()
            if ext in SKIP_EXT:
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, ROOT)
            zf.write(full, os.path.join("JiaMCL", rel))
            count += 1

print("files", count, "size MB", round(os.path.getsize(OUT) / 1024 / 1024, 2))
