"""Inside the jail: on/off pairs of `wcat search all` per question in one jail, one warm-up call first, arms in
alternating order. With width 2, each step runs two calls of the same arm at once (two questions), as two agents do.

  python3 -I /opt/rr2/paired_inner.py <label> <width> <reps> <on argv JSON> <off argv JSON> <qid,qid…>

Writes /out/<label>/rows.jsonl (qid, rep, arm, seconds, exit, stderr tail), one row per call, flushed.
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

label, width, reps = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
arms = {"on": json.loads(sys.argv[4]), "off": json.loads(sys.argv[5])}
qids = sys.argv[6].split(",")
questions = {q["qid"]: q["query"] for q in json.loads(Path("/out/questions.json").read_text())}
out = Path("/out") / label
out.mkdir(exist_ok=True)
rows = (out / "rows.jsonl").open("a")
print(f"rows: {out / 'rows.jsonl'}", flush=True)


def argv(arm: str, qid: str) -> list[str]:
  return [questions[qid] if part == "{q}" else part for part in arms[arm]]


def one(arm: str, qid: str, rep: int) -> dict:
  started = time.time()
  proc = subprocess.run(argv(arm, qid), capture_output=True, text=True, timeout=300)
  return {"qid": qid, "rep": rep, "arm": arm, "seconds": round(time.time() - started, 3), "exit": proc.returncode,
          "stdout": proc.stdout, "stderr": proc.stderr[-3000:]}


def batch(arm: str, group: list[str], rep: int) -> None:
  # Each call's own time: waiting on them in turn gave the second the slower one's.
  with ThreadPoolExecutor(len(group)) as pool:
    for row in pool.map(lambda qid: one(arm, qid, rep), group):
      rows.write(json.dumps(row, ensure_ascii=False) + "\n")
  rows.flush()


subprocess.run(argv("off", qids[0]), capture_output=True, timeout=300)
groups = [qids[i:i + width] for i in range(0, len(qids), width)]
for rep in range(1, reps + 1):
  for n, group in enumerate(groups):
    order = ["on", "off"] if (n + rep) % 2 else ["off", "on"]
    for arm in order:
      batch(arm, group, rep)
  print(f"{label}: rep {rep} done", flush=True)
