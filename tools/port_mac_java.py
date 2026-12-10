import io

ROOT = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"
p = ROOT + r"\core\java.py"
s = io.open(p, encoding="utf-8").read()

s = s.replace(
'''CREATE_NO_WINDOW = 0x08000000
ADOPTIUM = ("https://api.adoptium.net/v3/assets/latest/{major}/hotspot"
            "?os=windows&architecture=x64&image_type={kind}&vendor=eclipse")''',
'''CREATE_NO_WINDOW = 0x08000000
IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"
ADOPTIUM = ("https://api.adoptium.net/v3/assets/latest/{major}/hotspot"
            "?os={os}&architecture={arch}&image_type={kind}&vendor=eclipse")


def _adoptium_url(major: int, kind: str) -> str:
    """按当前平台拼 Adoptium 的资产查询地址。"""
    if IS_MAC:
        arch = "aarch64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
        return ADOPTIUM.format(major=major, os="mac", arch=arch, kind="jdk")
    if IS_WIN:
        return ADOPTIUM.format(major=major, os="windows", arch="x64", kind=kind)
    arch = "aarch64" if platform.machine().lower() in ("aarch64", "arm64") else "x64"
    return ADOPTIUM.format(major=major, os="linux", arch=arch, kind=kind)''', 1)

s = s.replace("import re\nimport shutil\nimport subprocess\n",
              "import platform\nimport re\nimport shutil\nimport subprocess\nimport sys\nimport tarfile\n", 1)

old_cand = s[s.index("def _candidate_exes():"):s.index("_cache_javas = None")]
new_cand = '''def _candidate_exes():
    exes = []
    which_java = shutil.which("java")
    if which_java:
        exes.append(Path(which_java))

    roots = []
    env_home = os.environ.get("JAVA_HOME")
    if env_home:
        roots.append(Path(env_home))

    if IS_MAC:
        home = Path.home()
        for pattern in ("/Library/Java/JavaVirtualMachines/*/Contents/Home",
                        str(home / "Library/Java/JavaVirtualMachines/*/Contents/Home"),
                        "/opt/homebrew/opt/openjdk*/libexec/openjdk.jdk/Contents/Home",
                        "/opt/homebrew/opt/openjdk*",
                        "/usr/local/opt/openjdk*/libexec/openjdk.jdk/Contents/Home",
                        "/opt/homebrew/Cellar/openjdk*/*/libexec/openjdk.jdk/Contents/Home"):
            roots.extend(Path("/").glob(pattern.lstrip("/")) if pattern.startswith("/")
                         else [Path(pattern)])
        try:
            out = subprocess.run(["/usr/libexec/java_home"], capture_output=True,
                                 text=True, timeout=8)
            if out.returncode == 0 and out.stdout.strip():
                roots.append(Path(out.stdout.strip()))
        except Exception:
            pass
        roots.append(Path.home() / "Library" / "Application Support" / "minecraft" / "runtime")
    elif IS_WIN:
        for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(env)
            if not base:
                continue
            for sub in ("Java", r"Eclipse Adoptium", r"Programs\\Eclipse Adoptium",
                        r"Microsoft\\jdk", r"Amazon Corretto", r"Zulu", r"Semeru"):
                roots.append(Path(base) / sub)
        appdata = os.environ.get("APPDATA")
        if appdata:
            roots.append(Path(appdata) / ".minecraft" / "runtime")
    else:
        for pattern in ("/usr/lib/jvm/*", "/opt/*jdk*", "/opt/java/*"):
            roots.extend(Path("/").glob(pattern.lstrip("/")))

    roots.append(JAVA_DIR)

    patterns = (("bin/javaw.exe", "*/bin/javaw.exe", "*/*/bin/javaw.exe",
                 "*/*/*/bin/javaw.exe", "*/bin/java.exe", "*/*/bin/java.exe",
                 "*/*/*/bin/java.exe")
                if IS_WIN else
                ("bin/java", "*/bin/java", "*/*/bin/java", "*/*/*/bin/java",
                 "*/*/*/*/bin/java"))
    for root in roots:
        try:
            if not root.exists():
                continue
            for pattern in patterns:
                exes.extend(root.glob(pattern))
        except Exception:
            continue
    return exes


'''
s = s.replace(old_cand, new_cand, 1)

s = s.replace('''        url = ADOPTIUM.format(major=major, kind=kind)''',
              '''        url = _adoptium_url(major, kind)''', 1)

# 支持 tar.gz（macOS / Linux 的包是 tar.gz）
s = s.replace('''    name = info.get("name") or f"java{major}"
    target = JAVA_DIR / name.replace(".zip", "")''',
              '''    name = info.get("name") or f"java{major}"
    is_tar = name.endswith(".tar.gz") or name.endswith(".tgz")
    target = JAVA_DIR / (name.replace(".tar.gz", "").replace(".tgz", "").replace(".zip", ""))''', 1)

s = s.replace('''    zip_path = JAVA_DIR / name
    _download_with_progress(info["link"], zip_path, on_progress, on_log)

    if on_log:
        on_log("正在解压 Java…")
    if on_progress:
        on_progress(0.99, "解压中")
    tmp_dir = JAVA_DIR / (name.replace(".zip", "") + "_tmp")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir, ignore_errors=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(tmp_dir)''',
              '''    zip_path = JAVA_DIR / name
    _download_with_progress(info["link"], zip_path, on_progress, on_log)

    if on_log:
        on_log("正在解压 Java…")
    if on_progress:
        on_progress(0.99, "解压中")
    tmp_dir = JAVA_DIR / (target.name + "_tmp")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir, ignore_errors=True)
    if is_tar:
        with tarfile.open(zip_path, "r:gz") as tf:
            tf.extractall(tmp_dir)
    else:
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(tmp_dir)''', 1)

s = s.replace('''def _find_exe(root: Path):
    for name in ("javaw.exe", "java.exe"):
        p = root / "bin" / name
        if p.exists():
            return str(p)
    for p in root.rglob("javaw.exe"):
        return str(p)
    return ""''',
              '''def _find_exe(root: Path):
    names = ("javaw.exe", "java.exe") if IS_WIN else ("java",)
    for name in names:
        p = root / "bin" / name
        if p.exists():
            return str(p)
    for p in root.rglob(names[-1]):
        if p.is_file():
            return str(p)
    return ""''', 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("java ok")
