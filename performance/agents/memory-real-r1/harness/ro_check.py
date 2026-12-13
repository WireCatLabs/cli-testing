"""Free check, no model calls: a wcat build reads the real store through a read-only bind (no overlay, no copy-up).
Per query: exit code, seconds, output characters and lines; then whether the store's files changed. Never prints
the output itself.

  python3 -I ro_check.py <wcat-wirecat.js or prefix> <home template> <query file, one query per line>
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
STORE = ROOT / "stores" / "full" / "wcat-gpu" / "store" / "home" / ".local" / "share" / "WireCat"
NODE = os.environ["WCAT_NODE"]
INSIDE = "/tmp/home"


def stamp() -> dict[str, tuple]:
  out = {}
  for path in sorted(STORE.iterdir()):
    if path.is_file():
      small = hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.stat().st_size < 1 << 20 else "-"
      out[path.name] = (path.stat().st_size, path.stat().st_mtime_ns, small)
  return out


def main() -> None:
  target, template, queries = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]).read_text().splitlines()
  # "writable" binds the store writable: the one-time migration a newer build's first read runs (2026-12-09).
  writable = sys.argv[4:5] == ["writable"]
  # "overlay" mounts it as the harness does: writes land in a tmpfs and vanish with the run.
  overlay = sys.argv[4:5] == ["overlay"]
  entry = target if target.suffix == ".js" else target / "node_modules" / "@wirecat" / "wirecat" / "dist" / "bin" / "wcat-wirecat.js"
  before = stamp()
  with tempfile.TemporaryDirectory(prefix="wcat-ro-", dir=ROOT / "tmp") as tmp:
    home = Path(tmp) / "home"
    shutil.copytree(template, home, symlinks=True)
    (home / ".local" / "share" / "WireCat").mkdir(parents=True, exist_ok=True)
    for query in (q for q in queries if q.strip()):
      argv = [
        "bwrap", "--die-with-parent", "--unshare-all", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
        "--tmpfs", "/tmp", "--bind", str(home), INSIDE,
        *(["--overlay-src", str(STORE), "--tmp-overlay"] if overlay else ["--bind" if writable else "--ro-bind", str(STORE)]),
        f"{INSIDE}/.local/share/WireCat",
        "--clearenv", "--setenv", "HOME", INSIDE, "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "LANG", "C.UTF-8",
        "--setenv", "TZ", "Europe/Madrid", "--setenv", "DBUS_SESSION_BUS_ADDRESS", "disabled:",
        "--setenv", "XDG_CONFIG_HOME", f"{INSIDE}/.config", "--setenv", "XDG_DATA_HOME", f"{INSIDE}/.local/share",
        "--setenv", "XDG_STATE_HOME", f"{INSIDE}/.local/state", "--setenv", "XDG_CACHE_HOME", f"{INSIDE}/.cache",
        "--", NODE, str(entry), *query.split("\t"),
      ]
      start = time.monotonic()
      done = subprocess.run(argv, capture_output=True, text=True, timeout=300)
      seconds = round(time.monotonic() - start, 1)
      err = done.stderr.strip().splitlines()
      print(f"exit={done.returncode} s={seconds} chars={len(done.stdout)} lines={done.stdout.count(chr(10))} "
            f"err_lines={len(err)} err0={err[0][:160] if err and done.returncode else ''}", flush=True)
  after = stamp()
  print("store unchanged" if before == after else f"STORE CHANGED: {sorted(k for k in after if before.get(k) != after[k])}")


if __name__ == "__main__":
  os.umask(0o077)
  main()
