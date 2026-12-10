from pathlib import Path

p = Path(__file__).resolve().parent.parent / "main.py"
t = p.read_text("utf-8")

old = """                pg = win.netease_page
                pm = pg.qr_img.pixmap()
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('qr_key=%r pixmap=%r size=%r items=%d\\n' % (
                        bool(pg.qr_key), (not pm.isNull()) if pm else False,
                        pm.size().toTuple() if pm else None, pg.listw.count()))"""

new = """                pg = win.netease_page
                pg.load_like()
                btns = [b.text().strip() for b in pg.findChildren(type(pg.like_btn))]
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('logged_in=%r items=%r hint=%r immersive_ok=%r buttons=%r\\n' % (
                        pg.qq.logged_in, pg.listw.count(), pg.hint.text(),
                        pg.immersive is not None, btns))"""

assert old in t
p.write_text(t.replace(old, new, 1), "utf-8")
print("hook patched")
