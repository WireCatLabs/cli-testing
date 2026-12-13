"""Hint adoption (2026-12-13): can a fold line's command reach the key in one call? For each keyed question, runs the
plain page of a build with a long limit (`search all '<question>' --limit 100 --json`, in idea6's jail) and reports,
for the key's chat, the key's place among that chat's hits in the same ranked list. A fold of V0 shows the first 3
(5 for the best hit's chat), so a hint command that lists the chat's next N in that order reaches the key when its
place is within 3/5 + N. Ids and places only.

  python3 -I fold_reach.py <build> [qid,…]     writes reviews/idea6/<build>-reach/<qid>.json, then prints a table
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "retrieval-lanes"))
import idea6  # noqa: E402

build = sys.argv[1]
only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
out_dir = idea6.OUT / f"{build}-reach"
out_dir.mkdir(mode=0o700, exist_ok=True)
questions = [q for q in json.loads((idea6.OUT / "questions.json").read_text()) if not only or q["qid"] in only]
resolved = json.loads((idea6.OUT / "keys-resolved.json").read_text())
stat = idea6.STORE_DB.stat()
before = (stat.st_size, stat.st_mtime_ns)
for q in questions:
  path = out_dir / f"{q['qid']}.json"
  if path.exists():
    continue
  run = subprocess.run(idea6.jail(build, False, ["/opt/wcat-bin/wcat", "search", "all", q["query"], "--limit", "100",
                                                 "--json"]), capture_output=True, text=True, timeout=600)
  try:
    items = json.loads(run.stdout).get("items", [])
  except json.JSONDecodeError:
    items = []
  refs = [it.get("ref", "") for it in items]
  path.write_text(json.dumps({"exit": run.returncode, "refs": refs}))
  print(q["qid"], run.returncode, len(refs), flush=True)
stat = idea6.STORE_DB.stat()
print("store unchanged" if (stat.st_size, stat.st_mtime_ns) == before else "STORE CHANGED")

print("qid | global place of first key | key chat is the best hit's | key place in its chat | chat hits in 100")
for q in questions:
  data = json.loads((out_dir / f"{q['qid']}.json").read_text())
  keys = {(r["chat"], r["msg"]) for r in resolved[q["qid"]]}
  parsed = [(r.split("/")[-2], r.split("/")[-1]) if r.startswith("msg:") else ("", "") for r in data["refs"]]
  best_chat = parsed[0][0] if parsed else ""
  rows = []
  for chat in sorted({c for c, _ in keys}):
    in_chat = [p for p in parsed if p[0] == chat]
    places = [i + 1 for i, p in enumerate(in_chat) if p in keys]
    glob = [i + 1 for i, p in enumerate(parsed) if p in keys and p[0] == chat]
    rows.append((chat == best_chat, places[0] if places else None, glob[0] if glob else None, len(in_chat)))
  rows.sort(key=lambda r: (r[1] is None, r[1] or 0))
  top, place, glob, n = rows[0] if rows else (False, None, None, 0)
  print(f"{q['qid']} | {glob or '-'} | {'yes' if top else 'no'} | {place or '-'} | {n}")
