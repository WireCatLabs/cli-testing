"""NEED-96 B (2026-12-17): the time of cli-core's `newestOfSame` (src/store/sqlite/later.ts) over the 20 hits of a page,
warm and cold. No model calls.

  python3 -I nos_measure.py extract     copy documents, emails, email_threads, accounts out of the live store (read-only)
  python3 -I nos_measure.py run         time the two paths, 20 anchors each, cold (page cache dropped) then warm

The bench store copy holds no documents and no mail, so the lookup never runs there. The extract is the owner's live
tables (1,534 documents, 291,136 mails), read with mode=ro; the live file is never written and its cache never dropped:
the cold runs drop the extract's pages only (posix_fadvise DONTNEED, no root needed). `scaled` repeats the documents
30 times (titles made unique) to show how the title path grows with a bigger library. The SQL is later.ts's, run
through Python's sqlite3; the title comparison is later.ts's titleWords (case and spacing folded).
Timings in reviews/search-bench-v5/nos-timing.json (no texts, no titles).
"""
import json
import os
import re
import sqlite3
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIVE = Path.home() / ".local/share/WireCat/wirecat.db"
DIR = ROOT / "tmp" / "nos-extract"
DB = DIR / "extract.db"
SCALED = DIR / "scaled.db"
OUT = ROOT / "reviews" / "search-bench-v5" / "nos-timing.json"
TABLES = ("accounts", "documents", "emails", "email_threads")
SCALE = 30

DOCUMENT_AT = "coalesce(d.external_updated_at, d.updated_at)"
MAIL_AT = "coalesce(e.sent_at, e.received_at)"
LIVE_DOCUMENT = ("d.deleted_at IS NULL AND d.kind <> 'folder' AND coalesce(json_extract(d.metadata, '$.catalog.active'), "
                 "1) = 1")
MAILS = (f"SELECT 'mail' AS kind, e.id, {MAIL_AT} AS at, coalesce(e.subject, '') || char(10) || "
         "coalesce(e.body_text, e.snippet, '') AS text, e.external_id AS message, t.external_id AS chat_ref, "
         "a.provider, a.external_id AS account, e.email_thread_id AS thread FROM emails e "
         "JOIN email_threads t ON t.id = e.email_thread_id JOIN accounts a ON a.id = e.account_id")
MAIL_SQL = (f"{MAILS} WHERE e.email_thread_id = ? AND {MAIL_AT} > ? AND {MAIL_AT} <= ? AND e.deleted_at IS NULL "
            f"AND t.deleted_at IS NULL AND coalesce(e.draft, 0) = 0 ORDER BY {MAIL_AT} DESC, e.id DESC LIMIT 1")
TITLE_SQL = (f"SELECT d.id, d.title FROM documents d WHERE {DOCUMENT_AT} > ? AND {DOCUMENT_AT} <= ? AND "
             f"{LIVE_DOCUMENT} AND d.title IS NOT NULL ORDER BY {DOCUMENT_AT} DESC, d.id DESC")
DOC_SQL = "SELECT d.id, d.body, d.title FROM documents d WHERE d.id = ?"


def title_words(title: str) -> str:
  return " ".join(re.findall(r"\w+", title.lower().replace("ё", "е")))


def extract() -> None:
  if DB.exists():
    sys.exit(f"{DB} exists")
  DIR.mkdir(parents=True, exist_ok=True)
  con = sqlite3.connect(DB)
  con.execute(f"ATTACH 'file:{LIVE}?mode=ro' AS live")
  for table in TABLES:
    sql = con.execute("select sql from live.sqlite_master where type='table' and name=?", (table,)).fetchone()[0]
    con.execute(sql)
    con.execute(f"INSERT INTO main.{table} SELECT * FROM live.{table}")
    for (isql,) in con.execute("select sql from live.sqlite_master where type='index' and tbl_name=? and sql is not "
                               "null", (table,)).fetchall():
      con.execute(isql)
  con.commit()
  con.execute("DETACH live")
  con.close()
  # The scaled copy: the same documents SCALE times, each copy's title made its own.
  scaled = sqlite3.connect(SCALED)
  scaled.execute(f"ATTACH '{DB}' AS src")
  sql = scaled.execute("select sql from src.sqlite_master where type='table' and name='documents'").fetchone()[0]
  scaled.execute(sql)
  cols = [r[1] for r in scaled.execute("pragma src.table_info(documents)")]
  rest = ", ".join(c for c in cols if c not in ("id", "external_id", "title"))
  for n in range(SCALE):
    scaled.execute(f"INSERT INTO main.documents (external_id, title, {rest}) SELECT external_id || ':{n}', "
                   f"CASE WHEN {n} = 0 THEN title ELSE title || ' copy {n}' END, {rest} FROM src.documents")
  scaled.commit()
  scaled.close()
  print(f"{DB}: {DB.stat().st_size / 1e6:.0f} MB; {SCALED}: {SCALED.stat().st_size / 1e6:.0f} MB")


