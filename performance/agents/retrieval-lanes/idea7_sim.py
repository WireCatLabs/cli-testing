"""Offline lane design: before any cli-core change, rank lists per question from the store (sqlite immutable=1, no
network, no model call) and score fusions of them. Lists per question, best first:

  stems    bm25 over message_stems, the question's stems joined by OR, stop words dropped
  stemsall the same with every stem (what idea6.py lanes measures)
  words    bm25 over message_words, the question's terms joined by OR, stop words dropped
  msgvec   the 100 messages nearest to the build's query vector
  conv     the 100 conversation chunks nearest to it, each mapped to the message of the chunk nearest to the query
           (its first message when none has a vector)

Then RRF (k = 60) of combinations, by sum and by max, and how often a key is in the top 1/10/25/100.

  RETRIEVAL_EMBED=<build>-embed <python with numpy> -I idea7_sim.py     writes OUT/sim.json, prints the table

Needs OUT/stopflags.json: {"<term>": true} for each question term that cli-core's question plan treats as a stop or
function word.
"""
import json
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idea6  # noqa: E402

OUT = idea6.OUT
STORE_URI = idea6.STORE_URI
STOPFLAGS = OUT / "stopflags.json"
SIM = OUT / "sim.json"
DEPTH = 100
K = 60


def fts(con, table: str, match: str, live: set[int]) -> list[int]:
  rows = con.execute(f"SELECT rowid FROM {table} WHERE {table} MATCH ? ORDER BY bm25({table}) LIMIT 3000", (match,))
  return [pk for (pk,) in rows if pk in live][:300]


