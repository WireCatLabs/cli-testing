"""W4 refinement: the small question set, by a rule written before any variant session.

  python3 -I w4_pick.py      writes w4-picks.json (ids, counts and mean input only)

Sessions counted: every judged wcat-b session of the control-like and NEVER-text runs (RUNS), any build. A session
fails when the two judges do not both say correct. Per type a–d: one hard question (the highest fail share, then more
sessions, then lower mean input) and one easy guard (no failure in at least 2 sessions, lowest mean input). Type d
also gets the question W4 lost in the batches (the target of the "open the conversation" hypothesis). Type e: the
cheapest unanswerable question that failed at least once (the dearest ones cost 300k+ a session; changed before any
variant session). Mean input feeds the estimate only.
"""
BATCH_LOSS = "5"
import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("WCAT_REAL_R1_DIR") or Path(__file__).resolve().parent)
TYPES = json.loads((ROOT / "w4-types.json").read_text())
OUT = ROOT / "w4-picks.json"
RUNS = ["full-r2a", "full-r2b", "p1-r1", "adopt-a1", "adopt-a2", "adopt-b1", "adopt-b2", "rr-off", "rr-on",
        "rr2-off-1", "rr2-off-2", "rr2-carry-1", "rr2-carry-2", "rr2-keep3-1", "rr2-keep3-2",
        "sv1-C-s1", "sv1-C-s2", "sv1-V2-s1", "sv1-V2-s2", "sv2-V2-s1", "sv2-V2-s2", "sv2-W2-s1", "sv2-W2-s2",
        "sv2-W4-s1", "sv2-W4-s2", "svb1-C-s1", "svb1-W4-s1", "svb2-C-s1", "svb2-W4-s1"]


def stats() -> dict:
  out: dict = {}
  for run in RUNS:
    path = ROOT / "runs/full" / run / "judging-newkeys/verdicts.csv"
    if not path.exists():
      continue
    by_q: dict = {}
    for r in csv.DictReader(path.open()):
      if r["row"] == "wcat-b":
        by_q.setdefault(r["question"], {})[r["judge"]] = r["verdict"]
    for q, v in by_q.items():
      res = ROOT / "runs/full" / run / "trials/wcat-b" / q / "result.json"
      if q not in TYPES or not res.exists():
        continue
      s = out.setdefault(q, {"n": 0, "fail": 0, "input": 0})
      s["n"] += 1
      s["fail"] += not (v.get("claude") == v.get("gpt") == "correct")
      s["input"] += json.loads(res.read_text())["usage"]["input_tokens"] or 0
  return out


def main() -> None:
  s = stats()
  mean = {q: x["input"] / x["n"] for q, x in s.items()}
  share = {q: x["fail"] / x["n"] for q, x in s.items()}
  picks = {}
  for t in "abcde":
    pool = [q for q in s if TYPES[q] == t]
    if t == "e":
      picks[t] = [min((q for q in pool if s[q]["fail"]), key=lambda q: mean[q])]
      continue
    picks[t] = [sorted(pool, key=lambda q: (-share[q], -s[q]["n"], mean[q]))[0]]
    if t == "d" and BATCH_LOSS not in picks[t]:
      picks[t].append(BATCH_LOSS)
    if t != "e":
      easy = sorted((q for q in pool if s[q]["fail"] == 0 and s[q]["n"] >= 2), key=lambda q: mean[q])
      picks[t].append(easy[0])
  questions = [q for t in "abcde" for q in picks[t]]
  OUT.write_text(json.dumps({"picks": picks, "questions": questions, "mean_input": {q: mean[q] for q in questions},
                             "fail": {q: f"{s[q]['fail']}/{s[q]['n']}" for q in questions}}, indent=1))
  for t in "abcde":
    print(t, [(q, f"fail {s[q]['fail']}/{s[q]['n']}", f"{mean[q] / 1000:.0f}k") for q in picks[t]])


def round_y() -> None:
  """NEED-79 A (2026-12-14): round x's 10 questions plus the 2 hardest period questions not in it, by the same rule."""
  s = stats()
  x = json.loads(OUT.read_text())
  share = {q: v["fail"] / v["n"] for q, v in s.items()}
  mean = {q: v["input"] / v["n"] for q, v in s.items()}
  extra = sorted((q for q in s if TYPES[q] == "b" and q not in x["questions"]),
                 key=lambda q: (-share[q], -s[q]["n"], mean[q]))[:2]
  questions = x["questions"] + extra
  (ROOT / "w4-picks-y.json").write_text(json.dumps({
    "questions": questions, "added": extra, "mean_input": {q: mean[q] for q in questions},
    "fail": {q: f"{s[q]['fail']}/{s[q]['n']}" for q in questions}}, indent=1))
  print("added", [(q, f"fail {s[q]['fail']}/{s[q]['n']}", f"{mean[q] / 1000:.0f}k") for q in extra])


if __name__ == "__main__":
  round_y() if sys.argv[1:] == ["y"] else main()