def drop_cache(path: Path) -> None:
  for p in (path, Path(str(path) + "-wal"), Path(str(path) + "-shm")):
    if p.exists():
      fd = os.open(p, os.O_RDONLY)
      os.fsync(fd)
      os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
      os.close(fd)


def anchors(con: sqlite3.Connection) -> tuple[list, list]:
  now = int(time.time() * 1000)
  docs = [r for r in con.execute(f"SELECT d.id, {DOCUMENT_AT}, d.title FROM documents d WHERE d.title IS NOT NULL "
                                 f"AND {LIVE_DOCUMENT} ORDER BY {DOCUMENT_AT}").fetchall()
          if len(title_words(r[2]).split()) >= 3]
  # 20 spread over time, oldest included: an old anchor reads every newer title (the worst case on a page).
  doc_anchors = [(docs[i * len(docs) // 20][1], docs[i * len(docs) // 20][2], now) for i in range(20)]
  mails = con.execute(f"SELECT e.email_thread_id, {MAIL_AT} FROM emails e WHERE e.id % 997 = 0 AND "
                      f"e.email_thread_id IS NOT NULL ORDER BY e.id LIMIT 20").fetchall()
  return doc_anchors, [(t, at, now) for t, at in mails]


def run_titles(con, items) -> tuple[float, int]:
  started, read = time.perf_counter(), 0
  for after, title, until in items:
    wanted = title_words(title)
    rows = con.execute(TITLE_SQL, (after, until)).fetchall()
    read += len(rows)
    found = next((r for r in rows if title_words(r[1]) == wanted), None)
    if found:
      con.execute(DOC_SQL, (found[0],)).fetchone()
  return time.perf_counter() - started, read


TITLES_SQL = "SELECT d.id, d.title FROM documents d WHERE d.title IS NOT NULL"
FIXED_SQL = (f"SELECT d.id, d.body, d.title FROM documents d WHERE d.id IN ({{}}) AND {DOCUMENT_AT} > ? AND "
             f"{DOCUMENT_AT} <= ? AND {LIVE_DOCUMENT} ORDER BY {DOCUMENT_AT} DESC, d.id DESC LIMIT 1")


def run_fixed(con, items) -> tuple[float, int]:
  """The fix: one scan of id and title per page (no column past the body, so no overflow page is read), titles folded
  once, then per anchor the newest live document among the few whose title matches, LIMIT 1."""
  started = time.perf_counter()
  by_title: dict = {}
  for doc_id, title in con.execute(TITLES_SQL):
    by_title.setdefault(title_words(title), []).append(doc_id)
  read = len(by_title)
  for after, title, until in items:
    ids = by_title.get(title_words(title), [])
    if ids:
      con.execute(FIXED_SQL.format(", ".join("?" * len(ids))), (*ids, after, until)).fetchone()
  return time.perf_counter() - started, read


def run_mails(con, items) -> float:
  started = time.perf_counter()
  for thread, after, until in items:
    con.execute(MAIL_SQL, (thread, after, until)).fetchone()
  return time.perf_counter() - started


def run(only: set | None = None) -> None:
  """Times each path; with `only`, those paths alone, merged into the timings already written."""
  out = json.loads(OUT.read_text()) if only and OUT.exists() else {}
  for name, path in (("owner", DB), ("scaled", SCALED)):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    docs, mails = anchors(con) if name == "owner" else (anchors(sqlite3.connect(f"file:{DB}?mode=ro", uri=True))[0],
                                                         [])
    con.close()
    n_docs = sqlite3.connect(f"file:{path}?mode=ro", uri=True).execute("select count(*) from documents").fetchone()[0]
    res = out.get(name, {}) | {"documents": n_docs}
    for label, fn, items in (("title", run_titles, docs), ("title_fixed", run_fixed, docs), ("mail", run_mails, mails)):
      if only and label not in only:
        continue
      if not items:
        continue
      cold, warm, rows = [], [], 0
      for _ in range(5):
        drop_cache(path)
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        got = fn(con, items)
        cold.append(got[0] if isinstance(got, tuple) else got)
        for _ in range(3):
          got = fn(con, items)
          warm.append(got[0] if isinstance(got, tuple) else got)
          rows = got[1] if isinstance(got, tuple) else rows
        con.close()
      res[label] = {"anchors": len(items), "cold_ms_per_page": round(statistics.median(cold) * 1000, 1),
                    "cold_ms_max": round(max(cold) * 1000, 1),
                    "warm_ms_per_page": round(statistics.median(warm) * 1000, 1), "titles_read_per_page": rows}
    out[name] = res
  OUT.write_text(json.dumps(out, indent=1))
  print(json.dumps(out, indent=1))


if __name__ == "__main__":
  if sys.argv[1] == "extract":
    extract()
  else:
    run(set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None)
