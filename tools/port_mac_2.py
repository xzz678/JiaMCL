import io

ROOT = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"

# ---------------- meta.py：系统名 / 架构 / natives 跟随平台 ----------------
p = ROOT + r"\core\meta.py"
s = io.open(p, encoding="utf-8").read()
s = s.replace('''OS_NAME = "windows"
OS_VERSION = "10.0"
OS_ARCH = "x64"''',
'''def _os_info():
    import platform
    if platform.system() == "Darwin":
        return "osx", platform.mac_ver()[0] or "14.0", (
            "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64")
    if platform.system() == "Windows":
        return "windows", "10.0", (
            "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64")
    return "linux", platform.release() or "6.0", (
        "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64")


OS_NAME, OS_VERSION, OS_ARCH = _os_info()''', 1)

s = s.replace('''def _native_artifact(lib: dict):
    natives = lib.get("natives") or {}
    key = natives.get("windows")
    if not key:
        return None
    key = key.replace("${arch}", "64")''',
'''def _native_artifact(lib: dict):
    natives = lib.get("natives") or {}
    key = natives.get(OS_NAME)
    if not key:
        return None
    arch = "arm64" if OS_ARCH == "arm64" else "64"
    key = key.replace("${arch}", arch)
    # macOS 的 arm64 版本在现代 manifest 里常写成 natives-osx-arm64
    if OS_NAME == "osx" and OS_ARCH == "arm64":
        downloads = lib.get("downloads") or {}
        classifiers = downloads.get("classifiers") or {}
        alt = key.replace("osx", "osx-arm64") if "arm64" not in key else key
        if alt in classifiers and classifiers[alt].get("url"):
            key = alt''', 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok meta")

# ---------------- launch.py：classpath 分隔符 ----------------
p = ROOT + r"\core\launch.py"
s = io.open(p, encoding="utf-8").read()
s = s.replace('    classpath = ";".join(dict.fromkeys(classpath_entries))',
              '    classpath = os.pathsep.join(dict.fromkeys(classpath_entries))', 1)
s = s.replace('        "classpath_separator": ";",',
              '        "classpath_separator": os.pathsep,', 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok launch")
