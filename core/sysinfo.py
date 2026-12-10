"""本机 CPU / 内存占用：Windows 走 ctypes，macOS 走 vm_stat + sysctl。"""
import ctypes
import os
import platform
import subprocess

IS_WIN = os.name == "nt"
IS_MAC = platform.system() == "Darwin"

if IS_WIN:
    from ctypes import wintypes

    class _FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", wintypes.DWORD),
                    ("dwHighDateTime", wintypes.DWORD)]

    class _MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [("dwLength", wintypes.DWORD),
                    ("dwMemoryLoad", wintypes.DWORD),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

    _last = {"idle": 0, "kernel": 0, "user": 0}

    def _ft(v) -> int:
        return (v.dwHighDateTime << 32) | v.dwLowDateTime

    def cpu_percent() -> float:
        try:
            idle, kernel, user = _FILETIME(), _FILETIME(), _FILETIME()
            if not ctypes.windll.kernel32.GetSystemTimes(
                    ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
                return 0.0
            i, k, u = _ft(idle), _ft(kernel), _ft(user)
            if not _last["kernel"]:
                _last.update(idle=i, kernel=k, user=u)
                return 0.0
            di, dk, du = i - _last["idle"], k - _last["kernel"], u - _last["user"]
            _last.update(idle=i, kernel=k, user=u)
            total = dk + du
            if total <= 0:
                return 0.0
            return max(0.0, min(100.0, (total - di) * 100.0 / total))
        except Exception:
            return 0.0

    def memory() -> dict:
        try:
            st = _MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                return {"percent": 0.0, "used": 0.0, "total": 0.0}
            total = st.ullTotalPhys / (1024 ** 3)
            used = (st.ullTotalPhys - st.ullAvailPhys) / (1024 ** 3)
            return {"percent": float(st.dwMemoryLoad), "used": used, "total": total}
        except Exception:
            return {"percent": 0.0, "used": 0.0, "total": 0.0}

elif IS_MAC:
    def cpu_percent() -> float:
        try:
            load = os.getloadavg()[0]
            cores = os.cpu_count() or 1
            return max(0.0, min(100.0, load * 100.0 / cores))
        except Exception:
            return 0.0

    def memory() -> dict:
        try:
            out = subprocess.run(["vm_stat"], capture_output=True, text=True,
                                 timeout=6).stdout
            page = 4096
            vals = {}
            for line in out.splitlines():
                if "page size of" in line:
                    try:
                        page = int(line.split("page size of")[1].split()[0])
                    except Exception:
                        pass
                if ":" in line:
                    k, v = line.split(":", 1)
                    v = v.strip().rstrip(".")
                    if v.isdigit():
                        vals[k.strip()] = int(v)
            free = vals.get("Pages free", 0) + vals.get("Pages inactive", 0)
            used_pages = vals.get("Pages active", 0) + vals.get("Pages wired down", 0) \
                + vals.get("Pages occupied by compressor", 0)
            total = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True,
                                   text=True, timeout=6).stdout.strip()
            total_gb = int(total) / (1024 ** 3) if total.isdigit() else 0.0
            used_gb = used_pages * page / (1024 ** 3)
            pct = used_gb * 100.0 / total_gb if total_gb else 0.0
            _ = free
            return {"percent": round(pct, 1), "used": round(used_gb, 2),
                    "total": round(total_gb, 2)}
        except Exception:
            return {"percent": 0.0, "used": 0.0, "total": 0.0}

else:
    def cpu_percent() -> float:
        try:
            return min(100.0, os.getloadavg()[0] * 100.0 / (os.cpu_count() or 1))
        except Exception:
            return 0.0

    def memory() -> dict:
        try:
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                info = {}
                for line in f:
                    k, v = line.split(":", 1)
                    info[k] = int(v.strip().split()[0]) * 1024
            total = info.get("MemTotal", 0) / (1024 ** 3)
            avail = info.get("MemAvailable", 0) / (1024 ** 3)
            used = max(0.0, total - avail)
            return {"percent": round(used * 100.0 / total, 1) if total else 0.0,
                    "used": round(used, 2), "total": round(total, 2)}
        except Exception:
            return {"percent": 0.0, "used": 0.0, "total": 0.0}
