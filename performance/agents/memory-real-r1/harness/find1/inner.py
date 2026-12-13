"""Runs inside the jail: each saved query once with --json, one at a time, result per query in /out/<label>/."""
import json
import subprocess
import sys
import time
from pathlib import Path

label = sys.argv[1]
out = Path("/out") / label
queries = json.loads(Path("/out/queries.json").read_text())
version = subprocess.run(["wcat", "--version"], capture_output=True, text=True, timeout=120)
(out / "version.txt").write_text(version.stdout + version.stderr[-500:])
for q in queries:
  target = out / f"{q['idx']}.json"
  if target.exists():
    continue
  load = Path("/proc/loadavg").read_text().split()[:3]
  started = time.time()
  try:
    proc = subprocess.run(["wcat", "search", "all", q["query"], *q["extra"], "--json"], capture_output=True, text=True,
                          timeout=180)
    code, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
  except subprocess.TimeoutExpired:
    code, stdout, stderr = "timeout", "", ""
  seconds = round(time.time() - started, 2)
  target.write_text(json.dumps({"exit": code, "seconds": seconds, "load": load, "stdout": stdout,
                                "stderr": stderr[-1500:]}, ensure_ascii=False))
  print(q["idx"], code, seconds, flush=True)
