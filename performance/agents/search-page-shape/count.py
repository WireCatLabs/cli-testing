"""Recounts the full rerun's numbers on this page (section 4) from private run folders: both-judges and either-judge
correct per row, input per session and per correct answer, wcat calls, the per-set split and exact McNemar, after the
one-sheet re-judge of the questions whose verdict changed.

  python3 -I count.py <rerun folder>[,...] <published run folder> <one-sheet folder> <sets file>[,...]

A run folder holds trials/<row>/<question>/result.json and judging-newkeys/verdicts.csv (judge, question, row, agent,
verdict). The one-sheet folder holds judging-flips-onesheet/verdicts.csv with rows wcat-old and wcat-new. A sets
file maps question ids to {"set": "<name>"}. Output: counts only, no question ids.
"""
import csv
import json
import sys
from math import comb
from pathlib import Path

PUBLISHED_ROWS = {"wcat, published run": "wcat-b", "qmd, published run": "qmd-md", "grep reference": "ceiling"}


def verdicts(path: Path, row: str) -> dict[str, dict[str, str]]:
  out: dict[str, dict[str, str]] = {}
  for r in csv.DictReader(path.open()):
    if r["row"] == row:
      out.setdefault(r["question"], {})[r["judge"]] = r["verdict"]
  return out


def both(v: dict[str, str]) -> bool:
  return v.get("claude") == v.get("gpt") == "correct"


def either(v: dict[str, str]) -> bool:
  return "correct" in (v.get("claude"), v.get("gpt"))


def mcnemar(a: dict[str, bool], b: dict[str, bool]) -> dict:
  only_a = sum(a[q] and not b[q] for q in a)
  only_b = sum(b[q] and not a[q] for q in a)
  n = only_a + only_b
  p = min(1.0, 2 * sum(comb(n, k) for k in range(min(only_a, only_b) + 1)) / 2**n) if n else 1.0
  return {"only_first": only_a, "only_second": only_b, "exact_p_two_sided": round(p, 3)}


def usage(run: Path, row: str, question: str) -> tuple[int, int]:
  data = json.loads((run / "trials" / row / question / "result.json").read_text())
  return (data.get("usage") or {}).get("input_tokens") or 0, (data.get("calls") or {}).get("counted") or 0


def main() -> None:
  reruns = [Path(p) for p in sys.argv[1].split(",")]
  published, onesheet = Path(sys.argv[2]), Path(sys.argv[3]) / "judging-flips-onesheet" / "verdicts.csv"
  sets = {q: v["set"] for p in sys.argv[4].split(",") for q, v in json.loads(Path(p).read_text()).items()}

  new: dict[str, dict[str, str]] = {}
  use: dict[str, dict[str, tuple[int, int]]] = {"wcat, 20-hit build": {}}
  for run in reruns:
    for q, v in verdicts(run / "judging-newkeys" / "verdicts.csv", "wcat-b").items():
      new[q] = v
      use["wcat, 20-hit build"][q] = usage(run, "wcat-b", q)
  questions = sorted(new)
  cols = {"wcat, 20-hit build": new}
  for name, row in PUBLISHED_ROWS.items():
    cols[name] = verdicts(published / "judging-newkeys" / "verdicts.csv", row)
    use[name] = {q: usage(published, row, q) for q in questions}
  cols["wcat, 20-hit build"] = new | verdicts(onesheet, "wcat-new")
  cols["wcat, published run"] = cols["wcat, published run"] | verdicts(onesheet, "wcat-old")

  out: dict = {"questions": len(questions), "rows": {}, "by_set_both_correct": {}}
  for name, col in cols.items():
    good = sum(both(col[q]) for q in questions)
    tokens = sum(use[name][q][0] for q in questions)
    out["rows"][name] = {
      "both_judges_correct": good, "either_judge_correct": sum(either(col[q]) for q in questions),
      "input_mean": round(tokens / len(questions)), "input_per_both_correct": round(tokens / good) if good else None,
      "calls_mean": round(sum(use[name][q][1] for q in questions) / len(questions), 1),
    }
  for name_set in sorted(set(sets[q] for q in questions)):
    in_set = [q for q in questions if sets[q] == name_set]
    out["by_set_both_correct"][name_set] = {
      "n": len(in_set), **{name: sum(both(cols[name][q]) for q in in_set) for name in cols}}
  new_col, old_col = cols["wcat, 20-hit build"], cols["wcat, published run"]
  out["mcnemar_new_vs_published_both"] = mcnemar({q: both(new_col[q]) for q in questions},
                                                 {q: both(old_col[q]) for q in questions})
  out["mcnemar_new_vs_published_either"] = mcnemar({q: either(new_col[q]) for q in questions},
                                                   {q: either(old_col[q]) for q in questions})
  print(json.dumps(out, indent=2))


if __name__ == "__main__":
  main()
