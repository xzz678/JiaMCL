from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 1) brand 宽度修一下，避免和「极简」标签叠在一起
M = ROOT / "ui" / "minimal.py"
t = M.read_text("utf-8")
old = '''        brand = QLabel("JiaMCL")
        brand.setStyleSheet("color:#F2F4F8; font-size:17px; font-weight:800;"
                            "letter-spacing:0.5px;")
        nl.addWidget(brand)'''
new = '''        brand = QLabel("JiaMCL")
        brand.setFixedHeight(24)
        brand.setMinimumWidth(84)
        brand.setStyleSheet("color:#F2F4F8; font-size:17px; font-weight:800;"
                            "letter-spacing:0.5px; background:transparent;")
        nl.addWidget(brand)'''
assert old in t
t = t.replace(old, new, 1)
M.write_text(t, "utf-8")

# 2) 打包自检钩子
Pn = ROOT / "main.py"
s = Pn.read_text("utf-8")
if "JIAMCL_MINIMAL_TEST" not in s:
    anchor = "    if os.environ.get('JIAMCL_NETEASE_TEST'):"
    hook = '''    if os.environ.get('JIAMCL_MINIMAL_TEST'):
        from PySide6.QtCore import QTimer

        log = os.path.join(os.environ.get('TEMP', '.'), 'jiamcl_minimal_test.log')

        def _min_test():
            try:
                win.set_minimal(True)
            except Exception as e:  # noqa: BLE001
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('open error: %r\\n' % (e,))

        def _dump_min():
            try:
                mn = win.minimal
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('minimal=%r sidebar=%r stack=%r name=%r verify=%r '
                            'launch=%r versions=%d btn=%r\\n'
                            % (mn.isVisible(), win.sidebar.isVisible(),
                               win.stack.isVisible(), mn.name_lb.text(),
                               mn.verify_lb.text(), mn.launch_tile.sub.text(),
                               len(mn.versions), mn.launch_tile.big.text()))
            except Exception as e:  # noqa: BLE001
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('dump error: %r\\n' % (e,))
            app.quit()

        QTimer.singleShot(1200, _min_test)
        QTimer.singleShot(6000, _dump_min)

'''
    assert anchor in s
    s = s.replace(anchor, hook + anchor, 1)
    Pn.write_text(s, "utf-8")
    print("main.py hook added")

# 3) 版本 1.8.8
import json
for rel, a, b in (("core/config.py", 'VERSION = "1.8.7"', 'VERSION = "1.8.8"'),
                  ("main.py", '"JiaMCL.1.8.7"', '"JiaMCL.1.8.8"')):
    p = ROOT / rel
    txt = p.read_text("utf-8")
    assert a in txt, rel
    p.write_text(txt.replace(a, b), "utf-8")
v = ROOT / "server" / "version.json"
d = json.loads(v.read_text("utf-8"))
d["version"] = "1.8.8"
d["url"] = "http://m.jiamc.cc:35164/JiaMCL-1.8.8.exe"
d["notes"] = ("1. 新增「极简首页」：单屏启动页（左：头像/账号/启动游戏/实例选择·设置，"
              "顶部导航 启动/下载/设置/工具），设置里可开关\n"
              "2. 修：改过名的版本用 clientVersion 识别真实 MC 版本（26.2）\n"
              "3. e4mc mod 版本下拉按加载器分组")
v.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8")
print("bumped 1.8.8")
