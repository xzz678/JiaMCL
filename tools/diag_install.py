import os, sys, tempfile, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
os.chdir(HERE)

from core import meta, net

VID = sys.argv[1] if len(sys.argv) > 1 else "26.3"
tmp = pathlib.Path(tempfile.mkdtemp())

print("== 拉版本 JSON ==")
try:
    vj = meta.load_full_version(VID, use_mirror=True)
    print("ok:", VID, "| mainClass:", vj.get("mainClass"))
except Exception as e:
    print("FAIL:", e)
    raise SystemExit

arts, nats = meta.libraries_for(vj)
print(f"== 依赖库 {len(arts)} 个（natives {len(nats)}）==")
for a in arts[:6]:
    print("  ", a["path"], a["url"][:90])

print("== 试下载前 6 个库 ==")
fails = 0
for a in arts[:6]:
    dest = tmp / "libraries" / a["path"]
    for mirror in (True, False):
        try:
            net.download_file(a["url"], dest, a.get("size"), use_mirror=mirror,
                              sha1=a.get("sha1"))
            print(f"  ok mirror={mirror}: {a['path']}")
            break
        except Exception as e:
            print(f"  FAIL mirror={mirror}: {a['path']} -> {str(e)[:160]}")
            fails += 1

print("== 试 client jar 头 2MB ==")
client = (vj.get("downloads") or {}).get("client") or {}
print("  url:", (client.get("url") or "")[:100], "| size:", client.get("size"))
if client.get("url"):
    for mirror in (True, False):
        try:
            data = net.http_get(client["url"], timeout=30, use_mirror=mirror, retries=0
                                ) if False else None
        except Exception:
            pass
    # 只取头部，避免整包
    import urllib.request
    for mirror in (True, False):
        u = net.mirror_url(client["url"]) if mirror else client["url"]
        try:
            req = urllib.request.Request(u, headers={"User-Agent": net.USER_AGENT,
                                                     "Range": "bytes=0-1048575"})
            with urllib.request.urlopen(req, timeout=30) as r:
                head = r.read(1024)
            print(f"  ok mirror={mirror}: {len(head)} bytes, code ok")
            break
        except Exception as e:
            print(f"  FAIL mirror={mirror}: {str(e)[:160]}")

print("== 试一个 asset ==")
idx = vj.get("assetIndex") or {}
print("  index:", idx.get("id"), idx.get("url", "")[:80])
if idx.get("url"):
    try:
        data = net.http_get(idx["url"], use_mirror=True, retries=1)
        print("  index ok bytes:", len(data))
    except Exception as e:
        print("  index FAIL:", str(e)[:200])
print("tmp:", tmp)