"""NEED-71 C (2026-12-13): the paid agent round for the two reranker fixes. Arms "keep top 3" (`PROTECT=3:10`) and
"carry cosines" (`STAGE=cosine`), 2 sessions per question each, on the 17 big-move questions plus N7 and H20; the
control is the earlier switch-off sessions (runs/full/rr-off, page proven equal on 65 of 65) plus new switch-off
sessions for N7 and H20 (2 each). Every arm runs the same prefix (cli-core main 3.21.7 + the experiment, ea3342c)
with the reranker model, its engines and the native runtime inside the WireCat folder; only the variables differ.
Runs runs/full/rr2-<arm>-<n> through pilot.py (finished sessions are reused on a restart). Codex only: a 429 stops
the run, no switch to Claude. At most 2 sessions at a time.

Before each question it sums the input of this study's finished sessions and stops when spent + this question's
estimate (full-r2's input x the ratio seen so far, at least 1.2) would reach 3.7M; after each question it stops on a
harness error or a leak flag. It waits while memory is under 8 GB available or /home under 3 GB free. Prints
totals only, never an answer.

  python3 -I rr2_run.py                 every question
  python3 -I rr2_run.py H10 keep3-1,carry-1   a canary: one question, the named runs one after the other
"""
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path("/home/leemour/.cache/wcat-real-r1")
PYTHON = ROOT / "wcatbench" / ".venv" / "bin" / "python"
PILOT = ROOT / "pilot.py"
LOG = ROOT / "rr2-run.log"
R2_INPUTS = Path("/var/tmp/claude/claude-1000/s/616923935944/scratchpad/r2-inputs.json")
PREFIX = ROOT / "tools" / "wcat-fold-ea3342c-c016a8d-reused"
REPOS = {"cli-core": "/home/leemour/Projects/AI/cli-core-wt-rerank", "wirecat": "/nonexistent/wirecat",
         "tg-cli": "/nonexistent/tg-cli"}
STATE = Path("/var/tmp/wcat-audit/stores/w1x/wirecat-state")
OVERLAYS = [
  [str(STATE / "models/text/mmarco"), "models/text/mmarco"],
  [str(STATE / "engines/@wirecat"), "engines/@wirecat"],
  [str(STATE / "engines/@huggingface"), "engines/@huggingface"],
  [str(STATE / "models/runtime/onnxruntime-1.30.0-linux-x64"), "models/runtime/onnxruntime-1.30.0-linux-x64"],
]
ON = {"WIRECAT_EXPERIMENT_RERANK": "1"}
KEEP3 = ON | {"WIRECAT_EXPERIMENT_RERANK_PROTECT": "3:10"}
CARRY = ON | {"WIRECAT_EXPERIMENT_RERANK_STAGE": "cosine"}
RUNS = {"keep3-1": KEEP3, "keep3-2": KEEP3, "carry-1": CARRY, "carry-2": CARRY, "off-1": {}, "off-2": {}}
STOP_INPUT = 3_700_000
MIN_RATIO = 1.2
MIN_FREE_GB = 8
MIN_DISK_GB = 3
# Switch off vs the current experiment on the agent's page (rr0-page vs rr1-page, fixed scorer): first place, on or
# off the page, or across place 10 changed. Recounted 2026-12-13: 17 (the earlier "16" predates the scorer fix).
BIG = ["H10", "16", "N4", "11", "14", "4", "13", "15", "N12", "N13", "F3", "F10", "F13", "H4", "H7", "H16", "H17"]
NEW = ["N7", "H20"]


def runs_for(qid: str) -> list[str]:
  return [r for r in RUNS if not r.startswith("off")] + (["off-1", "off-2"] if qid in NEW else [])


def trial(run: str, qid: str) -> Path:
  return ROOT / "runs" / "full" / f"rr2-{run}" / "trials" / "wcat-b" / qid / "result.json"


