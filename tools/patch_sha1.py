from pathlib import Path

p = Path("core/install.py")
s = p.read_text("utf-8")
orig = s

pairs = [
    (
        '''        tasks.append({
            "url": VERSION_MANIFEST_ASSET.format(h2=h[:2], h=h),
            "path": str(dest),
            "size": obj.get("size"),
        })''',
        '''        tasks.append({
            "url": VERSION_MANIFEST_ASSET.format(h2=h[:2], h=h),
            "path": str(dest),
            "size": obj.get("size"),
            "sha1": h,
        })''',
    ),
    (
        '''tasks.append({"url": art["url"], "path": str(dest), "size": art.get("size")})''',
        '''tasks.append({"url": art["url"], "path": str(dest), "size": art.get("size"),
                      "sha1": art.get("sha1")})''',
    ),
    (
        '''tasks.append({"url": nat["url"], "path": str(dest), "size": nat.get("size")})''',
        '''tasks.append({"url": nat["url"], "path": str(dest), "size": nat.get("size"),
                      "sha1": nat.get("sha1")})''',
    ),
    (
        '''net.download_file(client["url"], jar_path, client.get("size"), use_mirror=use_mirror)''',
        '''net.download_file(client["url"], jar_path, client.get("size"),
                          use_mirror=use_mirror, sha1=client.get("sha1"))''',
    ),
    (
        '''net.download_file(idx["url"], index_file, idx.get("size"), use_mirror=use_mirror)''',
        '''net.download_file(idx["url"], index_file, idx.get("size"),
                          use_mirror=use_mirror, sha1=idx.get("sha1"))''',
    ),
]

for old, new in pairs:
    if old not in s:
        print("MISS:", old.splitlines()[0][:60])
    s = s.replace(old, new, 1)

p.write_text(s, "utf-8")
print("changed:", s != orig)