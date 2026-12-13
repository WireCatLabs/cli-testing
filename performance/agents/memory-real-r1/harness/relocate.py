"""Move a built rival store's host paths to where the session jail mounts it (/data/<row>), as round 3 did by hand
(stores/v3/1x/*.host-paths-bak): text files get a plain replace, SQLite files an UPDATE of every text column that holds
the host path, other files are listed. A copy of each changed file goes to <row>.host-paths-bak/ first. Then the whole
store is searched for the host path again; any hit is printed by file and stops the script.

  .venv/bin/python -I relocate.py <slice> <row> [<row> ...]
"""
import json
import os
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(os.environ["WCAT_REAL_R1_DIR"])
INSIDE = "/data"

slice_, *rows = sys.argv[1:]
for row in rows:
  store = ROOT / "stores" / slice_ / row
  host, inside = str(store), f"{INSIDE}/{row}"
  backup = store.parent / f"{row}.host-paths-bak"
  if (backup / "relocate.json").exists():
    sys.exit(f"{backup} holds relocate.json: {row} was relocated already")
  changed, binary = [], []
  for path in sorted(p for p in (store / "home").rglob("*") if p.is_file() and not p.is_symlink()):
    # SQLite removes its -shm and -wal files when the last connection closes, so one may be gone by now.
    if not path.exists():
      continue
    data = path.read_bytes()
    if host.encode() not in data:
      continue
    rel = path.relative_to(store)
    (backup / rel).parent.mkdir(parents=True, exist_ok=True)
    # A resumed run keeps the copy the first run took, which is the file as the build left it.
    if not (backup / rel).exists():
      shutil.copy2(path, backup / rel)
    if data.startswith(b"SQLite format 3"):
      db = sqlite3.connect(path)
      tables = [r[0] for r in db.execute("select name from sqlite_master where type = 'table'")]
      rows_changed = 0
      for table in tables:
        try:
          columns = [c[1] for c in db.execute(f'pragma table_info("{table}")') if "CHAR" in c[2].upper()
                     or "TEXT" in c[2].upper() or c[2] == ""]
        except sqlite3.DatabaseError:
          continue
        for column in columns:
          try:
            cur = db.execute(f'update "{table}" set "{column}" = replace("{column}", ?, ?) where "{column}" like ?',
                             (host, inside, f"%{host}%"))
            rows_changed += cur.rowcount
          except sqlite3.DatabaseError:
            pass
      db.commit()
      db.execute("pragma wal_checkpoint(TRUNCATE)")
      # Old copies of the rows stay in free pages until a vacuum (MemPalace's chroma.sqlite3, pilot 2026-12-07).
      db.execute("vacuum")
      db.close()
      changed.append({"file": str(rel), "sqlite_rows": rows_changed})
    else:
      try:
        text = data.decode()
      except UnicodeDecodeError:
        binary.append(str(rel))
        continue
      path.write_text(text.replace(host, inside))
      changed.append({"file": str(rel), "text": True})
  left = [str(p.relative_to(store)) for p in (store / "home").rglob("*")
          if p.is_file() and not p.is_symlink() and host.encode() in p.read_bytes()]
  (backup / "relocate.json").parent.mkdir(parents=True, exist_ok=True)
  (backup / "relocate.json").write_text(json.dumps({"host": host, "inside": inside, "changed": changed,
                                                    "binary": binary, "left": left}, indent=1))
  print(json.dumps({"row": row, "changed": len(changed), "binary": binary, "left": left}))
  if left:
    sys.exit(f"{row}: host path still in {left}")
