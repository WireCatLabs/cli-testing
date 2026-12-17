"""NEED-96 A (2026-12-17): free simulation of two reach mechanisms on the 63 dev pages. No model calls, no wcat run.

  python3 -I reach_sim.py [contestant]      SB_KEYS=v5; default pages: wcat-main3 (cli-core c0c9c16 + wirecat c84dcc6)

Reads the dev pages a build already wrote and the store copy (read-only, immutable). Per variant it adds, under each of
the page's first 20 message hits, what the mechanism would show, and rescores with search_bench's accept rules:
- A, the dialog around a hit: its reply parent chain (depth), the messages that reply to it (any time), the messages
  before it in its chat (before), and more of those after it (after; the shipped lane shows 5). In a big group only
  the reply chain, replies, and the same sender's run count (the shipped later lane's gate, simplified).
- B, the newest value: in the chats of the page's first `chats` message hits, the newest message holding each of the
  question's content words (5-letter stems, prefix match), with no time window, and `next` messages after it.
Every added record costs one line (ref, time, excerpt cut to 200 characters); tokens are counted on those lines.
Never reads a held-out page: new17 questions are skipped before any page is opened.
This public copy differs from the one that ran only in the account part of the added lines' refs, a 9-digit
placeholder (the same token count).
"""
import itertools
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import idea6  # noqa: E402
import search_bench as sb  # noqa: E402

TOP_HITS = 20
SMALL_GROUP = 10
FUNCTION = set("сколько какой какая какие какое какую кто кому кем где когда как что почему зачем куда помнишь вроде "
               "итоге сделай перечисли таблицу".split())  # question scaffolding, as cli-core's question plan drops it


class Store:
  def __init__(self):
    self.con = sqlite3.connect(f"file:{idea6.STORE_DB}?mode=ro&immutable=1", uri=True)
    self.chat_cache: dict = {}
    self.small_cache: dict = {}

  def chat(self, ext: str):
    if ext not in self.chat_cache:
      self.chat_cache[ext] = self.con.execute("select id, kind from chats where external_id = ?", (ext,)).fetchone()
    return self.chat_cache[ext]

  def msg(self, chat_id: int, ext: str):
    return self.con.execute("select external_id, sent_at, reply_to_external_id, outgoing, "
                            "coalesce(cast(sender_identity_id as text), sender_chat_external_id), text, id "
                            "from messages where chat_id = ? and external_id = ? and deleted_at is null",
                            (chat_id, ext)).fetchone()

  def small(self, chat_id: int, kind: str, at: int) -> bool:
    if kind in ("dialog", "saved"):
      return True
    if kind != "group":
      return False
    key = (chat_id, at)
    if key not in self.small_cache:
      n = self.con.execute("select count(distinct s) from (select coalesce(cast(sender_identity_id as text), "
                           "sender_chat_external_id) s from messages where chat_id = ? and sent_at <= ? and "
                           "deleted_at is null order by sent_at desc limit 20)", (chat_id, at)).fetchone()[0]
      self.small_cache[key] = n <= SMALL_GROUP
    return self.small_cache[key]

  def around(self, chat_id: int, at: int, mid: int, n: int, before: bool):
    op, order = ("<", "desc") if before else (">", "asc")
    return self.con.execute(
      f"select external_id, sent_at, reply_to_external_id, outgoing, coalesce(cast(sender_identity_id as text), "
      f"sender_chat_external_id), text, id from messages where chat_id = ? and (sent_at {op} ? or (sent_at = ? and "
      f"id {op} ?)) and deleted_at is null order by sent_at {order}, id {order} limit ?",
      (chat_id, at, at, mid, n)).fetchall()

  def replies(self, chat_id: int, ext: str, n: int):
    return self.con.execute(
      "select external_id, sent_at, reply_to_external_id, outgoing, coalesce(cast(sender_identity_id as text), "
      "sender_chat_external_id), text, id from messages where chat_id = ? and reply_to_external_id = ? and "
      "deleted_at is null order by sent_at limit ?", (chat_id, ext, n)).fetchall()

  def newest_with(self, chat_id: int, stem: str):
    return self.con.execute(
      "select external_id, sent_at, reply_to_external_id, outgoing, coalesce(cast(sender_identity_id as text), "
      "sender_chat_external_id), text, id from messages where chat_id = ? and deleted_at is null and id in "
      "(select rowid from message_words where message_words match ?) order by sent_at desc, id desc limit 1",
      (chat_id, f'normalized_text : "{stem}"*')).fetchone()


def page_hits(page: dict) -> tuple[list[str], set]:
  ranks, _ = sb.wcat_reach(page)
  shown = set().union(*ranks) if ranks else set()
  hits = []
  chat = None
  for line in page["stdout"].splitlines():
    if m := re.match(r"^# ref: msg:telegram/\d+/(-?\d+)/<id>", line):
      chat = m[1]
      continue
    if line.startswith(" "):
      continue
    m = sb.REF.match(line) if line.startswith("msg:") else None
    short = re.match(r"^#(\d+) · ", line)
    if m:
      hits.append(f"{m[1]}/{m[2]}")
    elif short and chat:
      hits.append(f"{chat}/{short[1]}")
  return hits, shown


def query_stems(text: str) -> list[str]:
  ws = [w.replace("ё", "е") for w in sb.words(text) if w not in FUNCTION]
  return list(dict.fromkeys(w[:5] for w in ws))


