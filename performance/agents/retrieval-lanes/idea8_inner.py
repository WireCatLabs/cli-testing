"""Runs inside the idea6.py jail: a list of commands, each written to /out/<label>/<id>.json (exit, seconds, output).
A command with a result file is skipped on restart; a status row per command goes to /out/<label>/status.csv.

  python3 -I /opt/idea6/idea8_inner.py <label>       reads /out/<label>/commands.json: [{"id": …, "argv": […]}]
"""
import csv
import json
import subprocess
import sys
import time
from pathlib import Path

out = Path("/out") / sys.argv[1]
commands = json.loads((out / "commands.json").read_text())
status = out / "status.csv"
print(f"status: {status}", flush=True)
new_file = not status.exists()
with status.open("a", newline="") as handle:
  writer = csv.writer(handle)
  if new_file:
    writer.writerow(["id", "status", "detail", "time"])
  for n, c in enumerate(commands, 1):
    target = out / f"{c['id']}.json"
    if target.exists():
      continue
    started = time.time()
    proc = subprocess.run(c["argv"], capture_output=True, text=True, timeout=300)
    seconds = round(time.time() - started, 2)
    target.write_text(json.dumps({"exit": proc.returncode, "seconds": seconds, "stdout": proc.stdout,
                                  "stderr": proc.stderr[-1500:]}, ensure_ascii=False))
    writer.writerow([c["id"], "done" if proc.returncode == 0 else "failed", f"exit {proc.returncode}, {seconds} s",
                     time.strftime("%H:%M:%S")])
    handle.flush()
    print(f"{n}/{len(commands)}: exit {proc.returncode}, {seconds} s", flush=True)
