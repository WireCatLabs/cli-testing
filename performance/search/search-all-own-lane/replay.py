"""Replays one captured own-lane statement read-only on the store, the shipped SQL against the changed one, cold or
warm, and prints time, bytes read, rows and a hash of the rows. The capture comes from
../search-all-cold-reads/spy.mjs with SPY_CAPTURE and holds the owner's data: keep it outside the repository.

  python3 -I replay.py keys   <capture.jsonl> <seq> cold|warm <reps>   # the from:me keys statement
  python3 -I replay.py chunks <capture.jsonl> <seq> cold|warm <reps>   # scoreMessages' count and vector reads
"""
import glob, hashlib, json, os, sqlite3, sys, time

STORE_DIR = os.path.expanduser("~/.local/share/WireCat")
DB = STORE_DIR + "/wirecat.db"
MODEL = "local:embeddinggemma:768"
OUTGOING = "messages_by_chat_id_outgoing_sender_identity_id"
JOINED = "FROM messages m JOIN chats c ON c.id=m.chat_id JOIN accounts ac ON ac.id=m.account_id"
COUNT = ("SELECT count(*) FROM chunks WHERE chunkable_type = 'message' AND position = 0 AND {a}account_id = ? "
         "AND chunkable_id IN (SELECT value FROM json_each(?))")
VECTORS = ("SELECT ch.external_id, m.external_id, v.vector FROM chunks k CROSS JOIN messages m ON m.id = "
           "k.chunkable_id AND m.deleted_at IS NULL JOIN chats ch ON ch.id = m.chat_id AND ch.searchable = 1 JOIN "
           "embeddings v ON v.model = ? AND v.content_hash = k.content_hash WHERE k.chunkable_type = 'message' AND "
           "k.position = 0 AND {a}k.account_id = ? AND k.chunkable_id IN (SELECT value FROM json_each(?))")


def drop():
  for f in glob.glob(STORE_DIR + "/wirecat.db*"):
    fd = os.open(f, os.O_RDONLY)
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    os.close(fd)


def read_bytes():
  return int(next(l for l in open("/proc/self/io") if l.startswith("read_bytes")).split()[1])


def run(label, sql, params, cold):
  con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
  con.create_function("wc_time_limit", 1, lambda _: 1)
  if cold:
    drop()
  before, started = read_bytes(), time.time()
  rows = con.execute(sql, params).fetchall()
  digest = hashlib.sha1(json.dumps(sorted(map(repr, rows))).encode()).hexdigest()[:10]
  print(f"{label}\t{time.time() - started:.2f}s\t{(read_bytes() - before) / 1e6:.0f}MB\trows={len(rows)}\t"
        f"hash={digest}", flush=True)
  con.close()


kind, capture, seq, mode, reps = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5])
captured = next(json.loads(l) for l in open(capture) if json.loads(l)["seq"] == seq)
params = captured["params"]
for _ in range(reps):
  if kind == "keys":
    shipped = captured["sql"]
    run("shipped", shipped, params, mode == "cold")
    chats = "FROM chats c JOIN accounts ac ON ac.id=c.account_id CROSS JOIN messages m"
    run("chats first", shipped.replace(JOINED, f"{chats} ON m.chat_id=c.id"), params, mode == "cold")
    run("chats first, named index", shipped.replace(JOINED, f"{chats} INDEXED BY {OUTGOING} ON m.chat_id=c.id"),
        params, mode == "cold")
  else:
    account, pks = params
    for a in ("", "+"):
      run(f"count {a or 'shipped'}", COUNT.format(a=a), (account, pks), mode == "cold")
      run(f"vectors {a or 'shipped'}", VECTORS.format(a=a), (MODEL, account, pks), mode == "cold")
