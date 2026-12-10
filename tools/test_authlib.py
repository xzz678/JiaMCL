import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core import authlib

print("root:", authlib.normalize_root("littleskin.cn"))
meta = authlib.metadata(authlib.DEFAULT_API_ROOT)
print("meta keys:", list(meta)[:8], "| prefetched?", bool(meta))
try:
    jar = authlib.injector_jar()
    print("injector:", jar, jar.stat().st_size)
    print("args:", [a[:60] + ("…" if len(a) > 60 else "") for a in authlib.javaagent_args(authlib.DEFAULT_API_ROOT)])
except Exception as e:
    print("injector FAIL:", e)
try:
    authlib.login(authlib.DEFAULT_API_ROOT, "not_a_real_user_zzz", "wrongpassword")
except Exception as e:
    print("login error ->", type(e).__name__, str(e)[:120])