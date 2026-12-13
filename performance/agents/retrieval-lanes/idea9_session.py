"""Per call of one agent session, whether it is a fold command (`search all 'chat:"…" …' --only messages`) and whether
its output holds a key message (idea6's HIT / LATER lines for `search all`, `#<id> · ` lines for `messages show`).
Prints call numbers, kinds and counts only, never text. Reads the run folder of memory-real-r1's harness.

  WCAT_REAL_R1_DIR=<run folder> python3 -I idea9_session.py <run name> <qid> [row]
"""
import gzip
import json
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
SHOW_ID = re.compile(r"^#(\d+) · ", re.M)
FOLD_CMD = re.compile(r"search all '?\"?chat:")

run, qid = sys.argv[1], sys.argv[2]
row = sys.argv[3] if len(sys.argv) > 3 else "wcat-b"
keys = {(r["chat"], r["msg"]) for r in json.loads((idea6.OUT / "keys-resolved.json").read_text())[qid]}
key_chats, key_ids = {c for c, _ in keys}, {m for _, m in keys}
trial = ROOT / "runs" / "full" / run / "trials" / row / qid
summary = {"fold_lines_seen": 0, "fold_commands_run": 0, "key_in_output_calls": [], "key_chat_folded_calls": []}
with tempfile.TemporaryDirectory(prefix="r9-calls-", dir=ROOT / "tmp") as tmp:
  db = Path(tmp) / "t.db"
  with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
    shutil.copyfileobj(src, out)
  for n, (cmd, out) in enumerate(f1.calls(db), 1):
    fold_cmd = bool(FOLD_CMD.search(cmd)) and "--only" in cmd
    hits, folds = set(), {}
    for line in out.splitlines():
      if m := idea6.HIT.match(line) or idea6.LATER.match(line):
        hits.add((m[1], m[2]))
      elif m := idea6.FOLD.match(line):
        folds[m[2]] = int(m[1])
    scoped = re.search(r'chat:\\?"telegram/\d+/(-?\d+)', cmd)
    # `messages show` and a search scoped to a key's chat print `#<id>` lines, grouped under the chat.
    listed = "messages show" in cmd or (scoped is not None and scoped[1] in key_chats)
    shown = set(re.findall(r"#(\d+) · ", out)) if listed else set()
    has_key = bool(hits & keys) or bool(shown & key_ids)
    key_folded = sorted(c for c in key_chats if c in folds)
    summary["fold_lines_seen"] += len(folds)
    summary["fold_commands_run"] += fold_cmd
    if has_key:
      summary["key_in_output_calls"].append(n)
    if key_folded:
      summary["key_chat_folded_calls"].append(n)
    print(f"{n:3} fold_cmd={'y' if fold_cmd else 'n'} key_in_output={'y' if has_key else 'n'} "
          f"key_chat_folded={'+' + str(sum(folds[c] for c in key_folded)) if key_folded else '-'} folds={len(folds)}")
print(json.dumps(summary))
