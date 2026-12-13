"""Offline: may a conversation chunk only ADD messages the two message lanes missed? Store read with sqlite
immutable=1, no network, no model call.

Lists per question: wcat's own words-lane order (an idea6.py words pass, model hidden), msgvec from idea7_sim.py's
sim.json, and the conversation-chunk lane as cli-core builds it: the best chunk per conversation, the 100 best
conversations. Each chunk keeps all its live members with their message-vector score and their stems bm25 for the
question's stems (MATCH with rowid IN the members), so mappings can be compared:

  vec    the member nearest to the query vector
  words  the member with the best stems bm25 among those matching any stem; the vec member when none matches

Fusions (RRF k = 60, top 100 of each list), scored as the best key's place:

  base         words + msgvec
  full-<map>   + the chunk list as a third full vote, to calibrate against the real pass
  g1-<map>-w   a chunk's mapped member votes w/(k+r+1) (r = the chunk's place) only if neither lane found it
  g2-<map>-w   the same with the chunk's best member that neither lane found (skipping found ones)

  RETRIEVAL_EMBED=<build>-embed <python with numpy> -I idea8_sim.py <words pass label, e.g. final-words>
Writes OUT/idea8-chunks.json (per question, the chunk lane with members; private) and prints the table.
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
SIM = OUT / "sim.json"
STOPFLAGS = OUT / "stopflags.json"
CHUNKS = OUT / "idea8-chunks.json"
K = 60
DEPTH = 100


def words_order(con, label: str, qids: list[str]) -> dict[str, list[int]]:
  chats = {ext: pk for pk, ext in con.execute("SELECT id, external_id FROM chats WHERE account_id = 1")}
  out = {}
  for qid in qids:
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
    out[qid] = pks
  return out


def build_chunks(con, qids: list[str], embeds: dict, stop: dict) -> dict:
  model = embeds[qids[0]]["key"]
  query = np.array([embeds[q]["vector"] for q in qids], dtype=np.float32)
  started = time.time()
  live = {pk for (pk,) in con.execute(
    "SELECT m.id FROM messages m JOIN chats ch ON ch.id = m.chat_id AND ch.searchable = 1 "
    "WHERE m.deleted_at IS NULL AND m.account_id = 1")}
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
  cscores = np.stack([np.frombuffer(r[3], dtype=np.float32) for r in rows]) @ query.T
  del rows
  print(f"{len(conv)} conversation chunks scored in {time.time() - started:.0f} s", flush=True)
  result = {}
  for j, q in enumerate(qids):
    order = np.argsort(-cscores[:, j])
    seen, picked = set(), []
    for i in order:
      c = int(conv[i])
      if c in seen:
        continue
      seen.add(c)
      picked.append(int(i))
      if len(picked) == DEPTH:
        break
    e = embeds[q]
    pairs = list(zip(e["terms"], e["stems"])) if len(e["terms"]) == len(e["stems"]) else []
    stems = list(dict.fromkeys(s for t, s in pairs if not stop.get(t))) or list(dict.fromkeys(e["stems"]))
    chunks = []
    for i in picked:
      members = [m for (m,) in con.execute(
        "SELECT message_id FROM conversation_messages WHERE conversation_id = ? AND message_id BETWEEN ? AND ? "
        "ORDER BY message_id", (int(conv[i]), int(first[i]), int(last[i]))) if m in live]
      vec = {}
      for pk, blob in con.execute(
          "SELECT k.chunkable_id, v.vector FROM chunks k JOIN embeddings v ON v.model = ? AND v.content_hash = "
          "k.content_hash WHERE k.chunkable_type = 'message' AND k.position = 0 AND k.chunkable_id IN "
          "(SELECT value FROM json_each(?))", (model, json.dumps(members))):
        vec[pk] = float(np.frombuffer(blob, dtype=np.float32) @ query[j])
      bm = {}
      if stems and members:
        for pk, score in con.execute(
            "SELECT rowid, bm25(message_stems) FROM message_stems WHERE message_stems MATCH ? AND rowid IN "
            "(SELECT value FROM json_each(?))", (f"stems : ({' OR '.join(stems)})", json.dumps(members))):
          bm[pk] = score
      chunks.append({"conv": int(conv[i]), "score": float(cscores[i, j]),
                     "members": [{"pk": m, "vec": vec.get(m), "bm25": bm.get(m)} for m in members]})
    result[q] = chunks
  print(f"chunk members in {time.time() - started:.0f} s", flush=True)
  return result


def mapped(chunk: dict, how: str) -> list[int]:
  """The chunk's members, best first, by the mapping."""
  ms = chunk["members"]
  by_vec = sorted(ms, key=lambda m: -(m["vec"] if m["vec"] is not None else -9))
  if how == "vec":
    return [m["pk"] for m in by_vec]
  matched = sorted((m for m in ms if m["bm25"] is not None), key=lambda m: m["bm25"])
  rest = [m for m in by_vec if m["bm25"] is None]
  return [m["pk"] for m in matched + rest]


