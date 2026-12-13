"""Runs page passes from a JSON plan, two at a time (other benchmarks share the machine).

  python3 -I queue.py <plan.json>      plan: [[label, "page"|"msgs", {env}], …]; a label already complete is skipped
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ON = {"WIRECAT_EXPERIMENT_RERANK": "1"}


def one(entry: list) -> str:
  label, command, env = entry
  if len(list((HERE / "out" / label).glob("*.json"))) >= 65:
    return f"{label}: complete already"
  full = {} if env is None else ON | {f"WIRECAT_EXPERIMENT_RERANK_{k}": v for k, v in env.items()}
  with (HERE / "out" / f"{label}.log").open("w") as log:
    code = subprocess.run([sys.executable, "-I", str(HERE / "pages.py"), label, command, json.dumps(full)],
                          stdout=log, stderr=subprocess.STDOUT).returncode
  return f"{label}: exit {code}"


if __name__ == "__main__":
  plan = json.loads(Path(sys.argv[1]).read_text())
  with ThreadPoolExecutor(2) as pool:
    for line in pool.map(one, plan):
      print(line, flush=True)
