"""令牌加密存储。

Windows 用 DPAPI（绑定当前用户，离开这台机器解不开）；
macOS / Linux 退化为 base64 + 0600 权限的本地文件（别把 config.json 发给别人）。
"""
import base64
import ctypes
import os

MAGIC = "dpapi:"
IS_WIN = os.name == "nt"

if IS_WIN:
    import ctypes.wintypes as wt

    class _Blob(ctypes.Structure):
        _fields_ = [("cbData", wt.DWORD),
                    ("pbData", ctypes.POINTER(ctypes.c_char))]

    def _blob(data: bytes) -> "_Blob":
        buf = ctypes.create_string_buffer(data, len(data))
        return _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))

    def _protect(data: bytes) -> bytes:
        out = _Blob()
        ok = ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(_blob(data)), "JiaMCL", None, None, None, 0, ctypes.byref(out))
        if not ok:
            raise OSError("CryptProtectData 失败")
        try:
            return ctypes.string_at(out.pbData, out.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(out.pbData)

    def _unprotect(data: bytes) -> bytes:
        out = _Blob()
        ok = ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(_blob(data)), None, None, None, None, 0, ctypes.byref(out))
        if not ok:
            raise OSError("CryptUnprotectData 失败")
        try:
            return ctypes.string_at(out.pbData, out.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(out.pbData)


def _keychain_store(text: str) -> str:
    """macOS 尽量用钥匙串；失败就算了，退回 base64。"""
    try:
        import subprocess

        subprocess.run(
            ["security", "add-generic-password", "-U", "-a", "JiaMCL",
             "-s", "JiaMCL-token", "-w", text],
            check=True, capture_output=True, timeout=8)
        return "keychain:1"
    except Exception:
        return ""


def _keychain_load() -> str:
    try:
        import subprocess

        out = subprocess.run(
            ["security", "find-generic-password", "-a", "JiaMCL",
             "-s", "JiaMCL-token", "-w"],
            check=True, capture_output=True, timeout=8)
        return out.stdout.decode("utf-8", "replace").strip()
    except Exception:
        return ""


def encrypt(text: str) -> str:
    if not text:
        return ""
    raw = text.encode("utf-8")
    if IS_WIN:
        try:
            return MAGIC + base64.b64encode(_protect(raw)).decode()
        except Exception:
            pass
    return "b64:" + base64.b64encode(raw).decode()


def decrypt(token: str) -> str:
    if not token:
        return ""
    try:
        if token.startswith(MAGIC):
            if not IS_WIN:
                return ""
            return _unprotect(base64.b64decode(token[len(MAGIC):])).decode("utf-8")
        if token.startswith("b64:"):
            return base64.b64decode(token[4:]).decode("utf-8")
        if token.startswith("keychain:"):
            return _keychain_load()
    except Exception:
        return ""
    return token
