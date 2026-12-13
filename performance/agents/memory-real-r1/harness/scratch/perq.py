import csv
import json
import os
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
RUN = ROOT / "runs" / "full" / "full-run"
ROWS = ("wcat-b", "qmd-md", "ceiling")
keys = json.loads((ROOT / "keys.json").read_text())
unans = json.loads((ROOT / "unans.json").read_text())
fixes = json.loads((ROOT / "key-fixes.json").read_text())


def load(folder):
  by = {(v["judge"], v["question"], v["row"]): v["verdict"] for v in csv.DictReader((RUN / folder / "verdicts.csv").open())}
  return by


old, new = load("judging-oldkeys"), load("judging-newkeys")


def cell(by, q, r):
  a, b = by[("claude", q, r)], by[("gpt", q, r)]
  if a == b == "correct":
    return "✓"
  if "correct" in (a, b):
    return "split"
  return "✗"


print("| # | Question | Set | Wave | wcat | qmd | ceiling | Key changed |")
print("|---:|---|---|---:|---|---|---|---|")
for i, q in enumerate([*keys, *unans], 1):
  s = keys[q].get("set") if q in keys else "unans"
  wave = 1 if i <= 20 else 2
  cells = []
  for r in ROWS:
    o, n = cell(old, q, r), cell(new, q, r)
    cells.append(n if o == n else f"{o} → {n}")
  print(f"| {i} | {q} | {s} | {wave} | {' | '.join(cells)} | {'yes' if q in fixes else ''} |")
print()
print(json.dumps({q: {k: (v if not isinstance(v, (list, dict)) else len(v)) for k, v in f.items()} for q, f in fixes.items()}, indent=1, ensure_ascii=False)[:3000])
