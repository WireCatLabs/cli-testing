"""Runs resume_wcat_gpu.py through heavy (taskset 0-5) until the store is finished. When its disk guard stops it, waits
for /home to hold >= RESUME_GB free for HOLD_S in a row (at most WAIT_TOTAL_S of waiting over the whole loop), runs
PRAGMA quick_check on the store, and resumes. Every stop, wait and resume goes to LOG with the free space.

  /usr/bin/python3 -I build_loop.py
"""
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime

ROOT = os.environ["WCAT_REAL_R1_DIR"]
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = f"{ROOT}/disk-wait.csv"
DB = f"{ROOT}/stores/full/wcat-gpu/store/home/.local/share/WireCat/wirecat.db"
HEAVY = os.environ["WCAT_HEAVY"]
COMMAND = f"taskset -c 0-5 {ROOT}/wcatbench/.venv/bin/python -I {HERE}/resume_wcat_gpu.py full"
RESUME_GB = 4
HOLD_S = 120
WAIT_TOTAL_S = 120 * 60
POLL_S = 5


def free_gb() -> float:
  return shutil.disk_usage("/home").free / 2**30


def note(event: str) -> None:
  line = f"{datetime.now().strftime('%H:%M:%S')},{free_gb():.1f},{event}"
  with open(LOG, "a") as log:
    log.write(line + "\n")
  print(line, flush=True)


def quick_check() -> str:
  db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=60)
  result = db.execute("PRAGMA quick_check").fetchone()[0]
  vectors = db.execute("SELECT count(*) FROM embeddings").fetchone()[0]
  db.close()
  return f"quick_check {result}; vectors {vectors}"


waited = 0.0
attempt = 0
while True:
  attempt += 1
  check = quick_check()
  note(f"resume {attempt}: {check}")
  if not check.startswith("quick_check ok"):
    sys.exit(f"store check failed: {check}")
  log = f"{ROOT}/stores-full-wcat-loop-{attempt}.log"
  with open(log, "w") as out:
    code = subprocess.run(
      [HEAVY, "--timeout", "900", "--name", f"real-r1-wcat-full-loop{attempt}", COMMAND],
      stdout=out, stderr=subprocess.STDOUT, check=False,
    ).returncode
  text = open(log).read()
  if code == 0 and "resumed_seconds" in text:
    note(f"done {attempt}")
    sys.exit(0)
  if '"stopped": "disk"' not in text:
    note(f"failed {attempt}: heavy exit {code}, see {log}")
    sys.exit(1)
  note(f"guard stop {attempt}")
  ok_since = None
  while True:
    if waited > WAIT_TOTAL_S:
      note("wait limit reached")
      sys.exit(3)
    free = free_gb()
    now = time.monotonic()
    ok_since = (ok_since or now) if free >= RESUME_GB else None
    if ok_since and now - ok_since >= HOLD_S:
      break
    time.sleep(POLL_S)
    waited += POLL_S
  note(f"held >= {RESUME_GB} GB for {HOLD_S} s")