def main() -> None:
  label = sys.argv[1]
  questions = json.loads((OUT / "questions.json").read_text())
  resolved = json.loads((OUT / "keys-resolved.json").read_text())
  qids = [q["qid"] for q in questions]
  embeds = {q: json.loads((idea6.embeds_dir() / f"{q}.json").read_text()) for q in qids}
  sim = json.loads(SIM.read_text())
  con = sqlite3.connect(STORE_URI, uri=True)
  if CHUNKS.exists():
    chunks = json.loads(CHUNKS.read_text())
  else:
    chunks = build_chunks(con, qids, embeds, json.loads(STOPFLAGS.read_text()))
    CHUNKS.write_text(json.dumps(chunks))
    CHUNKS.chmod(0o600)
  words = words_order(con, label, qids)

  def fuse(q: str, chunk_rule: str | None) -> list[int]:
    total: dict[int, float] = {}
    for order in (words[q][:DEPTH], sim["lists"][q]["msgvec"][:DEPTH]):
      for rank, pk in enumerate(order):
        total[pk] = total.get(pk, 0) + 1 / (K + rank + 1)
    if chunk_rule:
      kind, how, w = chunk_rule.split("-")
      w = float(w)
      found = set(total)
      added: set[int] = set()
      for rank, chunk in enumerate(chunks[q]):
        members = mapped(chunk, how)
        if not members:
          continue
        if kind == "full":
          pick = members[0]
          if pick in added:
            continue
          added.add(pick)
          total[pick] = total.get(pick, 0) + w / (K + rank + 1)
          continue
        pick = members[0] if kind == "g1" else next((m for m in members if m not in found and m not in added), None)
        if pick is None or pick in found or pick in added:
          continue
        added.add(pick)
        total[pick] = w / (K + rank + 1)
    return sorted(total, key=lambda pk: -total[pk])

  rules = {"base": None}
  for how in ("vec", "words"):
    rules[f"full-{how}"] = f"full-{how}-1"
    for kind in ("g1", "g2"):
      for w in ("0.25", "0.5", "1"):
        rules[f"{kind}-{how}-{w}"] = f"{kind}-{how}-{w}"
  any_member = sum(any(m["pk"] in {r["pk"] for r in resolved[q]} for c in chunks[q] for m in c["members"]) for q in qids)
  print(f"any member of the 100 chunks is a key: {any_member} of {len(qids)}")
  print(f"| fusion ({label}) | top 1 | top 10 | top 25 | top 100 |\n|---|---:|---:|---:|---:|")
  places_all = {}
  for name, rule in rules.items():
    places = {}
    for q in qids:
      keys = {r["pk"] for r in resolved[q]}
      found = [i + 1 for i, pk in enumerate(fuse(q, rule)[:DEPTH]) if pk in keys]
      places[q] = min(found) if found else None
    places_all[name] = places
    print(f"| {name} | " + " | ".join(str(sum(p is not None and p <= n for p in places.values()))
                                      for n in (1, 10, 25, 100)) + " |")
  (OUT / "idea8-sim-places.json").write_text(json.dumps(places_all))
  (OUT / "idea8-sim-places.json").chmod(0o600)


if __name__ == "__main__":
  main()
