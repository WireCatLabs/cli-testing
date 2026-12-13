"""Fusion offline: wcat's own words-lane order (a words pass of idea6, model hidden) fused with the message-vector and
conversation-chunk lists idea7_sim.py took from the store copy, by several rules, scored as the key's place. Shows
which fusion to build before a messages pass costs ten minutes. Prints counts only.

  python3 -I idea7_fuse.py <words pass label>
"""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402

OUT = idea6.OUT
STORE_URI = idea6.STORE_URI
K = 60


def main() -> None:
  label = sys.argv[1]
  sim = json.loads((OUT / "sim.json").read_text())
  resolved = json.loads((OUT / "keys-resolved.json").read_text())
  con = sqlite3.connect(STORE_URI, uri=True)
  chats = {ext: pk for pk, ext in con.execute("SELECT id, external_id FROM chats WHERE account_id = 1")}
  words: dict[str, list[int]] = {}
  for qid in sim["lists"]:
    r = json.loads((OUT / label / f"{qid}.json").read_text())
    items = (json.loads(r["stdout"]).get("items") or []) if r["exit"] == 0 else []
    pks = []
    for item in items:
      if item.get("kind") != "message":
        continue
      _, _, chat, msg = item["ref"].split("/")[:4]
      row = con.execute("SELECT id FROM messages WHERE chat_id = ? AND external_id = ?", (chats.get(chat), msg)).fetchone()
      if row:
        pks.append(row[0])
    words[qid] = pks

  def fuse(qid: str, lists: list[tuple[list[int], float]], how: str) -> list[int]:
    total: dict[int, float] = {}
    for order, weight in lists:
      for rank, pk in enumerate(order[:100]):
        vote = weight / (K + rank + 1)
        total[pk] = max(total.get(pk, 0), vote) if how == "max" and pk in total else total.get(pk, 0) + vote
    return sorted(total, key=lambda pk: -total[pk])

  rules = {
    "msgvec": lambda q: fuse(q, [(sim["lists"][q]["msgvec"], 1)], "sum"),
    "words": lambda q: fuse(q, [(words[q], 1)], "sum"),
    "words+msgvec sum": lambda q: fuse(q, [(words[q], 1), (sim["lists"][q]["msgvec"], 1)], "sum"),
    "words+msgvec max": lambda q: fuse(q, [(words[q], 1), (sim["lists"][q]["msgvec"], 1)], "max"),
    "words+msgvec+conv sum": lambda q: fuse(
      q, [(words[q], 1), (sim["lists"][q]["msgvec"], 1), (sim["lists"][q]["conv"], 1)], "sum"),
    "words+msgvec+conv max": lambda q: fuse(
      q, [(words[q], 1), (sim["lists"][q]["msgvec"], 1), (sim["lists"][q]["conv"], 1)], "max"),
    "msgvec+conv sum, words max": lambda q: fuse_split(q),
    "words + (msgvec+conv as one list)": lambda q: fuse(
      q, [(words[q], 1), (fuse(q, [(sim["lists"][q]["msgvec"], 1), (sim["lists"][q]["conv"], 1)], "sum"), 1)], "sum"),
    "words + msgvec": lambda q: fuse(q, [(words[q], 1), (sim["lists"][q]["msgvec"], 1)], "sum"),
  }

  def fuse_split(q: str) -> list[int]:
    # Vectors vote together; the words list's vote only lifts a hit to its own place, never adds.
    total: dict[int, float] = {}
    for order in (sim["lists"][q]["msgvec"], sim["lists"][q]["conv"]):
      for rank, pk in enumerate(order[:100]):
        total[pk] = total.get(pk, 0) + 1 / (K + rank + 1)
    for rank, pk in enumerate(words[q][:100]):
      total[pk] = max(total.get(pk, 0), 1 / (K + rank + 1))
    return sorted(total, key=lambda pk: -total[pk])

  print(f"| fusion ({label}) | top 1 | top 10 | top 25 | top 100 |\n|---|---:|---:|---:|---:|")
  for name, rule in rules.items():
    places = []
    for q in sim["lists"]:
      keys = {r["pk"] for r in resolved[q]}
      order = rule(q)
      found = [i + 1 for i, pk in enumerate(order[:100]) if pk in keys]
      places.append(min(found) if found else None)
    print(f"| {name} | " + " | ".join(str(sum(p is not None and p <= n for p in places)) for n in (1, 10, 25, 100)) + " |")


if __name__ == "__main__":
  main()
