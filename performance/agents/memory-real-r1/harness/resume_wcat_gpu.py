"""Finish a full wcat-gpu store whose imports are done (status.csv) but whose rebuild and embedding were stopped: the
same jail and the same remaining steps as build_wcat_gpu.py (R3WcatBuild.embed: `tg personal conversations rebuild`
until none is left, `tg personal conversations embed`, `wcat sync`), without R3WcatBuild.build, which wipes a partial
store. A guard thread stops the work cleanly (SIGTERM to my wcat processes, then exit 3) when /home falls below
MIN_FREE_GB, so a full disk never breaks the other sessions.

  heavy --timeout <min> --name real-r1-wcat-full-resume \
    "wcatbench/.venv/bin/python -I resume_wcat_gpu.py full"
"""
import json
import os
import shutil
import signal
import sys
import threading
import time
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
# Lead, 2026-12-08 evening: other sessions' test runs swing /home by about 10 GB on their own; this build adds about
# 0.15 GB per 10 min, so the guard only keeps the last 1.5 GB, checked often enough to catch a fast drop.
MIN_FREE_GB = 1.5
CHECK_SECONDS = 5

name = sys.argv[1]
store = ROOT / "stores" / name / "wcat-gpu" / "store"
native = ROOT / "data" / name / "native"
status = (store / "status.csv").read_text()
if "failed" in status or status.count(",done,") < 3:
  raise SystemExit(f"{store}/status.csv: imports are not all done")

# build_wcat_gpu.py's module code builds; only its classes and settings are wanted here.
source = (HERE / "build_wcat_gpu.py").read_text().split("\nname = sys.argv[1]")[0]
scope: dict = {"__name__": "build_wcat_gpu_defs"}
exec(compile(source, str(HERE / "build_wcat_gpu.py"), "exec"), scope)  # noqa: S102
stores_, r2, r3 = scope["stores_"], scope["r2"], scope["r3"]
stores_.BUILD_ENV = stores_.BUILD_ENV | {"TZ": "Europe/Madrid"}
r3.relocated_bin(scope["PREFIX"], scope["WRAPPERS"])
build = scope["GpuBuild"](store, scope["PREFIX"], scope["WRAPPERS"], r2.NODE, None, None)
# Build-only deviation (lead, NEED-18 A, 2026-12-08): each rebuild run spends ~100 s scanning the whole store and
# ~30 s embedding its default 2,000 chunks (PILOT.md PERF-3); a larger batch per run gives the same vectors sooner.
MAX_CHUNKS = "20000"
plain_run = build.run


def run(native, args, network=False, timeout=7200):
  if args[2:4] == ["conversations", "rebuild"] and "--max-chunks" not in args:
    args = [*args, "--max-chunks", MAX_CHUNKS]
  return plain_run(native, args, network, timeout)


build.run = run


def descendants(root: int) -> list[int]:
  children: dict[int, list[int]] = {}
  for entry in os.listdir("/proc"):
    if entry.isdigit():
      try:
        ppid = int(Path(f"/proc/{entry}/stat").read_text().rsplit(")", 1)[1].split()[1])
      except (OSError, IndexError, ValueError):
        continue
      children.setdefault(ppid, []).append(int(entry))
  out, todo = [], [root]
  while todo:
    for child in children.get(todo.pop(), []):
      out.append(child)
      todo.append(child)
  return out


def guard() -> None:
  while True:
    free_gb = shutil.disk_usage("/home").free / 2**30
    if free_gb < MIN_FREE_GB:
      print(json.dumps({"stopped": "disk", "free_gb": round(free_gb, 1)}), flush=True)
      for pid in descendants(os.getpid()):
        try:
          if b"wcat-tg" in Path(f"/proc/{pid}/cmdline").read_bytes() or b"wcat-wirecat" in Path(
            f"/proc/{pid}/cmdline"
          ).read_bytes():
            os.kill(pid, signal.SIGTERM)
        except OSError:
          pass
      time.sleep(20)
      os._exit(3)
    time.sleep(CHECK_SECONDS)


threading.Thread(target=guard, daemon=True).start()
started = time.perf_counter()
entries = [e for e in json.loads((native / "imports.json").read_text()) if e.get("command")]
steps = build.embed(native, entries)
r2.settle(store / "home" / ".local/share/WireCat" / "wirecat.db")
print(json.dumps({"resumed_seconds": round(time.perf_counter() - started), "steps": steps})[:2000])
