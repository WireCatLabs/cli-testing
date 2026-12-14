"""Median phase times (s) from rr-trace lines in a page pass's stderr: python3 -I trace.py <label> [<label>…]"""
import json
import statistics as st
import sys
from pathlib import Path

OUT = Path("/var/tmp/claude/claude-1000/s/110858546077/scratchpad/rr2/out")


def marks(stderr: str) -> dict[str, float]:
  got: dict[str, float] = {}
  for line in stderr.splitlines():
    if line.startswith("rr-trace "):
      _, name, ms = line.split()
      key = "rerank.passages" if name.startswith("rerank.passages.") else name
      got.setdefault(key, float(ms) / 1000)
  return got


SPANS = [
  ("process start → searchAll", None, "searchAll.start"),
  ("searchAll → messages.start", "searchAll.start", "messages.start"),
  ("messages words", "messages.start", "messages.words"),
  ("messages meaning", "messages.words", "messages.meaning"),
  ("messages near", "messages.meaning", "messages.near"),
  ("rerank tokenizer", "mmarco.tokenizer.start", "mmarco.tokenizer.done"),
  ("rerank session", "mmarco.tokenizer.done", "mmarco.session.done"),
  ("rerank load (all)", "rerank.load.start", "rerank.load.done"),
  ("rerank passages", "rerank.load.done", "rerank.passages"),
  ("rerank scoring", "rerank.passages", "rerank.scored"),
  ("messages.near → messages.done", "messages.near", "messages.done"),
  ("other lanes", "messages.done", "lanes.done"),
  ("merge", "lanes.done", "merge.done"),
  ("searchAll → merge.done", "searchAll.start", "merge.done"),
]

for label in sys.argv[1:]:
  rows = [json.loads(p.read_text()) for p in sorted((OUT / label).glob("*.json")) if not p.name.startswith("_")]
  traced = [marks(r.get("stderr", "")) for r in rows]
  print(f"{label}: {len(rows)} calls, wall median {st.median(r['seconds'] for r in rows):.2f} s")
  for name, a, b in SPANS:
    vals = [m[b] - (m[a] if a else 0) for m in traced if b in m and (a is None or a in m)]
    if vals:
      print(f"  {name:32} median {st.median(vals):.2f}  max {max(vals):.2f}  n={len(vals)}")
