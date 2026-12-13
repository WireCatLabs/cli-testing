"""NEED-54 A, leg 1: the P1-P9 build (prefix wcat-fold-1cf63e4-bc65b18-reused) on the 13 targets and the 10 drawn
questions, in batches of 4 through pilot.py (run runs/full/p1-r1; finished sessions are reused on a restart). Before
each batch it sums the input of every finished session and stops at the owner's 2.5M line; after each batch it stops
on a harness error or a leak flag. Prints totals only, never an answer.

  python3 -I p1_leg1.py
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
PREFIX = ROOT / "tools" / "wcat-fold-1cf63e4-bc65b18-reused"
PYTHON = ROOT / "wcatbench" / ".venv" / "bin" / "python"
PILOT = Path(__file__).resolve().parent / "pilot.py"
RUN = ROOT / "runs" / "full" / "p1-r1"
TRIALS = RUN / "trials" / "wcat-b"
LOG = ROOT / "p1-r1.log"
STOP_INPUT = 2_500_000
# full-r2's input per question (scratchpad r2-inputs.json): a batch starts only if what is spent plus this batch at
# the ratio seen so far stays under the line, since input is known only when a session ends.
R2_INPUTS = Path(os.environ["WCAT_REAL_R1_SCRATCH"]) / "r2-inputs.json"
R2_INPUT = {q: n for q, (n, _) in json.loads(R2_INPUTS.read_text()).items()}
# The drawn 10 first (cheap, and they carry the not-worse gate), then the targets; the costliest no-answer ones last,
# one at a time so the stop can fall between them.
BATCHES = [
  ["N13", "2", "H2", "H1"],
  ["H10", "U6", "F4", "N5"],
  ["H13", "U8", "1", "5"],
  ["6", "11", "12", "13"],
  ["H20", "N9", "U4", "U2"],
  ["U7"],
  ["U9"],
  ["U10"],
]


def finished() -> dict:
  done = {}
  for result in TRIALS.glob("*/result.json") if TRIALS.exists() else ():
    if "." in result.parent.name:
      continue
    done[result.parent.name] = json.loads(result.read_text())
  return done


def spent(done: dict) -> int:
  return sum(r["usage"]["input_tokens"] or 0 for r in done.values())


def problems(done: dict) -> list[str]:
  return [f"{q}: outcome={r['outcome']} leaks={r.get('leaks')}" for q, r in done.items()
          if r["outcome"] != "completed" or r.get("leaks")]


def main() -> None:
  print(f"log: {LOG}", flush=True)
  env = {**os.environ, "WCAT_REAL_PREFIX": str(PREFIX)}
  for batch in BATCHES:
    done = finished()
    todo = [q for q in batch if done.get(q, {}).get("outcome") != "completed"]
    if not todo:
      continue
    ratio = max(1.0, spent(done) / sum(R2_INPUT[q] for q in done)) if done else 1.0
    projected = spent(done) + ratio * sum(R2_INPUT[q] for q in todo)
    if projected >= STOP_INPUT:
      print(f"STOP: input {spent(done)} + {todo} at {ratio:.2f}x full-r2 = {projected:.0f} >= {STOP_INPUT}",
            flush=True)
      sys.exit(2)
    print(f"batch {todo}: input so far {spent(done)}, ratio {ratio:.2f}, projected {projected:.0f}", flush=True)
    with LOG.open("a") as log:
      code = subprocess.run([str(PYTHON), "-I", str(PILOT), "full", "p1-r1", ",".join(todo), "wcat-b"],
                            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
    done = finished()
    bad = problems(done)
    if code != 0 or bad:
      print(f"STOP: pilot exit {code}; {bad}", flush=True)
      sys.exit(3)
    for q in todo:
      r = done[q]
      print(f"  {q}: input {r['usage']['input_tokens']} calls {r['calls']['counted']} provider {r['provider']}",
            flush=True)
  done = finished()
  print(f"all done: {len(done)} sessions, input {spent(done)}", flush=True)


if __name__ == "__main__":
  main()
