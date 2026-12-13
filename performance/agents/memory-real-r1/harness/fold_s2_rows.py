"""Puts stage 2's wcat-b result for each question beside a fold run's own, as row `wcat-s2`, so both judges grade the
old and the new answer on the same sheet, blind (judge.py letters every row).

  python3 -I fold_s2_rows.py <run name> <qid,qid>
"""
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
STAGE2 = ROOT / "runs" / "full" / "full-run" / "trials" / "wcat-b"


def main() -> None:
  into = ROOT / "runs" / "full" / sys.argv[1] / "trials" / "wcat-s2"
  for qid in sys.argv[2].split(","):
    (into / qid).mkdir(parents=True, exist_ok=True)
    shutil.copy2(STAGE2 / qid / "result.json", into / qid / "result.json")
  print(f"{len(sys.argv[2].split(','))} stage-2 results beside {into.parent.parent.name}")


if __name__ == "__main__":
  main()