def simulate(store: Store, hits: list[str], shown: set, stems: list[str], v: dict) -> tuple[set, list[str]]:
  added: dict[str, str] = {}
  seen = set(shown)

  def add(chat_ext: str, row):
    ref = f"{chat_ext}/{row[0]}"
    if ref not in seen:
      seen.add(ref)
      added[ref] = (row[5] or "")[:200]

  for ref in hits[:TOP_HITS]:
    chat_ext, mid = ref.split("/")
    crow = store.chat(chat_ext)
    if not crow:
      continue
    me = store.msg(crow[0], mid)
    if not me:
      continue
    small = store.small(crow[0], crow[1], me[1])
    # reply parent chain
    up, depth = me, v["parent"]
    while depth and up and up[2]:
      up = store.msg(crow[0], up[2])
      if up:
        add(chat_ext, up)
      depth -= 1
    if v["replies"]:
      for row in store.replies(crow[0], mid, v["replies"]):
        add(chat_ext, row)
    if v["before"]:
      for row in store.around(crow[0], me[1], me[6], v["before"], True):
        if small or row[4] == me[4]:
          add(chat_ext, row)
        else:
          break
    if v["after"] > 5:
      # the shipped lane shows 5 that go with the hit; simulate the extra ones past them
      for row in store.around(crow[0], me[1], me[6], v["after"], False)[5:]:
        if small or row[2] == mid:
          add(chat_ext, row)
  if v["chats"]:
    chats = list(dict.fromkeys(h.split("/")[0] for h in hits[:TOP_HITS]))[: v["chats"]]
    for chat_ext in chats:
      crow = store.chat(chat_ext)
      if not crow or (v["newest_small"] and crow[1] not in ("dialog", "saved")):
        continue
      for stem in stems:
        row = store.newest_with(crow[0], stem)
        if not row:
          continue
        add(chat_ext, row)
        for nxt in store.around(crow[0], row[1], row[6], v["next"], False) if v["next"] else []:
          add(chat_ext, nxt)
  lines = [f"  later: msg:telegram/123456789/{r} · 2026-01-01 00:00 +00:00 · {t}" for r, t in added.items()]
  return seen, lines


VARIANTS = {
  "ship": dict(parent=0, replies=0, before=0, after=5, chats=0, next=0, newest_small=False),
  "A1-reply": dict(parent=3, replies=3, before=0, after=5, chats=0, next=0, newest_small=False),
  "A2-before3": dict(parent=3, replies=3, before=3, after=5, chats=0, next=0, newest_small=False),
  "A3-before5": dict(parent=3, replies=3, before=5, after=5, chats=0, next=0, newest_small=False),
  "A4-before10": dict(parent=3, replies=3, before=10, after=5, chats=0, next=0, newest_small=False),
  "A5-b5a10": dict(parent=3, replies=3, before=5, after=10, chats=0, next=0, newest_small=False),
  "A6-before20": dict(parent=3, replies=3, before=20, after=5, chats=0, next=0, newest_small=False),
  "B1-c3n0": dict(parent=0, replies=0, before=0, after=5, chats=3, next=0, newest_small=False),
  "B2-c3n3": dict(parent=0, replies=0, before=0, after=5, chats=3, next=3, newest_small=False),
  "B3-c5n3": dict(parent=0, replies=0, before=0, after=5, chats=5, next=3, newest_small=False),
  "B4-c3n3-dialog": dict(parent=0, replies=0, before=0, after=5, chats=3, next=3, newest_small=True),
  "B5-c3n5": dict(parent=0, replies=0, before=0, after=5, chats=3, next=5, newest_small=False),
}


def main(contestant: str) -> None:
  store = Store()
  qs = {q: v for q, v in sb.questions().items() if v.get("set") != "new17"}
  pages = {q: json.loads((sb.OUT / contestant / f"{q}.json").read_text()) for q in qs}
  parsed = {q: page_hits(p) for q, p in pages.items()}
  combos = dict(VARIANTS)
  for a, b in itertools.product(["A3-before5", "A4-before10"], ["B2-c3n3", "B4-c3n3-dialog", "B5-c3n5"]):
    combos[f"{a}+{b}"] = {**VARIANTS[a], **{k: VARIANTS[b][k] for k in ("chats", "next", "newest_small")}}
  out = {}
  base_tok = sb.tokens({q: p["stdout"] for q, p in pages.items()})
  for name, v in combos.items():
    rows = {}
    texts = {}
    for q, item in qs.items():
      hits, shown = parsed[q]
      reached, lines = simulate(store, hits, shown, query_stems(item["question"]), v)
      texts[q] = "\n".join(lines)
      rows[q] = {"rule": item["accept"], "L1": sb.rule_pass(q, item["accept"], item["valid"], reached),
                 "lines": len(lines)}
    tok = sb.tokens(texts)
    for q in rows:
      rows[q]["tokens"] = base_tok[q] + tok[q]
    out[name] = rows
  base = out["ship"]
  print("| variant | dev L1 | gained | lost | list | latest | one | any | expl | median tok | p90 tok | max tok |")
  print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
  for name, rows in out.items():
    def k(r):
      return sum(x["L1"] for x in rows.values() if sb.kind(x["rule"]) == r)
    t = sorted(x["tokens"] for x in rows.values())
    gained = [q for q in rows if rows[q]["L1"] and not base[q]["L1"]]
    lost = [q for q in rows if base[q]["L1"] and not rows[q]["L1"]]
    print(f"| {name} | {sum(x['L1'] for x in rows.values())} | {len(gained)} {gained} | {len(lost)} | {k('list')} | "
          f"{k('latest')} | {k('one')} | {k('any')} | {k('explanations')} | {t[len(t) // 2]:,} | "
          f"{t[int(len(t) * 0.9)]:,} | {t[-1]:,} |")
  (sb.OUT / f"reach-sim-{contestant}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
  main(sys.argv[1] if len(sys.argv) > 1 else "wcat-main3")
