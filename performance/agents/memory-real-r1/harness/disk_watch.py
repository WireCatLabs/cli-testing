"""Pauses a run when /home falls under FLOOR_GB (lead, NEED-30 B): SIGSTOP to the run's own process group (started
with setsid, so the group is the run and nothing else), one line in LOG, then exits; the lead decides on SIGCONT.
Exits by itself when the group is gone.

  /usr/bin/python3 -I disk_watch.py <pgid>
"""
import os
import shutil
import signal
import sys
import time
from datetime import datetime

FLOOR_GB = 5.0
DISK = "/home"
LOG = os.path.join(os.environ["WCAT_REAL_R1_DIR"], "disk-watch.log")
EVERY_SECONDS = 5

group = int(sys.argv[1])
with open(LOG, "a") as log:
  log.write(f"{datetime.now():%H:%M:%S} watching pgid {group}, floor {FLOOR_GB} GB on {DISK}\n")
  log.flush()
  while True:
    try:
      os.killpg(group, 0)
    except ProcessLookupError:
      log.write(f"{datetime.now():%H:%M:%S} group gone, watch ends\n")
      break
    free = shutil.disk_usage(DISK).free / 1024**3
    if free < FLOOR_GB:
      os.killpg(group, signal.SIGSTOP)
      log.write(f"{datetime.now():%H:%M:%S} PAUSED pgid {group}: {free:.2f} GB free on {DISK}\n")
      break
    time.sleep(EVERY_SECONDS)
