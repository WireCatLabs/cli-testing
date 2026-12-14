"""W4 batches (NEED-76): running totals over the finished batches, paired with the control. Ids and counts only.

  python3 -I w4_table.py b1[,b2,…]

Per arm: sessions, both judges correct, either judge correct, input. Paired by question: W4 only correct, control
only correct, exact two-sided McNemar p. The stop rule (PILOT): W4 behind the control by 2 or more both-correct.
"""
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sv_table  # noqa: E402

ARMS = ("C", "W4")


def mcnemar(b: int, c: int) -> float:
  n = b + c
  return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n)


def opened(rs: list[dict]) -> str:
  known = [r["adopt"]["moves"]["key_chat_read"] for r in rs if r["adopt"]["moves"]["key_chat_read"] is not None]
  return f"{sum(known)} of {len(known)}"


def main() -> None:
  batches = sys.argv[1].split(",")
  rows = {arm: {} for arm in ARMS}
  for b in batches:
    for arm in ARMS:
      for r in sv_table.arm_rows(b, arm):
        rows[arm][r["q"]] = r | {"batch": b}
  paired = sorted(set(rows["C"]) & set(rows["W4"]))
  print(f"batches {','.join(batches)}: {len(paired)} questions with both arms finished")
  print("| arm | sessions | both judges correct | either judge correct | input total | input mean | thread hint s/n/u |"
        " answer's chat opened |")
  print("|---|---:|---:|---:|---:|---:|---|---:|")
  both = {}
  for arm in ARMS:
    rs = [rows[arm][q] for q in paired]
    both[arm] = sum(r["v"] == "RR" for r in rs)
    total = sum(r["input"] for r in rs)
    print(f"| {arm} | {len(rs)} | {both[arm]} | {sum('R' in r['v'] for r in rs)} | {total} | "
          f"{total / max(1, len(rs)):.0f} | {sv_table.hint_cell(rs, 'thread')} | {opened(rs)} |")
  gain = [q for q in paired if rows["W4"][q]["v"] == "RR" and rows["C"][q]["v"] != "RR"]
  loss = [q for q in paired if rows["C"][q]["v"] == "RR" and rows["W4"][q]["v"] != "RR"]
  print(f"\npaired: W4 only correct {len(gain)} {gain}; control only correct {len(loss)} {loss}; "
        f"exact McNemar p = {mcnemar(len(gain), len(loss)):.3f}")
  gap = both["C"] - both["W4"]
  print("STOP RULE HIT: W4 behind the control by", gap, "both-correct" if gap >= 2 else "", flush=True) \
    if gap >= 2 else print(f"stop rule: not hit (W4 minus control = {-gap:+d})")
  print("\nper question (C/G letters): " + "; ".join(
    f"{q} C {rows['C'][q]['v']} W4 {rows['W4'][q]['v']}" for q in paired))


if __name__ == "__main__":
  main()
