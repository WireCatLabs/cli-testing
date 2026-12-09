"""Recounts every number on this page from a private run folder: correct answers per row with the original and the
extended keys, exact McNemar wcat vs qmd, tokens per correct answer, memory calls and seconds per row.

  python3 -I count.py <run folder> <question ids file>

<run folder> holds trials/<row>/<question>/result.json and judging-oldkeys/ and judging-newkeys/ with verdicts.csv
(judge, question, row, agent, verdict). <question ids file> is a JSON list of the question ids. A session is correct
when both judges say "correct". Output: counts only.
"""
import csv
import json
import statistics
import sys
from math import comb
from pathlib import Path

ROWS = ("wcat-b", "qmd-md", "ceiling")
KEYS = {"original keys": "judging-oldkeys", "extended keys": "judging-newkeys"}


def verdicts(run: Path, folder: str) -> dict[tuple[str, str, str], str]:
  rows = csv.DictReader((run / folder / "verdicts.csv").open())
  return {(v["judge"], v["question"], v["row"]): v["verdict"] for v in rows}


def mcnemar(right: dict, questions: list[str]) -> dict:
  only_wcat = sum(right[(q, "wcat-b")] and not right[(q, "qmd-md")] for q in questions)
  only_qmd = sum(right[(q, "qmd-md")] and not right[(q, "wcat-b")] for q in questions)
  n = only_wcat + only_qmd
  tail = sum(comb(n, k) for k in range(min(only_wcat, only_qmd) + 1)) / 2**n if n else 0.5
  return {"only_wcat": only_wcat, "only_qmd": only_qmd, "exact_p_two_sided": round(min(1.0, 2 * tail), 3)}


def main() -> None:
  run, questions = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
  out: dict = {"questions": len(questions), "keys": {}, "rows": {}}
  correct_counts: dict[str, dict[str, int]] = {}
  for name, folder in KEYS.items():
    by = verdicts(run, folder)
    right = {(q, r): by[("claude", q, r)] == by[("gpt", q, r)] == "correct" for q in questions for r in ROWS}
    either = {(q, r): "correct" in (by[("claude", q, r)], by[("gpt", q, r)]) for q in questions for r in ROWS}
    correct_counts[name] = {r: sum(right[(q, r)] for q in questions) for r in ROWS}
    out["keys"][name] = {
      "both_judges_correct": correct_counts[name],
      "either_judge_correct": {r: sum(either[(q, r)] for q in questions) for r in ROWS},
      "mcnemar_wcat_vs_qmd": mcnemar(right, questions),
    }
  for row in ROWS:
    results = [json.loads((run / "trials" / row / q / "result.json").read_text()) for q in questions]
    tokens = sum(r["usage"]["input_tokens"] for r in results)
    calls = [r["calls"]["counted"] for r in results]
    seconds = [r["seconds"] for r in results]
    memory_seconds = [sum(r.get("memory_seconds") or []) for r in results]
    out["rows"][row] = {
      "input_tokens_mean": round(tokens / len(results)),
      "input_tokens_per_correct": {k: round(tokens / v[row]) for k, v in correct_counts.items()},
      "memory_calls_mean": round(statistics.mean(calls), 1), "memory_calls_median": statistics.median(calls),
      "session_seconds_mean": round(statistics.mean(seconds), 1),
      "session_seconds_median": round(statistics.median(seconds), 1),
      "memory_seconds_mean": round(statistics.mean(memory_seconds), 1),
    }
  print(json.dumps(out, indent=1))


main()
