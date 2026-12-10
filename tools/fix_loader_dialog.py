import pathlib
p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\instance_page.py")
s = p.read_text("utf-8")
old = '''        dlg = NewInstanceDialog(self.win)
        dlg.setWindowTitle("安装加载器")
        # 复用新建对话框只取加载器部分太绕，这里直接弹加载器选择
        dlg.close()
        LoaderDialog(self.win, self, mc).exec()'''
print("hit", s.count(old))
p.write_text(s.replace(old, "        LoaderDialog(self.win, self, mc).exec()"), "utf-8")