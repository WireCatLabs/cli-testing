"""Which chunks each rebuild run of the pilot wcat build embedded: per run window (from tg's run index), the vectors by
chunk kind and their average length, so a rate can be split into "text length" and "machine load". Read-only.

  python3 -I embed_runs.py
"""
import json
import os
import sqlite3
from datetime import datetime

STORE = os.path.join(os.environ["WCAT_REAL_R1_DIR"], "stores/pilot/wcat/store/home")
DB = f"file:{STORE}/.local/share/WireCat/wirecat.db?mode=ro&immutable=1"
RUNS = f"{STORE}/.local/share/tg-cli/runs/2026-12-07/index.jsonl"
MODEL = "local:embeddinggemma:768"


def ms(text):
  return int(datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp() * 1000)


runs = {}
for line in open(RUNS):
  r = json.loads(line)
  if r["command"] == "conversations rebuild":
    runs.setdefault(r["run_id"], {}).update(r)
db = sqlite3.connect(DB, uri=True)
# created_at may be ms or seconds or text: look at one value.
sample = db.execute("SELECT created_at FROM embeddings WHERE model = ? LIMIT 1", (MODEL,)).fetchone()[0]
print("created_at sample type:", type(sample).__name__, len(str(sample)))
rows = db.execute(
  "SELECT e.created_at, c.chunkable_type, c.end_offset - c.start_offset FROM embeddings e "
  "JOIN (SELECT content_hash, min(chunkable_type) AS chunkable_type, min(start_offset) AS start_offset, "
  "min(end_offset) AS end_offset FROM chunks GROUP BY content_hash) c ON c.content_hash = e.content_hash "
  "WHERE e.model = ?", (MODEL,)).fetchall()


def when(value):
  if isinstance(value, (int, float)):
    return int(value if value > 1e12 else value * 1000)
  return ms(str(value))


for run_id, r in sorted(runs.items()):
  start, end = ms(r["started_at"]), ms(r["completed_at"])
  mine = [(k, n) for t, k, n in rows if start <= when(t) <= end]
  kinds = {}
  for k, n in mine:
    kinds.setdefault(k, []).append(n)
  seconds = (end - start) / 1000
  print(json.dumps({
    "run": run_id[9:15], "seconds": round(seconds), "vectors": len(mine), "per_s": round(len(mine) / seconds, 1),
    "by_kind": {k: {"n": len(v), "avg_chars": round(sum(v) / len(v))} for k, v in kinds.items()},
  }))
