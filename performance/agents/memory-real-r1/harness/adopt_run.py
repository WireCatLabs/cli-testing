"""Hint adoption retest (2026-12-13): the 7 questions of r9 / r10, 2 sessions per arm per question, arms run as
pairs (question, session number) side by side, so 2 sessions at a time. Arm A = the current build, arm B = the fold
with the fixed hints. Runs runs/full/adopt-<arm><session> through pilot.py (finished sessions are reused on a restart).

Before each pair it sums the input of every finished session and stops when spent + this pair's estimate (r10's
input per question x the ratio seen so far) would reach the owner's 2M line; after each pair it stops on a harness
error or a leak flag. It waits while less than 8 GB of memory is available. Prints totals only, never an answer.

  python3 -I adopt_run.py
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
PYTHON = ROOT / "wcatbench" / ".venv" / "bin" / "python"
PILOT = Path(__file__).resolve().parent / "pilot.py"
LOG = ROOT / "adopt-run.log"
PREFIXES = json.loads(os.environ["ADOPT_PREFIXES"])  # {"a": "<prefix>", "b": "<prefix>"}
REPOS = json.loads(os.environ["ADOPT_REPOS"])  # {"a": {...fold_gate REPOS...}, "b": {...}}
STOP_INPUT = 2_000_000
MIN_FREE_GB = 8
# fold-r10's input per question (the no-fold build with the same agent and model): the estimate for either arm.
R10_INPUT = json.loads(Path(os.environ["WCAT_R10_INPUTS"]).read_text())
ORDER = ["H8", "F14", "11", "F3", "H20", "N8", "12"]
PAIRS = [(s, q) for s in (1, 2) for q in ORDER]


def trials(arm: str, session: int) -> Path:
  return ROOT / "runs" / "full" / f"adopt-{arm}{session}" / "trials" / "wcat-b"


def finished() -> dict:
  done = {}
  for arm in PREFIXES:
    for session in (1, 2):
      folder = trials(arm, session)
      for result in folder.glob("*/result.json") if folder.exists() else ():
        if "." not in result.parent.name:
          done[(arm, session, result.parent.name)] = json.loads(result.read_text())
  return done


def spent(done: dict) -> int:
  return sum(r["usage"]["input_tokens"] or 0 for r in done.values())


def available_gb() -> float:
  for line in Path("/proc/meminfo").read_text().splitlines():
    if line.startswith("MemAvailable:"):
      return int(line.split()[1]) / 1024 / 1024
  return 0.0


def main() -> None:
  print(f"log: {LOG}", flush=True)
  for session, qid in PAIRS:
    done = finished()
    todo = [arm for arm in PREFIXES if done.get((arm, session, qid), {}).get("outcome") != "completed"]
    if not todo:
      continue
    estimate_done = sum(R10_INPUT[q] for (_, _, q) in done)
    ratio = max(1.0, spent(done) / estimate_done) if done else 1.0
    projected = spent(done) + ratio * R10_INPUT[qid] * len(todo)
    if projected >= STOP_INPUT:
      print(f"STOP before session {session} {qid}: input {spent(done)} + {len(todo)} x {R10_INPUT[qid]} at "
            f"{ratio:.2f} = {projected:.0f} >= {STOP_INPUT}", flush=True)
      sys.exit(2)
    while available_gb() < MIN_FREE_GB:
      print(f"waiting: {available_gb():.1f} GB available", flush=True)
      time.sleep(60)
    print(f"pair session {session} {qid} arms {todo}: input so far {spent(done)}, projected {projected:.0f}",
          flush=True)
    procs = []
    with LOG.open("a") as log:
      for arm in todo:
        env = {**os.environ, "WCAT_REAL_PREFIX": PREFIXES[arm], "WCAT_FOLD_REPOS": json.dumps(REPOS[arm]),
               "WCAT_REAL_CODEX_ONLY": "1"}
        procs.append((arm, subprocess.Popen(
          [str(PYTHON), "-I", str(PILOT), "full", f"adopt-{arm}{session}", qid, "wcat-b"],
          cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)))
        time.sleep(5)
      codes = {arm: p.wait() for arm, p in procs}
    done = finished()
    bad = [f"{arm}{session} {qid}: outcome={done.get((arm, session, qid), {}).get('outcome')} "
           f"leaks={done.get((arm, session, qid), {}).get('leaks')}" for arm in todo
           if done.get((arm, session, qid), {}).get("outcome") != "completed"
           or done.get((arm, session, qid), {}).get("leaks")]
    if any(codes.values()) or bad:
      print(f"STOP: pilot exits {codes}; {bad}", flush=True)
      sys.exit(3)
    for arm in todo:
      r = done[(arm, session, qid)]
      print(f"  {arm}{session} {qid}: input {r['usage']['input_tokens']} calls {r['calls']['counted']} "
            f"provider {r['provider']}", flush=True)
  done = finished()
  print(f"all done: {len(done)} sessions, input {spent(done)}", flush=True)


if __name__ == "__main__":
  main()
