"""Waits up to 275 s per call for /home to hold >= NEED_GB free for HOLD_S in a row; logs every 15 s to LOG. The
first call fixes the 90-minute deadline in STATE. Exit 0: condition met. Exit 2: not yet. Exit 3: deadline passed.

  /usr/bin/python3 -I wait_disk.py
"""
import json
import os
import shutil
import sys
import time
from datetime import datetime

LOG = f"{os.environ['WCAT_REAL_R1_DIR']}/disk-wait.csv"
STATE = f"{os.environ['WCAT_REAL_R1_DIR']}/disk-wait.json"
NEED_GB = 9
HOLD_S = 300
DEADLINE_S = 90 * 60
CALL_S = 165

state = json.load(open(STATE)) if os.path.exists(STATE) else {"started": time.time(), "ok_since": None}
started_call = time.time()
with open(LOG, "a") as log:
  while time.time() - started_call < CALL_S:
    now = time.time()
    free = shutil.disk_usage("/home").free / 2**30
    state["ok_since"] = (state["ok_since"] or now) if free >= NEED_GB else None
    log.write(f"{datetime.now().strftime('%H:%M:%S')},{free:.1f}\n")
    log.flush()
    json.dump(state, open(STATE, "w"))
    if state["ok_since"] and now - state["ok_since"] >= HOLD_S:
      print(f"ok: {free:.1f} GB, >= {NEED_GB} GB for {HOLD_S} s")
      sys.exit(0)
    if now - state["started"] > DEADLINE_S:
      print(f"deadline: {free:.1f} GB")
      sys.exit(3)
    time.sleep(15)
print(f"waiting: {free:.1f} GB, {round((time.time() - state['started']) / 60)} min")
sys.exit(2)
