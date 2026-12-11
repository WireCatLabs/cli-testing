"""Two folders of saved pages (pages.py), before and after a change: bytes, later lines, and whether the hits match.

  python3 compare.py <before dir> <after dir>
"""

import json
import sys
from pathlib import Path


def lines(page: str) -> tuple[list[str], int]:
  rows = page.splitlines()
  hits = [row.split(" · ", 1)[0] for row in rows if row and not row.startswith((" ", "#"))]
  return hits, sum(row.lstrip().startswith("later: ") for row in rows)


def main() -> None:
  before, after = map(Path, sys.argv[1:3])
  print("| question | bytes before | bytes after | change | later lines before | after | same hits in order |")
  print("| --- | ---: | ---: | ---: | ---: | ---: | --- |")
  totals = [0, 0]
  for path in sorted(before.glob("*.json")):
    a, b = (json.loads(p.read_text())["stdout"] for p in (path, after / path.name))
    (hits_a, later_a), (hits_b, later_b) = lines(a), lines(b)
    size_a, size_b = len(a.encode()), len(b.encode())
    totals = [totals[0] + size_a, totals[1] + size_b]
    print(f"| {path.stem} | {size_a:,} | {size_b:,} | {100 * (size_b - size_a) / size_a:+.1f}% | {later_a} | {later_b} | "
          f"{'yes' if hits_a == hits_b else 'no'} |")
  print(f"| all | {totals[0]:,} | {totals[1]:,} | {100 * (totals[1] - totals[0]) / totals[0]:+.1f}% | | | |")


if __name__ == "__main__":
  main()
