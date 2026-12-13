"""How many questions moved between two builds, per lane, read with idea7_report.py's cells, and in which direction.
Counts only.

  python3 -I idea9_moves.py <before build> <after build>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea7_report  # noqa: E402


def rank(cell: dict | None, kind: str):
  if not cell:
    return None
  if kind != "page":
    return cell.get("rank")
  return cell.get("place") if cell.get("state") == "hit" else None


def main() -> None:
  before, after = sys.argv[1], sys.argv[2]
  a, b = idea7_report.cells(before), idea7_report.cells(after)
  for kind in ("msgs", "words", "page"):
    up = down = other = 0
    for qid in a:
      x, y = rank(a[qid].get(kind), kind), rank(b.get(qid, {}).get(kind), kind)
      if x == y:
        same_state = (a[qid].get(kind) or {}).get("state") == (b.get(qid, {}).get(kind) or {}).get("state")
        other += kind == "page" and not same_state
        continue
      if y is not None and (x is None or y < x):
        up += 1
      else:
        down += 1
    print(f"{kind}: up {up}, down {down}" + (f", other state change {other}" if kind == "page" else ""))
  for kind in ("msgs", "words"):
    flips = sum((a[qid].get(kind) or {}).get("complete") != (b.get(qid, {}).get(kind) or {}).get("complete")
                for qid in a)
    print(f"{kind}: complete differs on {flips}")


if __name__ == "__main__":
  main()
