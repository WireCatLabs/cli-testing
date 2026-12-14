"""Builds a synthetic store whose pages are out of order and partly free, then times cold reads before and after
`store compact` (cli-core's compactStore, run by compact.mjs). Synthetic data only: random bytes and repeated words.

python3 -I compact-synthetic.py <folder> <cli-core checkout with a build> [target MB]
"""
import json, os, random, sqlite3, subprocess, sys, time
from pathlib import Path

FOLDER = Path(sys.argv[1])
CORE = Path(sys.argv[2])
TARGET_MB = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
STORE = FOLDER / "synthetic.db"
COMPACT = Path(__file__).with_name("compact.mjs")
RUNS = 3
ROUND = 200
VECTOR_BYTES = 768

def evict():
  # A page still dirty from the build or the compact is not dropped: write everything out first.
  os.sync()
  for suffix in ("", "-wal"):
    path = Path(f"{STORE}{suffix}")
    if path.is_file():
      fd = os.open(path, os.O_RDONLY)
      os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
      os.close(fd)
  resident = subprocess.run(["fincore", "-nb", "-o", "RES", str(STORE)], capture_output=True, text=True).stdout.strip()
  if resident and int(resident) > 1024 * 1024:
    raise SystemExit(f"{resident} bytes of the store still in the page cache")

def build():
  FOLDER.mkdir(parents=True, exist_ok=True)
  for suffix in ("", "-wal", "-shm", ".compact.json"):
    Path(f"{STORE}{suffix}").unlink(missing_ok=True)
  db = sqlite3.connect(STORE)
  db.execute("PRAGMA journal_mode = WAL")
  db.executescript("""
    CREATE TABLE messages (id INTEGER PRIMARY KEY, chat INTEGER, sent INTEGER, text TEXT);
    CREATE INDEX messages_by_chat ON messages (chat, sent);
    CREATE TABLE chunks (id INTEGER PRIMARY KEY, message INTEGER, body TEXT);
    CREATE TABLE vectors (id INTEGER PRIMARY KEY, chunk INTEGER, v BLOB);
    CREATE TABLE vectors_previous_model (id INTEGER PRIMARY KEY, chunk INTEGER, v BLOB);
  """)
  rng = random.Random(7)
  words = [f"word{n}" for n in range(5000)]
  n = 0
  # One round per sync batch: messages, then their chunks, then their vectors, as a sync writes them.
  while STORE.stat().st_size < TARGET_MB * 1024 * 1024:
    with db:
      rows = [(n + i, rng.randrange(400), n + i, " ".join(rng.choices(words, k=rng.randrange(20, 120))))
              for i in range(ROUND)]
      db.executemany("INSERT INTO messages VALUES (?, ?, ?, ?)", rows)
      db.executemany("INSERT INTO chunks VALUES (?, ?, ?)", [(i, i, text[:400]) for i, _, _, text in rows])
      db.executemany("INSERT INTO vectors VALUES (?, ?, ?)", [(i, i, rng.randbytes(VECTOR_BYTES)) for i, *_ in rows])
      db.executemany(
        "INSERT INTO vectors_previous_model VALUES (?, ?, ?)", [(i, i, rng.randbytes(VECTOR_BYTES // 3)) for i, *_ in rows]
      )
    n += ROUND
  # A purge of old chats leaves half-empty pages; dropping the vectors of a model no longer used leaves free pages
  # across the whole file, as the owner's store had (23%).
  with db:
    db.execute("DROP TABLE vectors_previous_model")
    db.execute("DELETE FROM messages WHERE chat % 4 = 0")
    db.execute("DELETE FROM chunks WHERE message NOT IN (SELECT id FROM messages)")
    db.execute("DELETE FROM vectors WHERE chunk NOT IN (SELECT id FROM chunks)")
  db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
  db.close()
  return n

def pages():
  db = sqlite3.connect(STORE)
  out = {name: db.execute(f"PRAGMA {name}").fetchone()[0] for name in ("page_count", "freelist_count", "page_size")}
  db.close()
  return out

def in_order(table):
  """Share of a table's pages whose next page in tree order is the next page on disk; Python's SQLite has dbstat."""
  db = sqlite3.connect(STORE)
  try:
    numbers = [row[0] for row in db.execute("SELECT pageno FROM dbstat WHERE name = ?", (table,))]
  except sqlite3.OperationalError:
    return None
  finally:
    db.close()
  pairs = list(zip(numbers, numbers[1:]))
  return round(sum(1 for a, b in pairs if b == a + 1) / max(1, len(pairs)), 3)

def timed(query, params=()):
  evict()
  db = sqlite3.connect(f"file:{STORE}?mode=ro", uri=True)
  started = time.perf_counter()
  if callable(query):
    query(db)
  else:
    db.execute(query, params).fetchall()
  seconds = time.perf_counter() - started
  db.close()
  return round(seconds, 3)

def lookups(db):
  rng = random.Random(11)
  top = db.execute("SELECT max(id) FROM messages").fetchone()[0]
  for _ in range(2000):
    db.execute("SELECT text FROM messages WHERE id = ?", (rng.randrange(top),)).fetchone()

READS = {
  "vector scan (every blob)": "SELECT sum(length(v)) FROM vectors",
  "chunks scan": "SELECT sum(length(body)) FROM chunks",
  "one chat's messages by index": lambda db: db.execute(
    "SELECT text FROM messages WHERE chat = 7 ORDER BY sent").fetchall(),
  "2,000 random messages by id": lookups,
}

def measure(label):
  facts = pages()
  result = {
    "label": label,
    "bytes": STORE.stat().st_size,
    "free_percent": round(100 * facts["freelist_count"] / facts["page_count"], 1),
    "in_order": {table: in_order(table) for table in ("messages", "chunks", "vectors")},
    "cold_seconds": {name: [timed(query) for _ in range(RUNS)] for name, query in READS.items()},
  }
  print(json.dumps(result), flush=True)
  return result

rows = build()
print(json.dumps({"built_rounds": rows // ROUND, "rows": rows}), flush=True)
before = measure("before")
done = subprocess.run(["node", str(COMPACT), str(CORE), str(STORE)], check=True, capture_output=True, text=True)
print(done.stdout.strip(), flush=True)
after = measure("after")
