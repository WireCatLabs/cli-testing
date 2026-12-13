"""Hint adoption retest (2026-12-13): verdicts, input and McNemar for arm A (current) against arm B (fold with fixed
hints), paired by (question, session). Ids and verdict letters only.

  python3 -I adopt_table.py
"""
import csv
import json
import os
from math import comb
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
ORDER = ["H8", "F14", "11", "F3", "H20", "N8", "12"]
LETTER = {"correct": "R", "partial": "P", "wrong": "W", "no_data": "N"}


def verdicts(run: str) -> dict:
  path = ROOT / "runs/full" / run / "judging-newkeys/verdicts.csv"
  out = {}
  if path.exists():
    for r in csv.DictReader(path.open()):
      out.setdefault(r["question"], {})[r["judge"]] = LETTER.get(r["verdict"], "?")
  return out


def result(run: str, qid: str) -> dict | None:
  path = ROOT / "runs/full" / run / "trials/wcat-b" / qid / "result.json"
  return json.loads(path.read_text()) if path.exists() else None


def mcnemar(b: int, c: int) -> float:
  n = b + c
  if n == 0:
    return 1.0
  tail = sum(comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n
  return min(1.0, 2 * tail)


def main() -> None:
  print("| Q | s | A (C/G) | B (C/G) | A input | B input | A calls | B calls |")
  print("|---|---:|---|---|---:|---:|---:|---:|")
  pairs = []
  for s in (1, 2):
    va, vb = verdicts(f"adopt-a{s}"), verdicts(f"adopt-b{s}")
    for q in ORDER:
      ra, rb = result(f"adopt-a{s}", q), result(f"adopt-b{s}", q)
      if not ra or not rb:
        continue
      a = va.get(q, {})
      b = vb.get(q, {})
      ca, cb = a.get("claude", "?") + a.get("gpt", "?"), b.get("claude", "?") + b.get("gpt", "?")
      pairs.append((q, s, ca, cb, ra["usage"]["input_tokens"], rb["usage"]["input_tokens"]))
      print(f"| {q} | {s} | {ca} | {cb} | {ra['usage']['input_tokens'] / 1000:.1f}k | "
            f"{rb['usage']['input_tokens'] / 1000:.1f}k | {ra['calls']['counted']} | {rb['calls']['counted']} |")
  both = lambda v: v == "RR"  # noqa: E731
  either = lambda v: "R" in v  # noqa: E731
  for name, test in (("both judges correct", both), ("either judge correct", either)):
    a = sum(test(p[2]) for p in pairs)
    b = sum(test(p[3]) for p in pairs)
    only_a = sum(test(p[2]) and not test(p[3]) for p in pairs)
    only_b = sum(test(p[3]) and not test(p[2]) for p in pairs)
    print(f"{name}: A {a} / {len(pairs)}, B {b} / {len(pairs)}; discordant only A {only_a}, only B {only_b}; "
          f"McNemar exact p = {mcnemar(only_a, only_b):.3f}")
  ia, ib = sum(p[4] for p in pairs), sum(p[5] for p in pairs)
  print(f"input: A {ia} (mean {ia / max(1, len(pairs)):.0f}), B {ib} (mean {ib / max(1, len(pairs)):.0f}), "
        f"pairs {len(pairs)}")


if __name__ == "__main__":
  main()
