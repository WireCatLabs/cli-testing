"""Move quota-refused sessions aside (renamed, not deleted) so the stage runs them again after the reset.

A session counts as quota-refused when its outcome is error and its events hold a provider quota error (Kimi
"provider.quota", status 429, or a Claude or Codex usage-limit message). Prints each move.
"""

import json
import os
import sys
import time
from pathlib import Path

RUNS = Path(os.environ["WCATBENCH_R3_RUNS"]) / "1x"
MARKS = ("provider.quota", "usage limit", "rate_limit", "429")
pattern = sys.argv[1] if len(sys.argv) > 1 else "oc-*-r[12]"
stamp = int(time.time())
moved = 0
for result in sorted(RUNS.glob(f"*/{pattern}/sessions/trials/*/*/result.json")):
    trial = result.parent
    data = json.loads(result.read_text())
    if data.get("outcome") != "error":
        continue
    events = (trial / "events.jsonl").read_text(errors="replace") if (trial / "events.jsonl").exists() else ""
    stderr = (trial / "stderr.txt").read_text(errors="replace") if (trial / "stderr.txt").exists() else ""
    if not any(m in events or m in stderr for m in MARKS):
        print("error without a quota mark, left in place:", trial)
        continue
    target = trial.with_name(f"{trial.name}.quota-{stamp}")
    trial.rename(target)
    moved += 1
    print("moved", trial.relative_to(RUNS))
print(moved, "moved")
