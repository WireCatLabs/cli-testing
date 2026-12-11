"""Which `later:` lines of `search all --compact` pages a gate on the next message in the chat would hide.

  python3 gate.py --store <wirecat.db> --keys <keys.json> --out <rows.json> <pages dir> [<pages dir> ...]

A pages dir holds one `<qid>.json` per question, `{"exit": 0, "stdout": "<the --compact page>"}`. The keys file maps
a question id to its answer messages, `{"<qid>": [{"chat": "<chat external id>", "msg": "<message external id>"}]}`.
The store is opened read-only (`immutable=1`). Per-line rows go to `--out` (mode 600, keep it with private data); stdout
prints totals only, so the output of a run on a private store can be published.

A `later:` line is "next in chat" when it is a message of the hit's chat and no message of that chat that is not on
the page was sent between them: what cli-core's `nextInChat` picks. Every other `later:` line (rare shared words, the
same mail thread or document title) is "other" and no rule here touches it.
"""

import argparse
import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import unquote

REF = re.compile(r"^(msg:([^/\s]+)/([^/\s]+)/([^/\s]+)/(\S+))")
LATER = re.compile(r"^\s+later: (msg:([^/\s]+)/([^/\s]+)/([^/\s]+)/(\S+))")
GAPS = (5, 15, 60)
SIZES = (3, 5, 10, 20, 50)
SMALL = 10


def ref_of(m: re.Match):
  """A ref's parts as the store holds them: a ref escapes `:` and `/` inside an id (`whatsapp%3A…`)."""
  return (m[1], *(unquote(part) for part in m.groups()[1:]))


def parse(stdout: str):
  """Hit refs in order, and each later line with the hit it sits under."""
  hits, laters, current = [], [], None
  for line in stdout.splitlines():
    if line.startswith("#") or not line.strip():
      continue
    if not line.startswith(" "):
      m = REF.match(line)
      current = ref_of(m) if m else None
      if m:
        hits.append(current)
      continue
    m = LATER.match(line)
    if m and current:
      laters.append((current, ref_of(m), len(line.encode()) + 1))
  return hits, laters


class Store:
  def __init__(self, path: str):
    self.db = sqlite3.connect(f"file:{path}?immutable=1&mode=ro", uri=True)
    self.rows, self.senders = {}, {}

  def message(self, ref):
    _, provider, account, chat, msg = ref
    key = (provider, account, chat, msg)
    if key not in self.rows:
      self.rows[key] = self.db.execute(
        "SELECT m.id, m.chat_id, m.sent_at, m.reply_to_external_id, coalesce(m.sender_identity_id, "
        "'chat:' || m.sender_chat_external_id), m.outgoing, c.kind, c.participants_count FROM messages m "
        "JOIN chats c ON c.id = m.chat_id JOIN accounts a ON a.id = m.account_id "
        "WHERE a.provider = ? AND a.external_id = ? AND c.external_id = ? AND m.external_id = ?",
        key,
      ).fetchone()
    return self.rows[key]

  def between(self, chat: int, after: int, before: int, skip: set[int]) -> int:
    ids = self.db.execute(
      "SELECT id FROM messages WHERE chat_id = ? AND sent_at > ? AND sent_at < ? AND deleted_at IS NULL",
      (chat, after, before),
    ).fetchall()
    return sum(1 for (i,) in ids if i not in skip)

  def window_senders(self, chat: int, until: int, n: int) -> int:
    """The same SELECT as cli-core's `LaterIndex.senders`: people who sent the last n messages up to the hit."""
    return self.db.execute(
      "SELECT count(DISTINCT sender) FROM (SELECT coalesce(CAST(sender_identity_id AS TEXT), 'chat:' || "
      "sender_chat_external_id) AS sender FROM messages WHERE chat_id = ? AND sent_at <= ? AND deleted_at IS NULL "
      "ORDER BY sent_at DESC LIMIT ?)",
      (chat, until, n),
    ).fetchone()[0]

  def distinct_senders(self, chat: int) -> int:
    if chat not in self.senders:
      self.senders[chat] = self.db.execute(
        "SELECT count(DISTINCT coalesce(sender_identity_id, sender_chat_external_id)) FROM messages WHERE chat_id = ?",
        (chat,),
      ).fetchone()[0]
    return self.senders[chat]


