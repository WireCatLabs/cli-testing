"""NEED-48 A (2026-12-11): the wcat row rerun on the no-fold build (runs full-r2a and full-r2b, judged with keys-v2 in
judging-newkeys) against stage 2's wcat, qmd and ceiling (runs/full/full-run/judging-newkeys). Counts and question
ids only, never question or answer text.

  python3 -I full_r2_table.py [run,run]        default: full-r2a,full-r2b; questions = those the runs hold

Prints Markdown: totals (both judges correct, either judge), exact McNemar on both-correct (wcat new vs wcat stage 2,
wcat new vs qmd stage 2), input per both-correct answer, per set, and the flips list.
"""
import csv
import json
import os
import sys
from math import comb
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
FULL = ROOT / "runs" / "full"
STAGE2 = FULL / "full-run"
KEYS = json.loads((ROOT / "keys-v2.json").read_text()) | json.loads((ROOT / "unans.json").read_text())
SETS = ("old30", "held20", "fresh15", "unans")
SHORT = {"correct": "R", "wrong": "W", "partial": "P", "abstain": "A", "no_data": "N"}


def verdicts(run: Path, row: str) -> dict[str, dict[str, str]]:
  table = run / "judging-newkeys" / "verdicts.csv"
  out: dict[str, dict[str, str]] = {}
  for r in csv.DictReader(table.open()):
    if r["row"] == row:
      out.setdefault(r["question"], {})[r["judge"]] = r["verdict"]
  return out


def usage(run: Path, row: str, qid: str) -> dict:
  data = json.loads((run / "trials" / row / qid / "result.json").read_text())
  return {"in": (data.get("usage") or {}).get("input_tokens") or 0, "calls": (data.get("calls") or {}).get("counted"),
          "outcome": data.get("outcome"), "leaks": data.get("leaks") or [], "provider": data.get("provider")}


def both(v: dict[str, str]) -> bool:
  return v.get("claude") == v.get("gpt") == "correct"


def either(v: dict[str, str]) -> bool:
  return "correct" in (v.get("claude"), v.get("gpt"))


def mcnemar(a: dict[str, bool], b: dict[str, bool], qs: list[str]) -> str:
  only_a = sum(a[q] and not b[q] for q in qs)
  only_b = sum(b[q] and not a[q] for q in qs)
  n = only_a + only_b
  p = min(1.0, 2 * sum(comb(n, k) for k in range(min(only_a, only_b) + 1)) / 2 ** n) if n else 1.0
  return f"only first {only_a}, only second {only_b}, both {sum(a[q] and b[q] for q in qs)}, " \
         f"neither {sum(not a[q] and not b[q] for q in qs)}, exact p = {p:.3f}"


def main() -> None:
  runs = [FULL / name for name in (sys.argv[1] if len(sys.argv) > 1 else "full-r2a,full-r2b").split(",")]
  new: dict[str, dict[str, str]] = {}
  new_use: dict[str, dict] = {}
  for run in runs:
    if not (run / "judging-newkeys" / "verdicts.csv").exists():
      continue
    for qid, v in verdicts(run, "wcat-b").items():
      new[qid] = v
      new_use[qid] = usage(run, "wcat-b", qid)
  qs = sorted(new, key=lambda q: (SETS.index(KEYS[q]["set"]), q))
  cols = {"wcat new": new, "wcat s2": verdicts(STAGE2, "wcat-b"), "qmd s2": verdicts(STAGE2, "qmd-md"),
          "ceiling s2": verdicts(STAGE2, "ceiling")}
  use = {"wcat new": new_use, **{name: {q: usage(STAGE2, row, q) for q in qs}
                                 for name, row in (("wcat s2", "wcat-b"), ("qmd s2", "qmd-md"), ("ceiling s2", "ceiling"))}}
  ok = {name: {q: both(col.get(q, {})) for q in qs} for name, col in cols.items()}
  ok_either = {name: {q: either(col.get(q, {})) for q in qs} for name, col in cols.items()}

  print(f"Questions: {len(qs)}\n")
  print("| Row | both correct | either correct | input total | input mean | input per both-correct | calls mean |")
  print("|---|---:|---:|---:|---:|---:|---:|")
  for name in cols:
    tin = sum(use[name][q]["in"] for q in qs)
    good = sum(ok[name].values())
    calls = [use[name][q]["calls"] or 0 for q in qs]
    print(f"| {name} | {good} | {sum(ok_either[name].values())} | {tin:,} | {round(tin / len(qs)):,} | "
          f"{(f'{round(tin / good):,}' if good else '-')} | {sum(calls) / len(calls):.1f} |")

  print("\n| Set | n | wcat new | wcat s2 | qmd s2 | ceiling s2 | wcat new either | wcat s2 either |")
  print("|---|---:|---:|---:|---:|---:|---:|---:|")
  for name_set in SETS:
    in_set = [q for q in qs if KEYS[q]["set"] == name_set]
    if in_set:
      cells = " | ".join(str(sum(ok[name][q] for q in in_set)) for name in cols)
      print(f"| {name_set} | {len(in_set)} | {cells} | {sum(ok_either['wcat new'][q] for q in in_set)} | "
            f"{sum(ok_either['wcat s2'][q] for q in in_set)} |")

  print(f"\n- McNemar wcat new vs wcat s2 (both correct): {mcnemar(ok['wcat new'], ok['wcat s2'], qs)}")
  print(f"- McNemar wcat new vs qmd s2 (both correct): {mcnemar(ok['wcat new'], ok['qmd s2'], qs)}")
  print(f"- McNemar wcat s2 vs qmd s2 on these questions: {mcnemar(ok['wcat s2'], ok['qmd s2'], qs)}")
  leaks = [q for q in qs if new_use[q]["leaks"]]
  bad = [q for q in qs if new_use[q]["outcome"] != "completed"]
  providers = sorted({str(new_use[q]["provider"]) for q in qs})
  print(f"- wcat new: leak flags {leaks or 'none'}; outcome not completed {bad or 'none'}; providers {providers}")

  print("\n| Q | set | wcat new (C/G) | wcat s2 | qmd s2 | ceiling s2 | new input | s2 input | new calls | flip |")
  print("|---|---|---|---|---|---|---:|---:|---:|---|")
  for q in qs:
    cell = {name: "".join(SHORT.get(cols[name].get(q, {}).get(j, ""), "-") for j in ("claude", "gpt")) for name in cols}
    flip = "gain" if ok["wcat new"][q] and not ok["wcat s2"][q] else (
      "loss" if ok["wcat s2"][q] and not ok["wcat new"][q] else "")
    print(f"| {q} | {KEYS[q]['set']} | {cell['wcat new']} | {cell['wcat s2']} | {cell['qmd s2']} | "
          f"{cell['ceiling s2']} | {new_use[q]['in']:,} | {use['wcat s2'][q]['in']:,} | {new_use[q]['calls']} | {flip} |")


if __name__ == "__main__":
  main()
