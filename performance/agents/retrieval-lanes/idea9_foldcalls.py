"""For the `chat:` searches of one agent session, whether the command is exactly a fold line the session was shown
before, its hit count and any error code. No text printed. Reads the run folder of memory-real-r1's harness.

  WCAT_REAL_R1_DIR=<run folder> python3 -I idea9_foldcalls.py <run name> <qid> [row]
"""
import gzip
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "memory-real-r1" / "harness"))
import find1_measure as f1  # noqa: E402
import idea6  # noqa: E402

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
FOLD_LINE = re.compile(r"more hits from this chat · (wcat search all .*)$")
CODE = re.compile(r"\b(query\.[a-z-]+|validation_error|store\.[a-z-]+|not_found)\b")

run, qid = sys.argv[1], sys.argv[2]
row = sys.argv[3] if len(sys.argv) > 3 else "wcat-b"
trial = ROOT / "runs" / "full" / run / "trials" / row / qid
offered: set[str] = set()
with tempfile.TemporaryDirectory(prefix="r9-fold-", dir=ROOT / "tmp") as tmp:
  db = Path(tmp) / "t.db"
  with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
    shutil.copyfileobj(src, out)
  for n, (cmd, out) in enumerate(f1.calls(db), 1):
    if "chat:" in cmd and "search all" in cmd:
      used = cmd.strip()
      exact = any(line in used for line in offered)
      hits = sum(1 for line in out.splitlines() if idea6.HIT.match(line))
      codes = sorted(set(CODE.findall(out)))
      print(f"{n:3} offered_fold_line={'y' if exact else 'n'} hits={hits} codes={codes or '-'}")
    for line in out.splitlines():
      if m := FOLD_LINE.search(line):
        offered.add(m[1].strip())
