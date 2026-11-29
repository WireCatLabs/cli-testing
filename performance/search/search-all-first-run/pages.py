"""Which tables, and which SQL statements, a run read for the first time: the cold-cache cost of each.

Needs a strace with the statements marked: a temporary edit to cli-core's dist/store/drivers/node-sqlite.js
writes `Q <sql>` to stderr before each statement runs (see the README). Then:
  strace -f -qq -s 300 -e trace=pread64,write,openat -o run.txt node <wcat-wirecat.js> search all ok ...
  python3 pages.py <copy of wirecat.db> run.txt [top]
The store copy is opened read only to map each page to its table or index with SQLite's dbstat.
"""
import array
import re
import sqlite3
import sys

store, trace = sys.argv[1], sys.argv[2]
top = int(sys.argv[3]) if len(sys.argv) > 3 else 15
db = sqlite3.connect(f"file:{store}?mode=ro", uri=True)
names = {}
owner = array.array("i", [-1]) * (db.execute("pragma page_count").fetchone()[0] + 2)
for name, pageno in db.execute("select name, pageno from dbstat"):
    owner[pageno] = names.setdefault(name, len(names))
table_of = {index: name for name, index in names.items()}
fd, statement, seen, new, read, tables = None, "(before the first statement)", set(), {}, {}, {}
for line in open(trace, errors="replace"):
    opened = re.search(r'openat\(AT_FDCWD, "([^"]+)".*= (\d+)$', line)
    if opened:
        if opened.group(1).endswith("/wirecat.db"):
            fd = opened.group(2)
        continue
    marked = re.search(r'write\(2, "Q (.*?)(\\n|")', line)
    if marked:
        statement = re.sub(r"\s+", " ", marked.group(1))[:200]
        continue
    hit = re.search(r"pread64\((\d+), .*?, (\d+), (\d+)\) = (\d+)", line)
    if not hit or hit.group(1) != fd:
        continue
    read[statement] = read.get(statement, 0) + 4096
    page = int(hit.group(3)) // 4096 + 1
    if page in seen:
        continue
    seen.add(page)
    new[statement] = new.get(statement, 0) + 4096
    table = table_of.get(owner[page], "?")
    tables.setdefault(statement, {})[table] = tables.get(statement, {}).get(table, 0) + 4096
for sql, size in sorted(new.items(), key=lambda kv: -kv[1])[:top]:
    where = ", ".join(f"{t} {v / 2**20:.1f}" for t, v in sorted(tables[sql].items(), key=lambda kv: -kv[1])[:3])
    print(f"{size / 2**20:7.1f} MB new / {read[sql] / 2**20:7.1f} MB read  [{where}]\n      {sql}")
print(f"distinct MB {len(seen) * 4096 / 2**20:.0f}")
