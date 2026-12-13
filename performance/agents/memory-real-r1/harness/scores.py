"""Full-run scores per row with the old keys (judging-oldkeys) and the new keys (judging-newkeys, NEED-28 A): both
judges correct, either judge correct, splits, per question set, over all 79 questions. Counts only.

  $WCAT_REAL_R1_DIR/wcatbench/.venv/bin/python -I scores.py
"""
import csv
import json
import os
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
RUN = ROOT / "runs/full/full-run"
KEYS = ROOT / "keys.json"
UNANS = ROOT / "unans.json"
ROWS = ("wcat-b", "qmd-md", "ceiling")
# "new keys, before the rule fix": the first re-judge, before BUG-1/BUG-2 (2026-12-09 evening); kept for comparison.
FOLDERS = {"old keys": "judging-oldkeys", "new keys, before the rule fix": "judging-newkeys-pre-rulefix",
           "new keys, before the fairness fix": "judging-newkeys-pre-fairness",
           "new keys, before the first-person rule": "judging-newkeys-pre-firstperson",
           "new keys, before the owner's rulings": "judging-newkeys-pre-owner-rules",
           "new keys, before the checklist thresholds": "judging-newkeys-pre-thresholds",
           "new keys, before the 50% wording": "judging-newkeys-pre-wording",
           "new keys, before the scope trim": "judging-newkeys-pre-scope",
           "new keys": "judging-newkeys"}


def table(folder: str, sets: dict[str, str]) -> dict:
  rows = list(csv.DictReader((RUN / folder / "verdicts.csv").open()))
  by = {(v["judge"], v["question"], v["row"]): v["verdict"] for v in rows}
  questions = sorted({v["question"] for v in rows})
  out: dict[str, Counter] = defaultdict(Counter)
  per_set: dict[str, Counter] = defaultdict(Counter)
  for q in questions:
    for r in ROWS:
      a, b = by.get(("claude", q, r)), by.get(("gpt", q, r))
      if a is None or b is None:
        out[r]["missing_verdict"] += 1
        continue
      out[r]["sessions"] += 1
      out[r]["both_correct"] += a == b == "correct"
      out[r]["either_correct"] += "correct" in (a, b)
      out[r]["split"] += (a == "correct") != (b == "correct")
      per_set[f"{r} / {sets[q]}"]["sessions"] += 1
      per_set[f"{r} / {sets[q]}"]["both_correct"] += a == b == "correct"
  return {"questions": len(questions), "rows": {r: dict(out[r]) for r in ROWS},
          "per_set": {k: dict(v) for k, v in sorted(per_set.items())}}


def main() -> None:
  sets = {q: v.get("set", "unans") for q, v in (json.loads(KEYS.read_text()) | json.loads(UNANS.read_text())).items()}
  for q, v in json.loads(UNANS.read_text()).items():
    sets[q] = "unans"
  print(json.dumps({name: table(folder, sets) for name, folder in FOLDERS.items() if (RUN / folder).exists()}, indent=1))


main()
