"""Prints whole output lines of one session that contain a pattern, privately on this machine.

  python3 -I grep_session.py <run name> <qid> <pattern> [row]
"""
import gzip
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find1_measure as f1  # noqa: E402

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])


def main() -> None:
  run, qid, pattern = sys.argv[1], sys.argv[2], sys.argv[3]
  row = sys.argv[4] if len(sys.argv) > 4 else "wcat-b"
  trial = ROOT / "runs" / "full" / run / "trials" / row / qid
  with tempfile.TemporaryDirectory(prefix="grep-session-", dir=ROOT / "tmp") as tmp:
    db = Path(tmp) / "t.db"
    with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
      shutil.copyfileobj(src, out)
    for n, (cmd, out) in enumerate(f1.calls(db), 1):
      for line in out.splitlines():
        if pattern in line:
          print(f"{n}: [{len(line)}] {line}")


if __name__ == "__main__":
  main()
