"""Prints one wcat command's output from the real store (overlay, no network) for a hand read on this machine only.

  python3 -I ro_show.py <prefix> <arg> [<arg>…]
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ro_check  # noqa: E402

prefix = Path(sys.argv[1])
entry = prefix if prefix.suffix == ".js" else prefix / "node_modules/@wirecat/wirecat/dist/bin/wcat-wirecat.js"
with tempfile.TemporaryDirectory(prefix="wcat-ro-", dir=ro_check.ROOT / "tmp") as tmp:
  home = Path(tmp) / "home"
  shutil.copytree(ro_check.ROOT / "stores/full/wcat-gpu/homes/wcat-b", home, symlinks=True)
  inside = ro_check.INSIDE
  argv = [
    "bwrap", "--die-with-parent", "--unshare-all", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
    "--tmpfs", "/tmp", "--bind", str(home), inside, "--overlay-src", str(ro_check.STORE), "--tmp-overlay",
    f"{inside}/.local/share/WireCat", "--clearenv", "--setenv", "HOME", inside, "--setenv", "PATH", "/usr/bin:/bin",
    "--setenv", "LANG", "C.UTF-8", "--setenv", "TZ", "Europe/Madrid", "--setenv", "DBUS_SESSION_BUS_ADDRESS",
    "disabled:", "--setenv", "XDG_CONFIG_HOME", f"{inside}/.config", "--setenv", "XDG_DATA_HOME",
    f"{inside}/.local/share", "--setenv", "XDG_STATE_HOME", f"{inside}/.local/state", "--setenv", "XDG_CACHE_HOME",
    f"{inside}/.cache", "--", ro_check.NODE, str(entry), *sys.argv[2:],
  ]
  done = subprocess.run(argv, capture_output=True, text=True, timeout=300)
  print(done.stdout)
  print(done.stderr[-1500:], file=sys.stderr)
