"""Counts what an agent does after the first `search all` page, per run: the kinds of its later calls, and for a
session where a fold or thread line pointed at a key's chat and was not run, what it did instead and how many calls
were left. Ids and counts only.

  python3 -I adopt_moves.py <adopt json from adopt_count.py> <run>[,<run>…]
"""
import gzip
import json
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adopt_count as ac  # noqa: E402

ROOT = ac.ROOT


def kind(cmd: str) -> str:
  if not cmd:
    return "skill"
  if "search all" in cmd and "chat:" in cmd:
    return "search-in-chat"
  if "search all" in cmd and "date:" in cmd:
    return "search-date"
  if "search all" in cmd and "--page" in cmd:
    return "page-2"
  if "search all" in cmd:
    return "search-new-words"
  if "messages show" in cmd and "--before-n" in cmd:
    return "show-window"
  if "messages show" in cmd:
    return "show"
  return "other"


def main() -> None:
  rows = json.loads(Path(sys.argv[1]).read_text())
  runs = sys.argv[2].split(",")
  for run in runs:
    after_first, nxt = Counter(), Counter()
    for r in [r for r in rows if r["run"] == run]:
      trial = ROOT / "runs/full" / run / "trials/wcat-b" / r["qid"]
      with tempfile.TemporaryDirectory(prefix="adopt-mv-", dir=ROOT / "tmp") as tmp:
        db = Path(tmp) / "t.db"
        with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
          shutil.copyfileobj(src, out)
        cmds = [a for k, a, _ in ac.events(db) if k == "call"]
      first = next((i for i, c in enumerate(cmds) if "search all" in c), None)
      if first is None:
        continue
      if first + 1 < len(cmds):
        nxt[kind(cmds[first + 1])] += 1
      for c in cmds[first + 1:]:
        after_first[kind(c)] += 1
    print(f"{run}: call right after the first page {dict(nxt)}; all later calls {dict(after_first)}")


if __name__ == "__main__":
  main()
