import os, sys, subprocess, time, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
os.chdir(HERE)
from core import launch

p = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(120)"],
                     creationflags=0x08000000)
launch._CURRENT["proc"] = p
print("pid", p.pid, "alive:", p.poll() is None)
ok = launch.stop_game()
print("stop_game ->", ok, "| poll:", p.poll())
print("current_proc after:", launch.current_proc())
print("stop again ->", launch.stop_game())