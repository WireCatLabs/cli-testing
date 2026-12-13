"""Gate 1 for the full wcat-gpu store: messages and chats against records.jsonl, nothing after the export's last
message, a vector for every chunk hash and only the shipped model, quick_check. Read-only. Totals only; writes
stores/<slice>/store-check.json.

  /usr/bin/python3 -I check_store.py full
"""
import json
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
MODEL = "local:embeddinggemma-gpu:768"

name = sys.argv[1]
data = ROOT / "data" / name
db_path = ROOT / "stores" / name / "wcat-gpu" / "store" / "home/.local/share/WireCat/wirecat.db"
records = [json.loads(line) for line in (data / "records.jsonl").open()]
db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=60)
q = lambda sql: db.execute(sql).fetchall()


def bare(external: str) -> int:
  s = str(external)
  return int(s[4:]) if s.startswith("-100") else abs(int(s))


held = {(bare(c), int(m)) for c, m in q(
  "SELECT c.external_id, m.external_id FROM messages m JOIN chats c ON c.id = m.chat_id")}
want = {(r["chat"], r["id"]) for r in records}
export = json.loads((data / "export.json").read_text())
report = {
  "messages": q("SELECT count(*) FROM messages")[0][0],
  "messages_expected": len(want),
  "messages_missing": len(want - held),
  "messages_extra": len(held - want),
  "chats_with_messages": q("SELECT count(DISTINCT chat_id) FROM messages")[0][0],
  "chats_expected": export["chats"],
  "deleted_messages": q("SELECT count(*) FROM messages WHERE deleted_at IS NOT NULL")[0][0],
  "last_message_utc": q("SELECT datetime(max(sent_at)/1000, 'unixepoch') FROM messages")[0][0],
  "messages_after_2026_11_18_utc": q(
    "SELECT count(*) FROM messages WHERE sent_at >= strftime('%s', '2026-11-19') * 1000")[0][0],
  "embeddings_by_model": q("SELECT model, dims, count(*) FROM embeddings GROUP BY model, dims"),
  "chunks_by_type": q("SELECT chunkable_type, count(*), count(DISTINCT content_hash) FROM chunks GROUP BY 1"),
  "chunk_hashes_without_vector": q(
    f"SELECT count(DISTINCT c.content_hash) FROM chunks c WHERE NOT EXISTS "
    f"(SELECT 1 FROM embeddings e WHERE e.content_hash = c.content_hash AND e.model = '{MODEL}')")[0][0],
  "vector_indexes": q("SELECT model, dims, ready FROM vector_indexes"),
  "quick_check": q("PRAGMA quick_check")[0][0],
  "bytes": db_path.stat().st_size,
}
report["pass"] = (
  report["messages_missing"] == 0 and report["messages_extra"] == 0
  and report["chats_with_messages"] == report["chats_expected"]
  and report["messages_after_2026_11_18_utc"] == 0
  and [m for m, _, _ in report["embeddings_by_model"]] == [MODEL]
  and report["chunk_hashes_without_vector"] == 0 and report["quick_check"] == "ok"
)
(ROOT / "stores" / name / "store-check.json").write_text(json.dumps(report, indent=1))
print(json.dumps(report, indent=1))
