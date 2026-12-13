"""Full-run statistics, counts only: exact McNemar wcat-b vs qmd-md (both judges correct) on the old and the new keys,
tokens per correct answer, memory calls and seconds per row, over all 79 questions.

  $WCAT_REAL_R1_DIR/wcatbench/.venv/bin/python -I stats.py
"""
import csv
import json
import os
import statistics
from math import comb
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


def correct(folder: str) -> dict[tuple[str, str], bool]:
  by = {(v["judge"], v["question"], v["row"]): v["verdict"] for v in csv.DictReader((RUN / folder / "verdicts.csv").open())}
  return {(q, r): by[("claude", q, r)] == by[("gpt", q, r)] == "correct" for (_, q, r) in by}


def mcnemar(ok: dict, questions: list[str], a: str, b: str) -> dict:
  only_a = sum(ok[(q, a)] and not ok[(q, b)] for q in questions)
  only_b = sum(ok[(q, b)] and not ok[(q, a)] for q in questions)
  n = only_a + only_b
  p = min(1.0, 2 * sum(comb(n, k) for k in range(min(only_a, only_b) + 1)) / 2 ** n) if n else 1.0
  return {f"only_{a}": only_a, f"only_{b}": only_b, "both": sum(ok[(q, a)] and ok[(q, b)] for q in questions),
          "neither": sum(not ok[(q, a)] and not ok[(q, b)] for q in questions), "exact_p_two_sided": round(p, 3)}


def main() -> None:
  questions = [*json.loads(KEYS.read_text()), *json.loads(UNANS.read_text())]
  out: dict = {"questions": len(questions)}
  oks = {name: correct(folder) for name, folder in FOLDERS.items()}
  out["mcnemar_wcat_vs_qmd"] = {name: mcnemar(ok, questions, "wcat-b", "qmd-md") for name, ok in oks.items()}
  rows = {}
  for row in ROWS:
    results = [json.loads((RUN / "trials" / row / q / "result.json").read_text()) for q in questions]
    tin = sum(r["usage"]["input_tokens"] for r in results)
    tout = sum(r["usage"]["output_tokens"] for r in results)
    calls = [r["calls"]["counted"] for r in results]
    secs = [r["seconds"] for r in results]
    mem = [sum(r.get("memory_seconds") or []) for r in results]
    rows[row] = {
      "input_tokens_total": tin, "output_tokens_total": tout, "input_tokens_mean": round(tin / len(results)),
      "input_tokens_per_correct": {n: round(tin / sum(ok[(q, row)] for q in questions)) for n, ok in oks.items()},
      "memory_calls_total": sum(calls), "memory_calls_mean": round(sum(calls) / len(calls), 1),
      "memory_calls_median": statistics.median(calls),
      "session_seconds_mean": round(statistics.mean(secs), 1), "session_seconds_median": round(statistics.median(secs), 1),
      "memory_seconds_mean": round(statistics.mean(mem), 1), "memory_seconds_median": round(statistics.median(mem), 1),
      "valid_or_counted": sum(bool(r.get("valid") or r.get("counted_by_owner")) for r in results),
    }
  out["rows"] = rows
  out["token_ratio_qmd_over_wcat"] = round(rows["qmd-md"]["input_tokens_total"] / rows["wcat-b"]["input_tokens_total"], 2)
  print(json.dumps(out, indent=1))


main()
