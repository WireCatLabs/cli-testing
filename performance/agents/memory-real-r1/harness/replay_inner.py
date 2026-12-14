"""Runs inside the replay.py jail: each job's wcat command, the store read through a throwaway overlay, no network.
Per job the exit, seconds and output go to /out/<label>/<n>.json; a status row goes to /out/<label>/status.csv,
flushed after each job. A job with a result file is skipped on restart.

  python3 -I /opt/idea6/replay_inner.py <label>
"""
import csv
import json
import subprocess
import sys
import time
from pathlib import Path

label = sys.argv[1]
out = Path("/out") / label
jobs = json.loads((out / "jobs.json").read_text())
status = out / "status.csv"
print(f"status: {status} (outside: reviews/idea6/{label}/status.csv)", flush=True)
new_file = not status.exists()
started_all = last_note = time.time()
with status.open("a", newline="") as handle:
  writer = csv.writer(handle)
  if new_file:
    writer.writerow(["id", "status", "detail", "time"])
  for n, job in enumerate(jobs, 1):
    target = out / f"{n}.json"
    if target.exists():
      continue
    started = time.time()
    try:
      proc = subprocess.run(job["argv"], capture_output=True, text=True, timeout=300)
      code, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
      code, stdout, stderr = "timeout", "", ""
    seconds = round(time.time() - started, 2)
    target.write_text(json.dumps({"id": job["id"], "exit": code, "seconds": seconds, "stdout": stdout,
                                  "stderr": stderr[-1500:]}, ensure_ascii=False))
    writer.writerow([job["id"], "done" if code == 0 else "failed", f"exit {code}, {seconds} s",
                     time.strftime("%H:%M:%S")])
    handle.flush()
    if n % 10 == 0 or time.time() - last_note > 10:
      print(f"{label}: {n}/{len(jobs)} in {time.time() - started_all:.0f} s", flush=True)
      last_note = time.time()
print(f"{label}: done in {time.time() - started_all:.0f} s", flush=True)
