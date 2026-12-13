"""Prints one session for a hand read, privately on this machine: each command, the first lines of its output, and the
final answer. Real data: never copy the output anywhere else.

  python3 -I fold_read.py <run name> <qid> [row] [lines per output]
"""
import gzip
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find1_measure as f1  # noqa: E402

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])


def main() -> None:
  run, qid = sys.argv[1], sys.argv[2]
  row = sys.argv[3] if len(sys.argv) > 3 else "wcat-b"
  lines = int(sys.argv[4]) if len(sys.argv) > 4 else 12
  trial = ROOT / "runs" / "full" / run / "trials" / row / qid
  with tempfile.TemporaryDirectory(prefix="fold-read-", dir=ROOT / "tmp") as tmp:
    db = Path(tmp) / "t.db"
    with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
      shutil.copyfileobj(src, out)
    for n, (cmd, out) in enumerate(f1.calls(db), 1):
      print(f"--- {n}: {cmd[:300]}")
      for line in out.splitlines()[:lines]:
        print("    " + line[:220])
  result = json.loads((trial / "result.json").read_text())
  print("=== ANSWER\n" + (result.get("answer") or ""))
  usage = result.get("usage") or {}
  print(f"=== in {usage.get('input_tokens')} cached {usage.get('cache_read_tokens')} calls {result['calls']['counted']} "
        f"s {result['seconds']}")


if __name__ == "__main__":
  main()
