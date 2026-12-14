"""Skill-variant study: two page passes compared question by question (stdout of `search all '<question>' --compact`).
Prints counts and ids only.

  python3 -I sv_compare.py svrel-page svloc-page [--lines]   --lines: count hint lines per pass
"""
import json
import os
import re
import sys
from pathlib import Path

PAGES = Path(os.environ["WCAT_REAL_R1_DIR"]) / "reviews/idea6"
KINDS = {
  "thread footer": re.compile(r"^# next: \d+ hits from .+ lie within "),
  "period footer": re.compile(r'^# next: ".+?" was read as '),
  "conversation:": re.compile(r"^\s+conversation: "),
  "period:": re.compile(r"^\s+period: "),
}


def outs(label: str) -> dict:
  return {p.stem: json.loads(p.read_text()).get("stdout") or "" for p in (PAGES / label).glob("*.json")}


def main() -> None:
  a, b = outs(sys.argv[1]), outs(sys.argv[2])
  common = sorted(set(a) & set(b))
  same = [q for q in common if a[q] == b[q]]
  print(f"{sys.argv[1]} vs {sys.argv[2]}: {len(same)} of {len(common)} pages identical; differ: "
        f"{[q for q in common if a[q] != b[q]]}")
  if "--lines" in sys.argv:
    for label, pages in ((sys.argv[1], a), (sys.argv[2], b)):
      counts = {k: sum(bool(rx.match(line)) for q in common for line in pages[q].splitlines())
                for k, rx in KINDS.items()}
      print(label, json.dumps(counts))


if __name__ == "__main__":
  main()
