"""Ruling C of the `later:` gate (2026-12-11): totals of the A B B A passes from lgc_pages.py. Prints totals only.

  python3 -I lgc_table.py
"""
import json
import os
import statistics
from pathlib import Path

OUT = Path(os.environ["WCAT_REAL_R1_DIR"]) / "reviews/idea6"
PASSES = ("lgc-base1-page", "lgc-c1-page", "lgc-c2-page", "lgc-base2-page")


def hits(stdout: str) -> list[str]:
  return [line.split(" ")[0] for line in stdout.splitlines() if line and not line.startswith(("#", " "))]


def main() -> None:
  runs = {p: {f.stem: json.loads(f.read_text()) for f in (OUT / p).glob("*.json") if f.stem != "version"} for p in PASSES}
  qids = sorted(set.intersection(*(set(r) for r in runs.values())))
  ok = [q for q in qids if all(runs[p][q]["exit"] == 0 for p in PASSES)]
  print(f"questions {len(qids)}, all four passes exit 0: {len(ok)}")
  for p in PASSES:
    s = [runs[p][q]["seconds"] for q in ok]
    b = sum(len(runs[p][q]["stdout"].encode()) for q in ok)
    print(f"{p}: seconds median {statistics.median(s):.2f}, total {sum(s):.0f}; bytes {b:,}")
  base = [(runs["lgc-base1-page"][q]["seconds"] + runs["lgc-base2-page"][q]["seconds"]) / 2 for q in ok]
  gated = [(runs["lgc-c1-page"][q]["seconds"] + runs["lgc-c2-page"][q]["seconds"]) / 2 for q in ok]
  diff = [g - b for g, b in zip(gated, base)]
  print(f"per question, C minus base (mean of two passes each): median {statistics.median(diff):+.2f} s, "
        f"mean {statistics.mean(diff):+.2f} s; base median {statistics.median(base):.2f} s, "
        f"C median {statistics.median(gated):.2f} s")
  noise = [runs["lgc-base2-page"][q]["seconds"] - runs["lgc-base1-page"][q]["seconds"] for q in ok]
  print(f"same build twice (base2 minus base1): median {statistics.median(noise):+.2f} s, "
        f"mean {statistics.mean(noise):+.2f} s")
  same = sum(hits(runs["lgc-base1-page"][q]["stdout"]) == hits(runs["lgc-c1-page"][q]["stdout"]) for q in ok)
  print(f"same hits in order, base1 vs c1: {same} of {len(ok)}")


if __name__ == "__main__":
  main()
