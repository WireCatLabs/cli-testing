"""measure_embed.py's delete step, run by the system Python: uv's Python cannot load SQLite extensions, and a trigger on
`embeddings` writes wcat's vec0 index. Deletes the EmbeddingGemma vectors of N chunks of one kind in the given COPY of
a store; writes their hashes beside it and prints counts only.

  /usr/bin/python3 -I measure_embed_delete.py <copy wirecat.db> <message|conversation> <n> <hashes.json>
"""
import json
import os
import sqlite3
import sys

VEC0 = f"{os.environ['WCAT_REAL_R1_DIR']}/tools/wcat-pilot/node_modules/@wirecat/cli-core-sqlite-linux-x64-gnu/vec0"
MODEL = "local:embeddinggemma:768"

db, kind, n, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
if "/stores/measure-embed/" not in db:
  sys.exit("refusing: not the measurement copy")
c = sqlite3.connect(db)
c.enable_load_extension(True)
c.load_extension(VEC0)
hashes = [r[0] for r in c.execute(
  "SELECT DISTINCT c.content_hash FROM chunks c JOIN embeddings e ON e.content_hash = c.content_hash AND e.model = ? "
  "WHERE c.chunkable_type = ? LIMIT ?", (MODEL, kind, n))]
marks = ",".join("?" * len(hashes))
chars = c.execute(f"SELECT avg(end_offset - start_offset) FROM chunks WHERE content_hash IN ({marks})", hashes).fetchone()
c.executemany("DELETE FROM embeddings WHERE content_hash = ? AND model = ?", [(h, MODEL) for h in hashes])
c.commit()
c.close()
with open(out, "w") as f:
  json.dump(hashes, f)
print(json.dumps({"deleted": len(hashes), "avg_chunk_chars": round(chars[0] or 0)}))
