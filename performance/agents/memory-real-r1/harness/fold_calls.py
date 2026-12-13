"""Per call of one session: the command's kind and its output size, for a token look. No text printed.

  python3 -I fold_calls.py <run name> <qid> [row]
"""
import gzip
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find1_measure as f1  # noqa: E402

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
run, qid = sys.argv[1], sys.argv[2]
row = sys.argv[3] if len(sys.argv) > 3 else "wcat-b"
trial = ROOT / "runs" / "full" / run / "trials" / row / qid
with tempfile.TemporaryDirectory(prefix="fold-calls-", dir=ROOT / "tmp") as tmp:
  db = Path(tmp) / "t.db"
  with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
    shutil.copyfileobj(src, out)
  total = 0
  for n, (cmd, out) in enumerate(f1.calls(db), 1):
    kind = " ".join(re.findall(r"wcat ([a-z]+(?: [a-z]+)?)", cmd)[:2]) or cmd[:20]
    flags = " ".join(sorted(set(re.findall(r"--[a-z-]+", cmd))))
    total += len(out)
    print(f"{n:>3} {kind:<28} {flags:<30} out_chars={len(out):>7} folds={out.count('more hits from this chat')}")
  print("total output chars", total)
