import io
import sys

root = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"

for name in (r"\ui\pages.py", r"\ui\main_window.py", r"\tools\test_update_account.py"):
    p = root + name
    raw = io.open(p, "rb").read()
    if raw.lstrip().startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    s = raw.decode("utf-8", "replace")
    looks_bad = ("锛" in s) or ("鐧" in s) or ("鏂" in s) or ("妗" in s)
    print(name, "bad?", looks_bad)
    if not looks_bad:
        continue
    try:
        fixed = s.encode("cp936", "strict").decode("utf-8")
    except Exception as e:  # noqa: BLE001
        print("  decode failed", e)
        continue
    io.open(p, "w", encoding="utf-8", newline="\n").write(fixed)
    print("  repaired", len(fixed))
