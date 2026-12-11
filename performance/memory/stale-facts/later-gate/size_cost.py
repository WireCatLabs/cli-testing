"""What ruling C's size query costs: the SELECT of cli-core's `LaterIndex.senders`, run for every top-5 hit of saved
`--compact` pages that sits in a group with no member count.

  python3 size_cost.py <wirecat.db> <pages dir> [--window 20]

The store is opened read-only (`immutable=1`). Prints the query plan and totals only: first call and warm call (median
of 20 calls) in milliseconds.
"""

import argparse
import json
import re
import sqlite3
import statistics
import time
from pathlib import Path
from urllib.parse import unquote

REF = re.compile(r"^msg:([^/\s]+)/([^/\s]+)/([^/\s]+)/(\S+)")
SENDERS = (
  "SELECT count(DISTINCT sender) AS n FROM (SELECT coalesce(CAST(sender_identity_id AS TEXT), 'chat:' || "
  "sender_chat_external_id) AS sender FROM messages WHERE chat_id = ? AND sent_at <= ? AND deleted_at IS NULL "
  "ORDER BY sent_at DESC LIMIT ?)"
)


def main() -> None:
  ap = argparse.ArgumentParser()
  ap.add_argument("store")
  ap.add_argument("pages")
  ap.add_argument("--window", type=int, default=20)
  args = ap.parse_args()
  db = sqlite3.connect(f"file:{args.store}?immutable=1&mode=ro", uri=True)
  pages = sorted(Path(args.pages).glob("*.json"))
  hits = []
  for path in pages:
    run = json.loads(path.read_text())
    if run.get("exit") != 0:
      continue
    top = [line for line in run["stdout"].splitlines() if line and not line.startswith(("#", " "))][:5]
    for line in top:
      m = REF.match(line)
      if not m:
        continue
      row = db.execute(
        "SELECT m.chat_id, m.sent_at FROM messages m JOIN chats c ON c.id = m.chat_id JOIN accounts a "
        "ON a.id = m.account_id WHERE a.provider = ? AND a.external_id = ? AND c.external_id = ? AND m.external_id = ? "
        "AND c.kind = 'group' AND c.participants_count IS NULL",
        tuple(unquote(part) for part in m.groups()),
      ).fetchone()
      if row:
        hits.append(row)
  if not hits:
    print("no top-5 hit in a group with no member count")
    return
  plan = db.execute(f"EXPLAIN QUERY PLAN {SENDERS}", (0, 0, args.window)).fetchall()
  first, warm = [], []
  for chat, at in hits:
    started = time.perf_counter()
    db.execute(SENDERS, (chat, at, args.window)).fetchone()
    first.append((time.perf_counter() - started) * 1000)
    runs = []
    for _ in range(20):
      started = time.perf_counter()
      db.execute(SENDERS, (chat, at, args.window)).fetchone()
      runs.append((time.perf_counter() - started) * 1000)
    warm.append(statistics.median(runs))
  p95 = lambda xs: sorted(xs)[min(len(xs) - 1, int(0.95 * len(xs)))]  # noqa: E731
  print(f"plan: {[row[-1] for row in plan]}")
  print(f"top-5 hits in groups with no member count: {len(hits)} on {len(pages)} pages")
  print(f"first call ms: median {statistics.median(first):.3f}, p95 {p95(first):.3f}, max {max(first):.3f}")
  print(f"warm call ms: median {statistics.median(warm):.3f}, p95 {p95(warm):.3f}, max {max(warm):.3f}")


if __name__ == "__main__":
  main()
