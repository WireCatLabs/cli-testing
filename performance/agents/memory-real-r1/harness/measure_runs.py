"""Per `conversations rebuild` run of the resumed full build: wall time, vectors added, and the share of 1-second samples
with the GPU busy. Read-only. Stops after RUNS finished runs and prints one JSON line per run.

  WCAT_REAL_R1_DIR=<run folder> /usr/bin/python3 -I measure_runs.py
"""
import json
import os
import sqlite3
import time
from pathlib import Path

DB = f"{os.environ['WCAT_REAL_R1_DIR']}/stores/full/wcat-gpu/store/home/.local/share/WireCat/wirecat.db"
GPU_BUSY = "/sys/class/drm/card1/device/gpu_busy_percent"
RUNS = 6


def run_pid():
  for entry in os.listdir("/proc"):
    if entry.isdigit():
      try:
        cmd = Path(f"/proc/{entry}/cmdline").read_bytes().split(b"\0")
      except OSError:
        continue
      if any(part.endswith(b"wcat-tg") for part in cmd) and b"rebuild" in cmd:
        return int(entry)
  return None


def vectors():
  db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=30)
  n = db.execute("SELECT count(*) FROM embeddings").fetchone()[0]
  db.close()
  return n


done, current = 0, None
while done < RUNS:
  pid = run_pid()
  if pid != current:
    if current is not None:
      after = vectors()
      busy = [b for b in samples if b > 5]
      print(json.dumps({"seconds": round(time.time() - started), "vectors": after - before,
                        "gpu_busy_share": round(len(busy) / max(1, len(samples)), 2),
                        "gpu_busy_avg": round(sum(samples) / max(1, len(samples)))}), flush=True)
      done += 1
    current = pid
    if pid is not None:
      started, before, samples = time.time(), vectors(), []
  if current is not None:
    samples.append(int(Path(GPU_BUSY).read_text().strip()))
  time.sleep(1)
