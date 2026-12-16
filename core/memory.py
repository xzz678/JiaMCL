"""系统内存优化（对照 PCL2 PageOtherTest.MemoryOptimizeInternal 移植）。

原理：需要管理员权限，先启用 SeProfileSingleProcessPrivilege，再调用 ntdll
NtSetSystemInformation(80, ...)，依次清 2 / 3 / 4 号内存列表（待机 / 修改页缓存），
把 Windows 预读缓存腾给游戏。这清的是系统缓存页，不是 Java 虚拟机堆内存。

非 Windows 平台、非管理员、接口失败都不会抛到游戏启动流程里，由调用方按需兜底。
"""
import ctypes
import os
import sys
from ctypes import wintypes

if os.name == "nt":
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _ntdll = ctypes.WinDLL("ntdll", use_last_error=True)
    _advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    _shell32 = ctypes.WinDLL("shell32", use_last_error=True)

    class _LUID(ctypes.Structure):
        _fields_ = [("LowPart", wintypes.DWORD), ("HighPart", wintypes.LONG)]

    class _TOKEN_PRIVILEGES(ctypes.Structure):
        _fields_ = [("PrivilegeCount", wintypes.DWORD),
                    ("Luid", _LUID),
                    ("Attributes", wintypes.DWORD)]

    class _SHELLEXECUTEINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD),
                    ("fMask", wintypes.ULONG),
                    ("hwnd", wintypes.HANDLE),
                    ("lpVerb", wintypes.LPCWSTR),
                    ("lpFile", wintypes.LPCWSTR),
                    ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR),
                    ("nShow", ctypes.c_int),
                    ("hInstApp", wintypes.HANDLE),
                    ("lpIDList", ctypes.c_void_p),
                    ("lpLinkPath", wintypes.LPCWSTR),
                    ("lpClass", wintypes.LPCWSTR),
                    ("hkeyClass", wintypes.HANDLE),
                    ("dwHotKey", wintypes.DWORD),
                    ("hIcon", wintypes.HANDLE),
                    ("hProcess", wintypes.HANDLE)]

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

    TOKEN_ADJUST_PRIVILEGES = 0x20
    TOKEN_QUERY = 0x08
    SE_PRIVILEGE_ENABLED = 0x02
    # SystemMemoryListInformation
    _CLASS_MEMORY_LIST = 80
    # 依次清：待机列表、修改页列表、整个待机列表（与 PCL2 2→4 一致）
    _ACTIONS = (2, 3, 4)


def is_admin() -> bool:
    """当前进程是否带管理员权限。非 Windows 直接返回 False。"""
    if os.name != "nt":
        return False
    try:
        return bool(_shell32.IsUserAnAdmin())
    except OSError:
        return False


def available_physical_memory_bytes() -> int:
    """当前可用物理内存（字节）。"""
    if os.name != "nt":
        return 0
    stat = _MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    if not _kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
        return 0
    return int(stat.ullAvailPhys)


def available_physical_memory_mb() -> int:
    """当前可用物理内存（MB）。"""
    return int(available_physical_memory_bytes() / (1024 * 1024))


def _enable_privilege() -> None:
    token = wintypes.HANDLE()
    if not _advapi32.OpenProcessToken(
            _kernel32.GetCurrentProcess(),
            TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY,
            ctypes.byref(token)):
        raise OSError(ctypes.get_last_error(), "打开进程令牌失败")

    luid = _LUID()
    if not _advapi32.LookupPrivilegeValueA(
            None, b"SeProfileSingleProcessPrivilege", ctypes.byref(luid)):
        raise OSError(ctypes.get_last_error(), "查询特权失败")

    tp = _TOKEN_PRIVILEGES(1, luid, SE_PRIVILEGE_ENABLED)
    if not _advapi32.AdjustTokenPrivileges(
            token, False, ctypes.byref(tp), 0, None, None):
        raise OSError(ctypes.get_last_error(), "启用特权失败")
    if ctypes.get_last_error() != 0:
        raise OSError(ctypes.get_last_error(), "启用特权失败")


def _purge_system_caches() -> None:
    """调用 NtSetSystemInformation 清内存列表（需要管理员）。"""
    for action in _ACTIONS:
        buf = ctypes.c_int(action)
        status = _ntdll.NtSetSystemInformation(
            _CLASS_MEMORY_LIST, ctypes.byref(buf), ctypes.sizeof(buf))
        if status != 0:
            raise OSError(ctypes.get_last_error(),
                          f"清缓存列表 {action} 失败（NTSTATUS 0x{status:08x}）")


def optimize_internal() -> int:
    """直接执行内存优化（要求已是管理员）。返回释放的可用内存 MB。"""
    if os.name != "nt":
        return 0
    if not is_admin():
        raise PermissionError("内存优化需要管理员权限")
    before = available_physical_memory_bytes()
    _enable_privilege()
    _purge_system_caches()
    after = available_physical_memory_bytes()
    return max(0.0, (after - before) / (1024 * 1024))


def _self_command() -> list:
    """当前启动命令：打包后是 exe，源码下是 python + 脚本。"""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    return [sys.executable, os.path.abspath(sys.argv[0])]


def _elevate_and_wait(args: list) -> int:
    """用 ShellExecuteExW 的 runas 动词触发 UAC 提权，等待子进程结束，返回退出码。"""
    info = _SHELLEXECUTEINFO()
    info.cbSize = ctypes.sizeof(_SHELLEXECUTEINFO)
    info.fMask = 0x00000040  # SEE_MASK_NOCLOSEPROCESS
    info.lpVerb = "runas"
    info.lpFile = args[0]
    info.lpParameters = " ".join(
        f'"{a}"' if " " in a else a for a in args[1:])
    info.nShow = 1  # SW_SHOWNORMAL
    if not _shell32.ShellExecuteExW(ctypes.byref(info)):
        err = ctypes.get_last_error()
        raise PermissionError("提权被拒绝或失败（错误码 %d）" % err)
    if not info.hProcess:
        return 0
    try:
        _kernel32.WaitForSingleObject(info.hProcess, 60000)
        code = wintypes.DWORD()
        _kernel32.GetExitCodeProcess(info.hProcess, ctypes.byref(code))
        return int(code.value)
    finally:
        _kernel32.CloseHandle(info.hProcess)


def optimize_memory(relaunch: bool = False) -> int:
    """对外入口。

    - 管理员：直接优化，返回释放的 MB。
    - 非管理员且 relaunch=True：ShellExecute 提权重启自己并带 --memory，
      退出码是释放的 KB；失败抛异常。
    - 非管理员且 relaunch=False：抛 PermissionError。
    """
    if os.name != "nt":
        return 0
    if is_admin():
        return optimize_internal()
    if not relaunch:
        raise PermissionError("内存优化需要管理员权限")

    # ShellExecute runas 触发 UAC 提权，子进程跑完 --memory，退出码 = 释放的 KB
    cmd = _self_command() + ["--memory"]
    freed_kb = max(0, _elevate_and_wait(cmd))
    return int(freed_kb / 1024)


def handle_memory_arg() -> bool:
    """启动时检测 --memory 参数：是则执行内部优化，按释放量退出并返回 True。

    返回 True 表示已处理（调用方应直接退出程序）。
    """
    if "--memory" not in sys.argv:
        return False
    try:
        freed_mb = optimize_internal()
        freed_kb = int(freed_mb * 1024)
    except OSError:
        freed_kb = 0
    sys.exit(freed_kb)
