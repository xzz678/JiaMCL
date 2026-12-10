from pathlib import Path

p = Path(__file__).resolve().parent.parent / "core" / "netease.py"
t = p.read_text("utf-8")

old = '''        parts = line.split("\\t")
        if len(parts) >= 7 and parts[0].startswith(".") or len(parts) >= 7:
            if len(parts) >= 7 and "." in parts[0]:
                name, value = parts[5].strip(), parts[6].strip()
                if name:
                    pairs[name] = value
                continue'''
new = '''        parts = line.split("\\t")
        if len(parts) >= 7 and "=" not in parts[0]:
            name, value = parts[5].strip(), parts[6].strip()
            if name:
                pairs[name] = value
            continue'''
assert old in t, "anchor not found"
p.write_text(t.replace(old, new), "utf-8")
print("clean ok")