def finished() -> dict:
  done = {}
  for run in RUNS:
    folder = ROOT / "runs" / "full" / f"rr2-{run}" / "trials" / "wcat-b"
    for result in folder.glob("*/result.json") if folder.exists() else ():
      if "." not in result.parent.name:
        done[(run, result.parent.name)] = json.loads(result.read_text())
  return done


def spent(done: dict) -> int:
  return sum(r["usage"]["input_tokens"] or 0 for r in done.values())


def available_gb() -> float:
  for line in Path("/proc/meminfo").read_text().splitlines():
    if line.startswith("MemAvailable:"):
      return int(line.split()[1]) / 1024 / 1024
  return 0.0


def disk_gb() -> float:
  return shutil.disk_usage("/home").free / 1024**3


def session(run: str, qid: str) -> int:
  env = {**os.environ, "WCAT_REAL_PREFIX": str(PREFIX), "WCAT_FOLD_REPOS": json.dumps(REPOS),
         "WCAT_REAL_CODEX_ONLY": "1", "WCAT_REAL_EXTRA_OVERLAYS": json.dumps(OVERLAYS),
         "WCAT_REAL_EXTRA_ENV": json.dumps(RUNS[run])}
  with LOG.open("a") as log:
    return subprocess.run([str(PYTHON), "-I", str(PILOT), "full", f"rr2-{run}", qid, "wcat-b"],
                          cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT).returncode


def wait_resources() -> None:
  while available_gb() < MIN_FREE_GB or disk_gb() < MIN_DISK_GB:
    print(f"waiting: {available_gb():.1f} GB memory, {disk_gb():.1f} GB free on /home", flush=True)
    time.sleep(60)


def main() -> None:
  canary = sys.argv[1:3] if len(sys.argv) > 2 else None
  estimate = {q: n for q, (n, _) in json.loads(R2_INPUTS.read_text()).items()}
  print(f"log: {LOG}", flush=True)
  for qid in [canary[0]] if canary else BIG + NEW:
    done = finished()
    wanted = canary[1].split(",") if canary else runs_for(qid)
    todo = [r for r in wanted if done.get((r, qid), {}).get("outcome") != "completed"]
    if not todo:
      continue
    estimate_done = sum(estimate[q] for (_, q) in done)
    ratio = max(MIN_RATIO, spent(done) / estimate_done) if done else MIN_RATIO
    projected = spent(done) + ratio * estimate[qid] * len(todo)
    if projected >= STOP_INPUT:
      print(f"STOP before {qid}: input {spent(done)} + {len(todo)} x {estimate[qid]} at {ratio:.2f} = "
            f"{projected:.0f} >= {STOP_INPUT}", flush=True)
      sys.exit(2)
    wait_resources()
    print(f"{qid} runs {todo}: input so far {spent(done)}, projected {projected:.0f}", flush=True)
    with ThreadPoolExecutor(1 if canary else 2) as pool:
      # pilot.py rewrites the shared launcher and bin wrappers through one fixed temp name; two starts at once race.
      codes = dict(zip(todo, pool.map(lambda ir: time.sleep(20 * (ir[0] % 2)) or session(ir[1], qid),
                                       enumerate(todo))))
    done = finished()
    bad = [f"{r} {qid}: outcome={done.get((r, qid), {}).get('outcome')} leaks={done.get((r, qid), {}).get('leaks')}"
           for r in todo if done.get((r, qid), {}).get("outcome") != "completed" or done.get((r, qid), {}).get("leaks")]
    if any(codes.values()) or bad:
      print(f"STOP: pilot exits {codes}; {bad}", flush=True)
      sys.exit(3)
    for r in todo:
      res = done[(r, qid)]
      print(f"  {r} {qid}: input {res['usage']['input_tokens']} calls {res['calls']['counted']} "
            f"provider {res['provider']}/{res['model']}", flush=True)
  done = finished()
  print(f"all done: {len(done)} sessions, input {spent(done)}", flush=True)


if __name__ == "__main__":
  main()
