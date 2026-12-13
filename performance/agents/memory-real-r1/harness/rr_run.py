"""NEED-65 A (2026-12-13): the reranker A/B on the 26 questions whose agent page changed in the free page check
(PILOT.md "NEED-64 B"). One session per arm per question, the two arms of a question side by side (2 at a time; the
provider benchmark runs in parallel). Both arms run the same prefix with the reranker model, its engines and the
native runtime inside the WireCat folder; only `WIRECAT_EXPERIMENT_RERANK=1` differs. Runs runs/full/rr-<arm>
through pilot.py (finished sessions are reused on a restart). Codex only: a 429 stops the run, no switch to Claude.

Before each pair it sums the input of every finished session and stops when spent + this pair's estimate (full-r2's
input for the question x the ratio seen so far, at least 1.2) would reach 3M; after each pair it stops on a harness
error or a leak flag. It waits while less than 8 GB of memory is available. Prints totals only, never an answer.

  python3 -I rr_run.py            all 26
  python3 -I rr_run.py H10        the canary: one question, the arms one after the other
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
PYTHON = ROOT / "wcatbench" / ".venv" / "bin" / "python"
PILOT = HERE / "pilot.py"
LOG = ROOT / "rr-run.log"
R2_INPUTS = Path(os.environ["WCAT_REAL_R1_SCRATCH"]) / "r2-inputs.json"
PREFIX = ROOT / "tools" / "wcat-fold-f710a2c-c016a8d-reused"
REPOS = {"cli-core": f"{os.environ['WCAT_REPOS_DIR']}/cli-core-wt-rerank", "wirecat": "/nonexistent/wirecat",
         "tg-cli": "/nonexistent/tg-cli"}
STATE = Path(os.environ["WCAT_AUDIT_STORE"]) / "wirecat-state"
OVERLAYS = [
  [str(STATE / "models/text/mmarco"), "models/text/mmarco"],
  [str(STATE / "engines/@wirecat"), "engines/@wirecat"],
  [str(STATE / "engines/@huggingface"), "engines/@huggingface"],
  [str(STATE / "models/runtime/onnxruntime-1.30.0-linux-x64"), "models/runtime/onnxruntime-1.30.0-linux-x64"],
]
ARMS = {"off": {}, "on": {"WIRECAT_EXPERIMENT_RERANK": "1"}}
STOP_INPUT = 3_000_000
MIN_RATIO = 1.2
MIN_FREE_GB = 8
# The page check's 26 (rr0-page vs rr1-page, F8 counted from its grouped page); H10 first, as the canary.
QUESTIONS = ["H10", "16", "N4", "8", "11", "14", "N1", "1", "4", "13", "15", "17", "N12", "N13", "F3", "F8", "F10",
             "F11", "F13", "F14", "H1", "H4", "H7", "H8", "H16", "H17"]


def trials(arm: str) -> Path:
  return ROOT / "runs" / "full" / f"rr-{arm}" / "trials" / "wcat-b"


def finished() -> dict:
  done = {}
  for arm in ARMS:
    folder = trials(arm)
    for result in folder.glob("*/result.json") if folder.exists() else ():
      if "." not in result.parent.name:
        done[(arm, result.parent.name)] = json.loads(result.read_text())
  return done


def spent(done: dict) -> int:
  return sum(r["usage"]["input_tokens"] or 0 for r in done.values())


def available_gb() -> float:
  for line in Path("/proc/meminfo").read_text().splitlines():
    if line.startswith("MemAvailable:"):
      return int(line.split()[1]) / 1024 / 1024
  return 0.0


def session(arm: str, qid: str, log) -> subprocess.Popen:
  env = {**os.environ, "WCAT_REAL_PREFIX": str(PREFIX), "WCAT_FOLD_REPOS": json.dumps(REPOS),
         "WCAT_REAL_CODEX_ONLY": "1", "WCAT_REAL_EXTRA_OVERLAYS": json.dumps(OVERLAYS),
         "WCAT_REAL_EXTRA_ENV": json.dumps(ARMS[arm])}
  return subprocess.Popen([str(PYTHON), "-I", str(PILOT), "full", f"rr-{arm}", qid, "wcat-b"],
                          cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)


def main() -> None:
  only = sys.argv[1].split(",") if len(sys.argv) > 1 else None
  estimate = {q: n for q, (n, _) in json.loads(R2_INPUTS.read_text()).items()}
  print(f"log: {LOG}", flush=True)
  for qid in only or QUESTIONS:
    done = finished()
    todo = [arm for arm in ARMS if done.get((arm, qid), {}).get("outcome") != "completed"]
    if not todo:
      continue
    estimate_done = sum(estimate[q] for (_, q) in done)
    ratio = max(MIN_RATIO, spent(done) / estimate_done) if done else MIN_RATIO
    projected = spent(done) + ratio * estimate[qid] * len(todo)
    if projected >= STOP_INPUT:
      print(f"STOP before {qid}: input {spent(done)} + {len(todo)} x {estimate[qid]} at {ratio:.2f} = "
            f"{projected:.0f} >= {STOP_INPUT}", flush=True)
      sys.exit(2)
    while available_gb() < MIN_FREE_GB:
      print(f"waiting: {available_gb():.1f} GB available", flush=True)
      time.sleep(60)
    print(f"{qid} arms {todo}: input so far {spent(done)}, projected {projected:.0f}", flush=True)
    codes = {}
    with LOG.open("a") as log:
      if only:
        for arm in todo:
          codes[arm] = session(arm, qid, log).wait()
      else:
        procs = []
        for arm in todo:
          procs.append((arm, session(arm, qid, log)))
          time.sleep(5)
        codes = {arm: p.wait() for arm, p in procs}
    done = finished()
    bad = [f"{arm} {qid}: outcome={done.get((arm, qid), {}).get('outcome')} "
           f"leaks={done.get((arm, qid), {}).get('leaks')}" for arm in todo
           if done.get((arm, qid), {}).get("outcome") != "completed" or done.get((arm, qid), {}).get("leaks")]
    if any(codes.values()) or bad:
      print(f"STOP: pilot exits {codes}; {bad}", flush=True)
      sys.exit(3)
    for arm in todo:
      r = done[(arm, qid)]
      print(f"  {arm} {qid}: input {r['usage']['input_tokens']} calls {r['calls']['counted']} "
            f"provider {r['provider']}/{r['model']}", flush=True)
  done = finished()
  print(f"all done: {len(done)} sessions, input {spent(done)}", flush=True)


if __name__ == "__main__":
  main()
