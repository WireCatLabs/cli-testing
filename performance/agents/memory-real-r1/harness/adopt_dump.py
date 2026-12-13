"""Prints one session's calls in order: the reasoning summary, the command and its output (cut), privately on this
machine, for reading how the agent reacts to hint lines. Never copy its output into a public file.

  python3 -I adopt_dump.py <run name> <qid> [max output chars] [row]
"""
import gzip
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])


def events(db: Path):
  con = sqlite3.connect(db)
  pend = []
  for role, tc, content, reasoning in con.execute(
      "select role, tool_calls, content, reasoning from messages order by id"):
    if role == "assistant":
      if reasoning or content:
        yield "think", (reasoning or "") + (" | " + content if content else ""), ""
      if tc:
        pend += json.loads(tc)
    elif role == "tool":
      call = pend.pop(0) if pend else {}
      try:
        cmd = json.loads(call["function"]["arguments"]).get("command", "")
      except Exception:
        cmd = ""
      try:
        doc = json.loads(content)
        out = doc.get("output") or doc.get("content") or ""
      except Exception:
        out = content or ""
      yield "call", cmd or call.get("function", {}).get("name", ""), out
  con.close()


def main() -> None:
  run, qid = sys.argv[1], sys.argv[2]
  cut = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
  row = sys.argv[4] if len(sys.argv) > 4 else "wcat-b"
  trial = ROOT / "runs" / "full" / run / "trials" / row / qid
  with tempfile.TemporaryDirectory(prefix="adopt-dump-", dir=ROOT / "tmp") as tmp:
    db = Path(tmp) / "t.db"
    with gzip.open(trial / "transcript.db.gz") as src, db.open("wb") as out:
      shutil.copyfileobj(src, out)
    n = 0
    for kind, a, b in events(db):
      if kind == "think":
        print(f"--- think: {a[:600]}")
      else:
        n += 1
        print(f"===== call {n}: {a[:400]}")
        print(b[:cut])


if __name__ == "__main__":
  main()
