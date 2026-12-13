"""Stage 2 gates 2-4 on the full slice, one after another, stopping at the first failure: parity (all 65 keys), the
canary on the three rows, the 6-session pilot (question 4 answerable, U1 unanswerable; wcat-b, qmd-md, ceiling), then
blind judging of that run. Read-only checks and agent sessions, no store build, so not through heavy (its queue held
17 jobs at 02:46); parity runs under nice. Each step's output goes to LOG; the steps print counts only.

  setsid nohup $WCAT_REAL_R1_DIR/wcatbench/.venv/bin/python -I chain_stage2.py &
"""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
PY = str(ROOT / "wcatbench" / ".venv" / "bin" / "python")
LOG = ROOT / "chain-stage2.log"
RUN = "stage2-pilot"
QIDS = "4,U1"
keys = ",".join(json.loads((ROOT / "keys.json").read_text()))
STEPS = [
  ["nice", "-n", "10", PY, "-I", "parity.py", "full", keys],
  [PY, "-I", "canary.py", "full"],
  [PY, "-I", "pilot.py", "full", RUN, QIDS],
  [PY, "-I", "judge.py", "full", RUN],
]
first = int(sys.argv[1]) if len(sys.argv) > 1 else 0  # resume at this step (0 parity, 1 canary, 2 pilot, 3 judge)
with LOG.open("a") as log:
  for step in STEPS[first:]:
    label = " ".join(a for a in step if a not in ("nice", "-n", "10", PY, "-I"))[:120]
    log.write(f"{datetime.now():%H:%M:%S} $ {label}\n")
    log.flush()
    done = subprocess.run(step, cwd=HERE, stdout=log, stderr=subprocess.STDOUT, timeout=6 * 3600, check=False)  # noqa: S603
    log.write(f"{datetime.now():%H:%M:%S} exit {done.returncode}\n")
    log.flush()
    if done.returncode:
      sys.exit(1)
  log.write("chain done\n")
