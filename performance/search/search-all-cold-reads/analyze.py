"""Bytes read per table and per statement from an strace of a search (pread64 offsets -> pages -> dbstat names).

strace -f -y -e trace=pread64,write -o trace.txt with WIRECAT_SQL_SLOW_MS=0; needs pagemap.csv from
`sqlite3 -readonly -csv <store> "select pageno, name, pagetype from dbstat"` in the working directory.
"""
import csv, re, sys
from collections import Counter, defaultdict
trace, err = sys.argv[1], sys.argv[2]
names = {}
for row in csv.reader(open("pagemap.csv")):
  names[int(row[0])] = row[1]
sqls = [l.rstrip("\n") for l in open(err) if l.startswith("sql ")]
pread = re.compile(r"^(\d+) (\S+) pread64\(\d+<([^>]*)>, .*, (\d+), (\d+)\) = (\d+)")
write2 = re.compile(r"^(\d+) (\S+) write\(2<[^>]*>, \"sql ")
seen = set()
seg_pages = Counter(); seg_new = Counter(); seg_tables = defaultdict(Counter)
total_tables = Counter(); total_new = Counter()
segments = []
idx = 0
wal = 0
def flush(label):
  segments.append((label, sum(seg_pages.values()), sum(seg_new.values()), dict(seg_new)))
  seg_pages.clear(); seg_new.clear()
for line in open(trace, errors="replace"):
  m = pread.match(line)
  if m:
    path, size, off = m.group(3), int(m.group(4)), int(m.group(5))
    if path.endswith("-wal"):
      wal += 1; continue
    if not path.endswith("wirecat.db"): continue
    page = off // 4096 + 1
    name = names.get(page, "?free/new")
    seg_pages[name] += 1
    total_tables[name] += 1
    if page not in seen:
      seen.add(page); seg_new[name] += 1; total_new[name] += 1
    continue
  if write2.match(line):
    flush(sqls[idx] if idx < len(sqls) else "?"); idx += 1
flush("(after last sql)")
print("statements logged", len(sqls), "writes matched", idx, "wal preads", wal)
print("TOTAL preads", sum(total_tables.values()), "unique pages", len(seen), "MB unique", round(len(seen)*4096/1e6))
print("\n# unique MB by btree")
for k, v in total_new.most_common(30):
  print(f"{v*4096/1e6:9.1f} MB  {total_tables[k]:8d} preads  {k}")
print("\n# statements by unique pages")
for label, preads, new, tables in sorted(segments, key=lambda s: -s[2])[:40]:
  top = ", ".join(f"{k}:{v*4096/1e6:.0f}" for k, v in Counter(tables).most_common(3))
  print(f"{new*4096/1e6:8.1f} MB new {preads:7d} preads | {label[:230]} | {top}")
