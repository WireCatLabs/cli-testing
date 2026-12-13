"""Does the grouped one-chat layout change "key in output" for the 7-question agent runs? Prints counts only.

  python3 -I reach_grouped.py fold-r9:12,H20 fold-r9d:11,F14,F3,H8,N8 fold-r10:12,H20,H8,N8,F3,F14,11
"""
import gzip
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent.parent / "retrieval-lanes"))
import find1_measure as f1  # noqa: E402
import idea6  # noqa: E402

resolved = json.loads((idea6.OUT / "keys-resolved.json").read_text())
for arg in sys.argv[1:]:
  run, qids = arg.split(":")
  old_n = new_n = 0
  for qid in qids.split(","):
    keys = {(r["chat"], r["msg"]) for r in resolved[qid]}
    key_chats, key_ids = {c for c, _ in keys}, {m for _, m in keys}
    trial = ROOT / "runs" / "full" / run / "trials" / "wcat-b" / qid
    old = new = False
    groups = 0
    with tempfile.TemporaryDirectory(prefix="reach-", dir=ROOT / "tmp") as tmp:
      db = Path(tmp) / "t.db"
      with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
        shutil.copyfileobj(src, out)
      for cmd, out in f1.calls(db):
        hits = set()
        for line in out.splitlines():
          if m := idea6.HIT.match(line) or idea6.LATER.match(line):
            hits.add((m[1], m[2]))
        scoped = re.search(r'chat:\\?"telegram/\d+/(-?\d+)', cmd)
        listed = "messages show" in cmd or (scoped is not None and scoped[1] in key_chats)
        shown = set(re.findall(r"#(\d+) · ", out)) if listed else set()
        old = old or bool(hits & keys) or bool(shown & key_ids)
        cell = idea6.score_page(out, keys)
        groups += out.count("# ref: msg:")
        new = new or bool(hits & keys) or bool(shown & key_ids) or cell["state"] in ("hit", "later")
    old_n += old
    new_n += new
    print(f"{run} {qid}: grouped headers {groups}, key in output old {'y' if old else 'n'} new {'y' if new else 'n'}")
  print(f"{run}: sessions with key in output old {old_n}, new {new_n}")
