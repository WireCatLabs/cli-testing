"""After the Basic Memory and MemPalace rebuild: relocate both stores, parity, the canary on all five rows, their
pilot-2 sessions, then judging of the whole pilot-2 run (the judge caches per question, so it runs last). Stops at the
first failing step. Prints each step's last lines; the steps print counts only.

  wcatbench/.venv/bin/python -I chain_pilot2.py
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
PY = str(ROOT / "wcatbench" / ".venv" / "bin" / "python")
LOG = ROOT / "chain-pilot2.log"
STEPS = [
  [PY, "-I", "relocate.py", "pilot", "basic-memory-md", "mempalace-md"],
  [PY, "-I", "parity.py", "pilot", "N4,4"],
  [PY, "-I", "canary.py", "pilot"],
  [PY, "-I", "pilot.py", "pilot", "pilot-2", "N4,4,U1,U13", "basic-memory-md,mempalace-md"],
  [PY, "-I", "judge.py", "pilot", "pilot-2"],
]
print(f"log: {LOG}", flush=True)
with LOG.open("a") as log:
  for step in STEPS:
    log.write(f"$ {' '.join(step[2:])}\n")
    log.flush()
    done = subprocess.run(step, cwd=HERE, stdout=log, stderr=subprocess.STDOUT, timeout=4 * 3600, check=False)  # noqa: S603
    log.write(f"exit {done.returncode}\n")
    log.flush()
    print(f"{' '.join(step[2:4])}: exit {done.returncode}", flush=True)
    if done.returncode:
      sys.exit(1)
