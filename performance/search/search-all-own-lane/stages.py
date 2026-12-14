"""Splits one spied `search all` (spy.mjs with SPY_PLAN_ALL=1) into stages by bytes read, and lists every statement
whose plan has a SCAN of a table (not json_each, a constant row or a virtual table such as FTS5 or vec0).

  python3 -I stages.py <spy.jsonl>
"""
import json, re, sys
from collections import defaultdict


def stage(sql):
  if "vector_index_" in sql:
    return "int8 vector scan"
  if re.search(r"\bv\.vector\b|e\.vector|FROM embeddings|JOIN embeddings", sql):
    return "full vectors"
  if " MATCH " in sql:
    return "words (FTS)"
  return "tables"


stages = defaultdict(lambda: [0, 0, 0.0])
statements = {}
plans = {}
for line in open(sys.argv[1]):
  entry = json.loads(line)
  for totals in (stages[stage(entry["sql"])], statements.setdefault(entry["sql"], [0, 0, 0.0])):
    totals[0] += 1
    totals[1] += entry["ms"]
    totals[2] += entry["mb"]
  if "plan" in entry:
    plans[entry["sql"]] = entry["plan"]

print(f"total {sum(v[2] for v in stages.values()):.0f} MB, {sum(v[1] for v in stages.values()) / 1000:.1f} s, "
      f"{len(statements)} distinct statements")
for name, (calls, ms, mb) in sorted(stages.items(), key=lambda kv: -kv[1][2]):
  print(f"  {name:18s} {calls:5d} calls {ms / 1000:6.2f} s {mb:7.1f} MB")
print("\nStatements with a table SCAN, by MB:")
rows = []
for sql, (calls, ms, mb) in statements.items():
  scans = [l for l in plans.get(sql, []) if re.search(r"\bSCAN\b", l)
           and not re.search(r"json_each|CONSTANT ROW|VIRTUAL TABLE", l)]
  if scans:
    rows.append((mb, ms, calls, sql, scans))
for mb, ms, calls, sql, scans in sorted(rows, reverse=True):
  print(f"{mb:7.1f} MB {ms / 1000:5.2f} s {calls:4d}x [{stage(sql)}] {sql[:110]}")
  for line in scans:
    print(f"      {line}")