def main() -> None:
  questions = json.loads((OUT / "questions.json").read_text())
  resolved = json.loads((OUT / "keys-resolved.json").read_text())
  stop = json.loads(STOPFLAGS.read_text())
  embeds = {q["qid"]: json.loads((idea6.embeds_dir() / f"{q['qid']}.json").read_text()) for q in questions}
  qids = [q["qid"] for q in questions]
  model = embeds[qids[0]]["key"]
  query = np.array([embeds[q]["vector"] for q in qids], dtype=np.float32)
  con = sqlite3.connect(STORE_URI, uri=True)
  started = time.time()
  live = {pk for (pk,) in con.execute(
    "SELECT m.id FROM messages m JOIN chats ch ON ch.id = m.chat_id AND ch.searchable = 1 "
    "WHERE m.deleted_at IS NULL AND m.account_id = 1")}
  lists: dict[str, dict[str, list[int]]] = {q: {} for q in qids}
  for q in qids:
    e = embeds[q]
    pairs = list(zip(e["terms"], e["stems"])) if len(e["terms"]) == len(e["stems"]) else None
    if pairs is None:
      print(f"{q}: terms and stems differ in length; stems unfiltered", file=sys.stderr)
    content = [t for t in e["terms"] if not stop.get(t)]
    stems = [s for t, s in pairs if not stop.get(t)] if pairs else e["stems"]
    quoted = " OR ".join('"' + t.replace('"', '""') + '"' for t in dict.fromkeys(content))
    lists[q]["words"] = fts(con, "message_words", f"normalized_text : ({quoted})", live) if quoted else []
    lists[q]["stems"] = fts(con, "message_stems", f"stems : ({' OR '.join(dict.fromkeys(stems))})", live) if stems else []
    lists[q]["stemsall"] = fts(con, "message_stems", f"stems : ({' OR '.join(dict.fromkeys(e['stems']))})", live)
  print(f"words and stems in {time.time() - started:.0f} s", flush=True)

  count = con.execute("SELECT count(*) FROM chunks WHERE chunkable_type = 'message' AND position = 0").fetchone()[0]
  pks = np.zeros(count, dtype=np.int64)
  vectors = np.zeros((count, query.shape[1]), dtype=np.float32)
  n = 0
  for pk, blob in con.execute(
      "SELECT k.chunkable_id, v.vector FROM chunks k JOIN embeddings v ON v.model = ? AND v.content_hash = k.content_hash "
      "WHERE k.chunkable_type = 'message' AND k.position = 0 AND k.account_id = 1", (model,)):
    if pk in live:
      pks[n] = pk
      vectors[n] = np.frombuffer(blob, dtype=np.float32)
      n += 1
  pks, vectors = pks[:n], vectors[:n]
  where = {int(pk): i for i, pk in enumerate(pks)}
  scores = vectors @ query.T
  for j, q in enumerate(qids):
    top = np.argsort(-scores[:, j])[:DEPTH]
    lists[q]["msgvec"] = [int(pks[i]) for i in top]
  print(f"{n} message vectors in {time.time() - started:.0f} s", flush=True)

  rows = con.execute(
    "SELECT k.chunkable_id, r.first_message_id, r.last_message_id, v.vector FROM chunks k "
    "CROSS JOIN conversations c ON c.id = k.chunkable_id JOIN chunk_messages r ON r.chunk_id = k.id "
    "JOIN conversation_state s ON s.chat_id = c.chat_id AND s.current_build = c.build "
    "JOIN chats ch ON ch.id = c.chat_id AND ch.searchable = 1 "
    "JOIN embeddings v ON v.model = ? AND v.content_hash = k.content_hash "
    "WHERE k.chunkable_type = 'conversation' AND ch.account_id = 1", (model,)).fetchall()
  conv = np.array([r[0] for r in rows], dtype=np.int64)
  first = np.array([r[1] for r in rows], dtype=np.int64)
  last = np.array([r[2] for r in rows], dtype=np.int64)
  cvec = np.stack([np.frombuffer(r[3], dtype=np.float32) for r in rows])
  del rows
  cscores = cvec @ query.T
  del cvec
  members: dict[int, list[int]] = {}
  for j, q in enumerate(qids):
    top = np.argsort(-cscores[:, j])[:DEPTH]
    mapped = []
    for i in top:
      c = int(conv[i])
      if c not in members:
        members[c] = [m for (m,) in con.execute(
          "SELECT message_id FROM conversation_messages WHERE conversation_id = ? ORDER BY message_id", (c,))]
      inside = [m for m in members[c] if first[i] <= m <= last[i] and m in live]
      scored = sorted(((float(scores[where[m], j]), m) for m in inside if m in where), reverse=True)
      best = [m for _, m in scored] or inside[:1]
      mapped.append(best)
    for n in (1, 2, 3):
      flat: list[int] = []
      for best in mapped:
        flat += [m for m in best[:n] if m not in flat]
      lists[q]["conv" if n == 1 else f"conv{n}"] = flat
  print(f"conversation chunks in {time.time() - started:.0f} s", flush=True)

  def fuse(q: str, names: list[str], how: str) -> list[int]:
    total: dict[int, float] = {}
    for name in names:
      weight = 1.0
      if "*" in name:
        name, w = name.split("*")
        weight = float(w)
      for rank, pk in enumerate(lists[q][name][:DEPTH]):
        vote = weight / (K + rank + 1)
        total[pk] = total.get(pk, 0) + vote if how == "sum" else max(total.get(pk, 0), vote)
    return sorted(total, key=lambda pk: -total[pk])

  def place(order: list[int], q: str):
    keys = {r["pk"] for r in resolved[q]}
    found = [i + 1 for i, pk in enumerate(order[:DEPTH]) if pk in keys]
    return min(found) if found else None

  combos = {
    "stemsall": (["stemsall"], "sum"), "stems": (["stems"], "sum"), "words": (["words"], "sum"),
    "msgvec": (["msgvec"], "sum"), "conv": (["conv"], "sum"),
    "msgvec+conv": (["msgvec", "conv"], "sum"),
    "stems+msgvec": (["stems", "msgvec"], "sum"),
    "stems+msgvec+conv": (["stems", "msgvec", "conv"], "sum"),
    "stems+msgvec+conv max": (["stems", "msgvec", "conv"], "max"),
    "words+stems+msgvec+conv": (["words", "stems", "msgvec", "conv"], "sum"),
    "stemsall+msgvec": (["stemsall", "msgvec"], "sum"),
    "stemsall+msgvec+conv": (["stemsall", "msgvec", "conv"], "sum"),
    "stemsall+msgvec+conv2": (["stemsall", "msgvec", "conv2"], "sum"),
    "stemsall+msgvec+conv3": (["stemsall", "msgvec", "conv3"], "sum"),
    "msgvec+conv2": (["msgvec", "conv2"], "sum"),
    "stemsall*0.5+msgvec+conv*0.5": (["stemsall*0.5", "msgvec", "conv*0.5"], "sum"),
    "stemsall*0.5+msgvec+conv2*0.5": (["stemsall*0.5", "msgvec", "conv2*0.5"], "sum"),
  }
  result = {"places": {}, "totals": {}}
  print("| lists | top 1 | top 10 | top 25 | top 100 |\n|---|---:|---:|---:|---:|")
  for name, (names, how) in combos.items():
    places = {q: place(fuse(q, names, how), q) for q in qids}
    result["places"][name] = places
    within = [sum(p is not None and p <= n for p in places.values()) for n in (1, 10, 25, 100)]
    result["totals"][name] = within
    print(f"| {name} | " + " | ".join(map(str, within)) + " |")
  result["lists"] = lists
  SIM.write_text(json.dumps(result))
  SIM.chmod(0o600)


if __name__ == "__main__":
  main()
