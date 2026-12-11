"""Cold read of one vector partition's blobs: the real store against a compact copy of the same blobs.

python3 -I vecread.py <copy path outside the store folder> <runs>; the store is opened read-only.
"""
import os, resource, sqlite3, sys, time
from pathlib import Path
REAL = Path.home() / ".local/share/WireCat/wirecat.db"
COPY = Path(sys.argv[1])
def evict(path):
  for p in [path, Path(str(path) + "-wal")]:
    if p.exists():
      fd = os.open(p, os.O_RDONLY); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED); os.close(fd)
real = sqlite3.connect(f"file:{REAL}?mode=ro", uri=True)
ids = [r[0] for r in real.execute("SELECT chunk_id FROM vector_index_int8_2_chunks WHERE partition00='message' AND partition01=1 ORDER BY chunk_id")]
if not COPY.exists():
  copy = sqlite3.connect(COPY)
  copy.execute('CREATE TABLE "vector_index_int8_2_vector_chunks00"(rowid PRIMARY KEY,vectors BLOB NOT NULL)')
  for i in ids:
    copy.execute("INSERT INTO vector_index_int8_2_vector_chunks00 VALUES (?, ?)", (i, real.execute("SELECT vectors FROM vector_index_int8_2_vector_chunks00 WHERE rowid=?", (i,)).fetchone()[0]))
  copy.commit(); copy.close()
real.close()
def timed(path, label):
  evict(path)
  con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
  before = resource.getrusage(resource.RUSAGE_SELF).ru_inblock
  t = time.monotonic(); total = 0
  for i in ids:
    total += len(con.execute("SELECT vectors FROM vector_index_int8_2_vector_chunks00 WHERE rowid=?", (i,)).fetchone()[0])
  wall = time.monotonic() - t
  read = (resource.getrusage(resource.RUSAGE_SELF).ru_inblock - before) * 512 / 1e6
  print(f"{label}: {len(ids)} blobs {total/1e6:.0f} MB in {wall:.2f} s, disk {read:.0f} MB, {total/1e6/wall:.0f} MB/s, load {os.getloadavg()[0]:.1f}")
  con.close()
for n in range(int(sys.argv[2])):
  timed(REAL, "real store"); timed(COPY, "compact copy")
