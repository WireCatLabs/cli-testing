"""Runs inside the idea6.py jail: one wcat command per question, the store read through the overlay, no network. Per
question the exit, seconds, load and output go to /out/<label>/<qid>.json; a status row goes to
/out/<label>/status.csv, flushed after each question. A question with a result file is skipped on restart.

  python3 -I /opt/idea6/idea6_inner.py <label> <argv as JSON, "{q}" stands for the question> [qid,qid…]
"""
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

label, template = sys.argv[1], json.loads(sys.argv[2])
out = Path("/out") / label
out.mkdir(exist_ok=True)
questions = json.loads(Path("/out/questions.json").read_text())
if len(sys.argv) > 3:
  questions = [q for q in questions if q["qid"] in sys.argv[3].split(",")]
status = out / "status.csv"
print(f"status: {status} (outside: <OUT>/{label}/status.csv)", flush=True)
version = subprocess.run(["wcat", "--version"], capture_output=True, text=True, timeout=300)
(out / "version.txt").write_text(version.stdout + version.stderr[-500:])
new_file = not status.exists()
started_all = time.time()
last_note = started_all
with status.open("a", newline="") as handle:
  writer = csv.writer(handle)
  if new_file:
    writer.writerow(["id", "status", "detail", "time"])
  for n, q in enumerate(questions, 1):
    target = out / f"{q['qid']}.json"
    if target.exists():
      continue
    argv = [q["query"] if part == "{q}" else part for part in template]
    load = os.getloadavg()[0]
    started = time.time()
    try:
      proc = subprocess.run(argv, capture_output=True, text=True, timeout=300)
      code, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
      code, stdout, stderr = "timeout", "", ""
    seconds = round(time.time() - started, 2)
    target.write_text(json.dumps({"exit": code, "seconds": seconds, "load": load, "stdout": stdout,
                                  "stderr": stderr[-1500:]}, ensure_ascii=False))
    writer.writerow([q["qid"], "done" if code == 0 else "failed", f"exit {code}, {seconds} s, load {load:.1f}",
                     time.strftime("%H:%M:%S")])
    handle.flush()
    if n % 10 == 0 or time.time() - last_note > 10:
      print(f"{label}: {n}/{len(questions)} in {time.time() - started_all:.0f} s", flush=True)
      last_note = time.time()
print(f"{label}: done in {time.time() - started_all:.0f} s", flush=True)
