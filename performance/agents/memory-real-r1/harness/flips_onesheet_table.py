"""NEED-50 A (2026-12-11): the 17 flipped questions re-judged with the stage-2 and the new wcat answer on one blinded
sheet (runs/full/flips-onesheet/judging-flips-onesheet; its trials are symlinks to full-run and full-r2a/b). Prints,
ids and verdict letters only: per question the one-sheet verdicts beside the separate-sheet ones, a check that each
sheet's key matches stage 2's sheet, and the corrected 79-question totals with exact McNemar.

  python3 -I flips_onesheet_table.py
"""
import csv
import json
import os
from math import comb
from pathlib import Path

FULL = Path(os.environ["WCAT_REAL_R1_DIR"]) / "runs/full"
ONE = FULL / "flips-onesheet" / "judging-flips-onesheet"
SHORT = {"correct": "R", "wrong": "W", "partial": "P", "no_data": "N"}


def table(path: Path, row: str) -> dict[str, dict[str, str]]:
  out: dict[str, dict[str, str]] = {}
  for r in csv.DictReader(path.open()):
    if r["row"] == row:
      out.setdefault(r["question"], {})[r["judge"]] = r["verdict"]
  return out


def cg(v: dict[str, str]) -> str:
  return SHORT.get(v.get("claude"), "?") + SHORT.get(v.get("gpt"), "?")


def both(v: dict[str, str]) -> bool:
  return v.get("claude") == v.get("gpt") == "correct"


def either(v: dict[str, str]) -> bool:
  return "correct" in (v.get("claude"), v.get("gpt"))


def mcnemar(a: dict[str, bool], b: dict[str, bool]) -> str:
  only_a = sum(a[q] and not b[q] for q in a)
  only_b = sum(b[q] and not a[q] for q in a)
  n = only_a + only_b
  p = min(1.0, 2 * sum(comb(n, k) for k in range(min(only_a, only_b) + 1)) / 2 ** n) if n else 1.0
  return f"only new {only_a}, only old {only_b}, exact p = {p:.3f}"


old_sep = table(FULL / "full-run/judging-newkeys/verdicts.csv", "wcat-b")
new_sep = table(FULL / "full-r2a/judging-newkeys/verdicts.csv", "wcat-b") | \
  table(FULL / "full-r2b/judging-newkeys/verdicts.csv", "wcat-b")
old_one = table(ONE / "verdicts.csv", "wcat-old")
new_one = table(ONE / "verdicts.csv", "wcat-new")
flips = sorted(old_one)

for q in flips:
  a = json.loads((ONE / "sheets" / f"{q}.json").read_text())
  b = json.loads((FULL / "full-run/judging-newkeys/sheets" / f"{q}.json").read_text())
  same = all(a.get(k) == b.get(k) for k in ("asked", "key_note", "key_messages", "no_answer", "trap_messages"))
  assert same, f"{q}: key differs from stage 2's sheet"

print("| Q | old, 3-row sheet (stage 2) | old, one sheet | new, 1-row sheet (r2) | new, one sheet | flip on one sheet |")
print("|---|---|---|---|---|---|")
for q in flips:
  o, n = both(old_one[q]), both(new_one[q])
  flip = "gain" if n and not o else "loss" if o and not n else "none (both)" if o else "none (neither)"
  print(f"| {q} | {cg(old_sep[q])} | {cg(old_one[q])} | {cg(new_sep[q])} | {cg(new_one[q])} | {flip} |")

old_fix = old_sep | old_one
new_fix = new_sep | new_one
qs = sorted(new_sep)
assert len(qs) == 79 and set(qs) == set(old_sep)
for name, col in (("wcat new", new_fix), ("wcat stage 2", old_fix)):
  print(f"- {name}: both correct {sum(both(col[q]) for q in qs)}, either {sum(either(col[q]) for q in qs)}")
print("- McNemar (both correct), corrected:", mcnemar({q: both(new_fix[q]) for q in qs},
                                                  {q: both(old_fix[q]) for q in qs}))
print("- McNemar (either judge), corrected:", mcnemar({q: either(new_fix[q]) for q in qs},
                                                   {q: either(old_fix[q]) for q in qs}))