def rules(windows: list[int]):
  """Each rule says whether a next-in-chat line stays."""
  base = lambda r: r["dialog"] or r["reply"] or r["same_sender"] or r["owner"]  # noqa: E731
  out = {"always (today)": lambda r: True, "dialog or (a)(b)(c)": base}
  for n in windows:
    # Ruling C: a group with no member count is sized by the senders of its last n messages up to the hit.
    out[f"C: dialog or group <= {SMALL} (count, else senders of last {n}) or (a)(b)(c)"] = (
      lambda r, n=n: base(r) or (r["kind"] == "group" and r["members"] is None and r["window"][str(n)] <= SMALL)
      or (r["kind"] == "group" and r["members"] is not None and r["members"] <= SMALL)
    )
  for n in GAPS:
    out[f"dialog or (a)(b)(c) or (d) {n} min"] = lambda r, n=n: base(r) or r["gap_min"] <= n
  for k in SIZES:
    small = lambda r, k=k: r["size"] is None or r["size"] <= k  # noqa: E731
    out[f"dialog or group <= {k} or (a)(b)(c)"] = lambda r, s=small: base(r) or (r["kind"] == "group" and s(r))
    for n in GAPS:
      out[f"dialog or (group <= {k} and (d) {n} min) or (a)(b)(c)"] = (
        lambda r, s=small, n=n: base(r) or (r["kind"] == "group" and s(r) and r["gap_min"] <= n)
      )
  return out


def main() -> None:
  ap = argparse.ArgumentParser()
  ap.add_argument("--store", required=True)
  ap.add_argument("--keys", required=True)
  ap.add_argument("--out", required=True)
  ap.add_argument("--size", choices=["participants", "senders"], default="participants",
                  help="group size: the stored member count, or distinct senders stored when the count is unknown")
  ap.add_argument("--window", type=int, action="append", default=[],
                  help="also a ruling-C rule: a group with no count is sized by the senders of its last N messages "
                  "up to the hit, read once per chat per page at its best-ranked hit, as cli-core does (repeatable)")
  ap.add_argument("pages", nargs="+")
  args = ap.parse_args()
  store = Store(args.store)
  keys = {q: {(str(k["chat"]), str(k["msg"])) for k in ks} for q, ks in json.loads(Path(args.keys).read_text()).items()}
  rows, pages, page_bytes = [], 0, 0
  for folder in args.pages:
    for path in sorted(Path(folder).glob("*.json")):
      run = json.loads(path.read_text())
      if run.get("exit") != 0:
        continue
      qid, pages, page_bytes = path.stem, pages + 1, page_bytes + len(run["stdout"].encode())
      hits, laters = parse(run["stdout"])
      hit_keys = {(h[3], h[4]) for h in hits}
      skip = {row[0] for h in hits if (row := store.message(h))}
      sized = {}
      for hit, later, size in laters:
        h, l = store.message(hit), store.message(later)
        row = {"pages": folder, "qid": qid, "bytes": size, "source": "other",
               "key_only_here": (later[3], later[4]) in keys.get(qid, set()) and (later[3], later[4]) not in hit_keys}
        if h and l and h[1] == l[1] and store.between(h[1], h[2], l[2], skip) == 0:
          count = h[7] if h[7] is not None else (store.distinct_senders(h[1]) if args.size == "senders" else None)
          row |= {"source": "next", "kind": h[6], "dialog": h[6] in ("dialog", "private", "saved"),
                  "reply": l[3] is not None and str(l[3]) == hit[4], "same_sender": l[4] is not None and l[4] == h[4],
                  "owner": bool(l[5]), "gap_min": (l[2] - h[2]) / 60_000, "size": count, "members": h[7]}
          passes = row["dialog"] or row["reply"] or row["same_sender"] or row["owner"]
          if args.window and h[6] == "group" and h[7] is None and not passes:
            if h[1] not in sized:
              sized[h[1]] = {str(n): store.window_senders(h[1], h[2], n) for n in args.window}
            row["window"] = sized[h[1]]
        rows.append(row)
  out = Path(args.out)
  out.write_text(json.dumps(rows, indent=1))
  out.chmod(0o600)
  nexts = [r for r in rows if r["source"] == "next"]
  print(f"pages {pages}, page bytes {page_bytes:,}, later lines {len(rows)} ({len(nexts)} next in chat), "
        f"key only in a later line {sum(r['key_only_here'] for r in rows)} "
        f"({sum(r['key_only_here'] for r in nexts)} next in chat)")
  kinds = {}
  for r in nexts:
    kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
  print("next-in-chat lines by chat kind:", dict(sorted(kinds.items())))
  print("| rule | next lines hidden | bytes hidden | % of page bytes | key-only cases lost |")
  print("| --- | ---: | ---: | ---: | ---: |")
  for name, keep in rules(args.window).items():
    hidden = [r for r in nexts if not keep(r)]
    lost = sum(r["key_only_here"] for r in hidden)
    saved = sum(r["bytes"] for r in hidden)
    print(f"| {name} | {len(hidden)} | {saved:,} | {100 * saved / max(page_bytes, 1):.1f}% | {lost} |")


if __name__ == "__main__":
  main()
