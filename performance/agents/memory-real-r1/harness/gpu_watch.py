"""Every 60 s, one CSV row: GPU busy %, qmd vectors and distinct hashes, wcat-gpu sample vectors. Read-only on both
stores. Runs until killed (its own PID is printed).

  WCAT_REAL_R1_DIR=<run folder> /usr/bin/python3 -I gpu_watch.py
"""
import csv
import os
import sqlite3
import time
from datetime import datetime, timezone

GPU_BUSY = "/sys/class/drm/card1/device/gpu_busy_percent"
ROOT = os.environ["WCAT_REAL_R1_DIR"]
QMD = f"{ROOT}/stores/full/qmd-md/index.sqlite"
WCAT = f"{ROOT}/stores/full/wcat-gpu/store/home/.local/share/WireCat/wirecat.db"
OUT = f"{ROOT}/gpu-watch.csv"


def count(path, sql):
  if not os.path.exists(path):
    return ""
  try:
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=2)
    value = db.execute(sql).fetchone()[0]
    db.close()
    return value
  except sqlite3.Error:
    return "busy"


print(f"pid {os.getpid()} writes {OUT}", flush=True)
fresh = not os.path.exists(OUT)
with open(OUT, "a", newline="") as handle:
  writer = csv.writer(handle)
  if fresh:
    writer.writerow(["time", "gpu_busy_avg", "qmd_vectors", "qmd_hashes", "wcat_vectors"])
  while True:
    samples = []
    for _ in range(12):
      with open(GPU_BUSY) as f:
        samples.append(int(f.read().strip()))
      time.sleep(5)
    writer.writerow([
      datetime.now(timezone.utc).strftime("%H:%M:%S"),
      round(sum(samples) / len(samples)),
      count(QMD, "SELECT count(*) FROM content_vectors"),
      count(QMD, "SELECT count(DISTINCT hash) FROM content_vectors"),
      count(WCAT, "SELECT count(*) FROM embeddings"),
    ])
    handle.flush()
