"""IDEA-6, retrieval only (2026-12-10): for every keyed question of keys-v2.json, where each search lane ranks the key
messages, with the question text as the query. No agent, no model call, no network: the CLI runs in find1_measure's
jail (store through a throwaway overlay, network unshared), the store copy is read by sqlite with immutable=1.

  python3 -I idea6.py prep                      questions.json, keys-resolved.json (stops if a key does not resolve)
  python3 -I idea6.py run <label> [qid,…]       one CLI pass in the jail; labels in LABELS
  wcatbench/.venv/bin/python -I idea6.py lanes  raw word, stem, message-vector and conversation-vector ranks
  python3 -I idea6.py report                    reviews/idea6-retrieval.md
  python3 -I idea6.py selftest                  the page scorer on synthetic pages (normal, one-chat grouped, fold)

Every file it writes stays under OUT (private) or is REPORT.
"""
import json
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find1_measure as f1  # noqa: E402

ROOT = f1.ROOT
OUT = ROOT / "reviews/idea6"
REPORT = ROOT / "reviews/idea6-retrieval.md"
KEYS = ROOT / "keys-v2.json"
STORE_DB = f1.STORE_HOME / ".local/share/WireCat/wirecat.db"
STORE_URI = f"file:{STORE_DB}?immutable=1&mode=ro"
INNER = ROOT / "idea6_inner.py"
EMBED = ROOT / "idea6_embed.mjs"
BUILDS = {
  "s2": {"prefix": ROOT / "tools/wcat-full", "bin": ROOT / "tools/wcat-full-bin"},
  "fold": {"prefix": ROOT / "tools/wcat-fold-8e3f524-08191f8-fc43019",
           "bin": ROOT / "tools/wcat-fold-8e3f524-08191f8-fc43019-bin"},
}
MSGS = ["wcat", "search", "all", "{q}", "--only", "messages", "--json", "--limit", "100"]
# The page an agent reads: the skill of both builds says `wcat search all '<question>' --compact`.
PAGE = ["wcat", "search", "all", "{q}", "--compact"]
# label: build, whether the model folder is hidden (meaning skipped, so only the words lane runs), command.
# wcat has no `search conversations` (tg-cli has, not run here: `search all` never reads conversation chunks), so the
# conversation-chunk lane is scored in `lanes` from the build's own query vector.
LABELS = {
  "fold-page": ("fold", False, PAGE),
  "s2-page": ("s2", False, PAGE),
  "fold-msgs": ("fold", False, MSGS),
  "fold-words": ("fold", True, MSGS),
  "s2-msgs": ("s2", False, MSGS),
  "s2-words": ("s2", True, MSGS),
  "embed": ("fold", False, None),
}
# IDEA-7 (2026-12-10): more builds by name, from builds.json ({"<build>": "<prefix folder>"}); each gets the labels
# <build>-page, <build>-msgs, <build>-words and <build>-embed (its query vectors under <build>-embed/).
EXTRA = ROOT / "reviews/idea6/builds.json"
if EXTRA.exists():
  # A build is a prefix folder, or {"prefix": …, "env": {…}}: extra variables inside the jail (experiment switches).
  for name, entry in json.loads(EXTRA.read_text()).items():
    prefix, extra_env = (entry, {}) if isinstance(entry, str) else (entry["prefix"], entry.get("env", {}))
    BUILDS[name] = {"prefix": Path(prefix), "bin": Path(prefix + "-bin"), "env": extra_env}
    LABELS |= {f"{name}-page": (name, False, PAGE), f"{name}-msgs": (name, False, MSGS),
               f"{name}-words": (name, True, MSGS), f"{name}-embed": (name, False, None)}
INSIDE_MODELS = f"{f1.INSIDE_HOME}/.local/share/WireCat/models"


def prep() -> None:
  OUT.mkdir(mode=0o700, exist_ok=True)
  keys = json.loads(KEYS.read_text())
  con = sqlite3.connect(STORE_URI, uri=True)
  chats = {ext: pk for pk, ext in con.execute("SELECT id, external_id FROM chats WHERE account_id = 1")}
  questions, resolved, unresolved = [], {}, []
  for qid, item in keys.items():
    if not item.get("messages"):
      continue
    questions.append({"qid": qid, "query": item["question"]})
    rows = []
    for m in item["messages"]:
      chat = chats.get(str(m["chat"]))
      found = con.execute("SELECT id, length(trim(coalesce(text, ''))) FROM messages WHERE chat_id = ? AND external_id = ?",
                          (chat, str(m["message_id"]))).fetchall() if chat else []
      if len(found) != 1:
        unresolved.append(f"{qid}:{m['chat']}/{m['message_id']}")
        continue
      rows.append({"chat": str(m["chat"]), "msg": str(m["message_id"]), "pk": found[0][0], "chat_pk": chat,
                   "empty": found[0][1] == 0})
    resolved[qid] = rows
  con.close()
  if unresolved:
    print(json.dumps({"stopped": "key messages that match no store row", "unresolved": unresolved}))
    sys.exit(2)
  for name, data in (("questions.json", questions), ("keys-resolved.json", resolved)):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=1))
    (OUT / name).chmod(0o600)
  print(f"{len(questions)} questions, {sum(map(len, resolved.values()))} key messages, all resolved; "
        f"empty text: {sum(r['empty'] for rows in resolved.values() for r in rows)}")


def jail(build: str, mask_models: bool, inner: list[str]) -> list[str]:
  """find1_measure's jail with this check's folder at /out, the two scripts read-only, and optionally no models."""
  v = BUILDS[build]
  args = ["bwrap", "--die-with-parent", "--new-session", "--unshare-all"]
  for p in f1.SYSTEM_RO:
    if Path(p).exists():
      args += ["--ro-bind", p, p]
  for target, link in (("usr/bin", "/bin"), ("usr/lib", "/lib"), ("usr/lib64", "/lib64")):
    args += ["--symlink", target, link]
  args += ["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--dir", f1.INSIDE_HOME]
  for d in f1.GPU:
    args += ["--dev-bind-try", d, d]
  for p in f1.GPU_INFO:
    args += ["--ro-bind-try", p, p]
  args += ["--overlay-src", str(f1.AGENT_HOME), "--tmp-overlay", f1.INSIDE_HOME]
  args += ["--overlay-src", str(f1.STORE_HOME / ".local/share/WireCat"), "--tmp-overlay",
           f"{f1.INSIDE_HOME}/.local/share/WireCat"]
  if mask_models:
    args += ["--tmpfs", INSIDE_MODELS]
  args += ["--ro-bind", str(v["prefix"]), "/opt/wcat", "--ro-bind", str(v["bin"]), "/opt/wcat/node_modules/.bin"]
  args += ["--ro-bind", str(f1.NODE), "/opt/node/bin/node", "--ro-bind", str(f1.LAUNCHER), "/opt/wcat-bin"]
  args += ["--ro-bind", str(INNER), "/opt/idea6/idea6_inner.py", "--ro-bind", str(EMBED), "/opt/idea6/idea6_embed.mjs"]
  args += ["--bind", str(OUT), "/out", "--clearenv"]
  env = {
    "PATH": "/opt/node/bin:/opt/wcat-bin:/opt/wcat/node_modules/.bin:/usr/bin:/bin",
    "HOME": f1.INSIDE_HOME, "TMPDIR": "/tmp", "LANG": "C.UTF-8", "TZ": "Europe/London",
    "DBUS_SESSION_BUS_ADDRESS": "disabled:",
    "XDG_CONFIG_HOME": f"{f1.INSIDE_HOME}/.config", "XDG_STATE_HOME": f"{f1.INSIDE_HOME}/.local/state",
    "XDG_DATA_HOME": f"{f1.INSIDE_HOME}/.local/share", "XDG_CACHE_HOME": f"{f1.INSIDE_HOME}/.cache",
  } | v.get("env", {})
  for k, val in env.items():
    args += ["--setenv", k, val]
  return [*args, "--chdir", f1.INSIDE_HOME, "--", *inner]


def run(label: str, only: str | None) -> None:
  build, mask, template = LABELS[label]
  stat = STORE_DB.stat()
  before = (stat.st_size, stat.st_mtime_ns)
  if template is None:
    inner = ["/opt/node/bin/node", "/opt/idea6/idea6_embed.mjs", "/out/embed" if label == "embed" else f"/out/{label}"]
  else:
    inner = ["/usr/bin/python3", "-I", "/opt/idea6/idea6_inner.py", label, json.dumps(template, ensure_ascii=False)]
    if only:
      inner.append(only)
  started = time.time()
  proc = subprocess.run(jail(build, mask, inner), text=True)
  stat = STORE_DB.stat()
  print(f"{label}: exit {proc.returncode} in {time.time() - started:.0f} s; store size and mtime "
        f"{'unchanged' if before == (stat.st_size, stat.st_mtime_ns) else 'CHANGED'}")


def fts_ranks(con: sqlite3.Connection, table: str, match: str, keys: set[int]) -> dict:
  """bm25 order of an FTS match over live messages of searchable chats: the best key's place in the first 100."""
  rows = con.execute(
    f"SELECT f.rowid FROM {table} f WHERE {table} MATCH ? ORDER BY bm25({table}) LIMIT 3000", (match,)).fetchall()
  pks = [pk for (pk,) in rows]
  live = {pk for (pk,) in con.execute(
    "SELECT m.id FROM messages m JOIN chats ch ON ch.id = m.chat_id AND ch.searchable = 1 "
    "WHERE m.deleted_at IS NULL AND m.id IN (SELECT value FROM json_each(?))", (json.dumps(pks),))}
  ranked = [pk for pk in pks if pk in live][:100]
  places = [i + 1 for i, pk in enumerate(ranked) if pk in keys]
  return {"rank": min(places) if places else None, "keys_in_100": len(places), "hits": len(ranked)}


def lanes() -> None:
  """Raw lane ranks from the store copy (sqlite, immutable): words and stems by bm25 over wcat's question terms (OR),
  message vectors and conversation chunks by the exact dot product with the build's query vector (the vec0 index is
  an exact KNN with cosine on unit vectors, so this is the order the index gives). Needs numpy (wcatbench venv)."""
  import numpy as np
  questions = json.loads((OUT / "questions.json").read_text())
  resolved = json.loads((OUT / "keys-resolved.json").read_text())
  embeds = {q["qid"]: json.loads((OUT / "embed" / f"{q['qid']}.json").read_text()) for q in questions}
  qids = [q["qid"] for q in questions]
  model = {e["key"] for e in embeds.values()}
  assert len(model) == 1, model
  model = model.pop()
  query = np.array([embeds[q]["vector"] for q in qids], dtype=np.float32)
  con = sqlite3.connect(STORE_URI, uri=True)
  result: dict[str, dict] = {q: {} for q in qids}
  started = time.time()

  for q in qids:
    keys = {r["pk"] for r in resolved[q]}
    terms = embeds[q]["terms"]
    words = " OR ".join('"' + t.replace('"', '""') + '"' for t in terms)
    stems = " OR ".join(embeds[q]["stems"])
    result[q]["words"] = fts_ranks(con, "message_words", words, keys) if words else {"rank": None, "no_terms": True}
    result[q]["stems"] = (fts_ranks(con, "message_stems", f"stems : ({stems})", keys) if stems
                          else {"rank": None, "no_terms": True})
  print(f"words and stems done in {time.time() - started:.0f} s", flush=True)

  count = con.execute("SELECT count(*) FROM chunks WHERE chunkable_type = 'message' AND position = 0").fetchone()[0]
  pks = np.zeros(count, dtype=np.int64)
  vectors = np.zeros((count, query.shape[1]), dtype=np.float32)
  n = 0
  for pk, blob in con.execute(
      "SELECT k.chunkable_id, v.vector FROM chunks k CROSS JOIN messages m ON m.id = k.chunkable_id "
      "AND m.deleted_at IS NULL JOIN chats ch ON ch.id = m.chat_id AND ch.searchable = 1 "
      "JOIN embeddings v ON v.model = ? AND v.content_hash = k.content_hash "
      "WHERE k.chunkable_type = 'message' AND k.position = 0 AND k.account_id = 1", (model,)):
    pks[n] = pk
    vectors[n] = np.frombuffer(blob, dtype=np.float32)
    n += 1
  pks, vectors = pks[:n], vectors[:n]
  print(f"{n} message vectors read in {time.time() - started:.0f} s", flush=True)
  where = {int(pk): i for i, pk in enumerate(pks)}
  scores = vectors @ query.T
  del vectors
  for j, q in enumerate(qids):
    col = scores[:, j]
    places = []
    for r in resolved[q]:
      i = where.get(r["pk"])
      if i is not None:
        places.append(int((col > col[i]).sum()) + 1)
    result[q]["msgvec"] = {"rank": min(places) if places else None, "keys_with_vector": len(places),
                           "keys": len(resolved[q])}
  del scores
  print(f"message vectors scored in {time.time() - started:.0f} s", flush=True)

  key_pks = sorted({r["pk"] for rows in resolved.values() for r in rows})
  in_conv: dict[int, set[int]] = {}
  for conv, msg in con.execute("SELECT conversation_id, message_id FROM conversation_messages "
                               "WHERE message_id IN (SELECT value FROM json_each(?))", (json.dumps(key_pks),)):
    in_conv.setdefault(msg, set()).add(conv)
  rows = con.execute(
    "SELECT k.id, k.chunkable_id, r.first_message_id, r.last_message_id, v.vector FROM chunks k "
    "CROSS JOIN conversations c ON c.id = k.chunkable_id JOIN chunk_messages r ON r.chunk_id = k.id "
    "JOIN conversation_state s ON s.chat_id = c.chat_id AND s.current_build = c.build "
    "JOIN chats ch ON ch.id = c.chat_id AND ch.searchable = 1 "
    "JOIN embeddings v ON v.model = ? AND v.content_hash = k.content_hash "
    "WHERE k.chunkable_type = 'conversation' AND ch.account_id = 1", (model,)).fetchall()
  conv = np.array([row[1] for row in rows], dtype=np.int64)
  first = np.array([row[2] for row in rows], dtype=np.int64)
  last = np.array([row[3] for row in rows], dtype=np.int64)
  cvec = np.stack([np.frombuffer(row[4], dtype=np.float32) for row in rows])
  del rows
  print(f"{len(conv)} conversation chunks read in {time.time() - started:.0f} s", flush=True)
  cscores = cvec @ query.T
  del cvec
  for j, q in enumerate(qids):
    col = cscores[:, j]
    order = np.lexsort((-col, conv))  # by conversation, best chunk first
    conv_ids, firsts = np.unique(conv[order], return_index=True)
    best_idx = order[firsts]
    best = col[best_idx]
    best_chunk = {int(c): int(i) for c, i in zip(conv_ids, best_idx)}
    best_of = {int(c): b for c, b in zip(conv_ids, best)}

    def rank_of(c: int) -> int:
      return int((best > best_of[c]).sum()) + 1
    strict, loose, covered = [], [], 0
    for r in resolved[q]:
      convs = in_conv.get(r["pk"], set())
      hit = [i for i in np.nonzero(np.isin(conv, list(convs)) & (first <= r["pk"]) & (last >= r["pk"]))[0]] \
        if convs else []
      if hit:
        covered += 1
      for i in hit:
        c = int(conv[i])
        loose.append(rank_of(c))
        if best_chunk[c] == int(i):
          strict.append(rank_of(c))
    result[q]["conv"] = {"rank": min(strict) if strict else None, "rank_any_chunk": min(loose) if loose else None,
                         "keys_covered": covered, "keys": len(resolved[q]), "conversations": len(conv_ids)}
  print(f"conversation chunks scored in {time.time() - started:.0f} s", flush=True)
  (OUT / "lanes.json").write_text(json.dumps(result, indent=1))
  (OUT / "lanes.json").chmod(0o600)


HIT = re.compile(r"^msg:telegram/\d+/(-?\d+)/(\d+) ")
LATER = re.compile(r"^\s+later: msg:telegram/\d+/(-?\d+)/(\d+) ")
# When every hit is from one chat, wcat prints the chat once in a `# ref:` header and each hit as `#<id>`.
GROUP_REF = re.compile(r"^# ref: msg:telegram/\d+/(-?\d+)/<id> ")
GROUP_HIT = re.compile(r"^#(\d+) · ")
GROUP_LATER = re.compile(r"^\s+later: #(\d+) · ")
# The fold line of 2026-12-10, and the `not_shown` line of the hint adoption check (2026-12-13).
FOLD = re.compile(r"^\s+(?:more_in_chat|not_shown): (\d+) more hits (?:from|of) this chat "
                  r".*(?:chat:\\?\"|--chat ')telegram/\d+/(-?\d+)")
# Stage 2's wcat misses with a key (reviews/stage2-misses.md, table "по вопросам"; U* have no key messages).
STAGE2_MISSES = ["1", "2", "4", "5", "6", "7", "9", "11", "13", "16", "17", "F1", "F5", "F13", "H1", "H6", "H12",
                 "H19", "N2", "N6", "N9", "N12"]


def page_cell(label: str, qid: str, keys: set[tuple[str, str]]) -> dict:
  r = json.loads((OUT / label / f"{qid}.json").read_text())
  if r["exit"] != 0:
    return {"state": f"exit {r['exit']}"}
  return score_page(r["stdout"], keys) | {"seconds": r["seconds"]}


def score_page(stdout: str, keys: set[tuple[str, str]]) -> dict:
  hits, later, folds, group = [], set(), {}, None
  for line in stdout.splitlines():
    if m := HIT.match(line):
      hits.append((m[1], m[2]))
    elif m := LATER.match(line):
      later.add((m[1], m[2]))
    elif m := FOLD.match(line):
      folds[m[2]] = int(m[1])
    elif m := GROUP_REF.match(line):
      group = m[1]
    elif group and (m := GROUP_HIT.match(line)):
      hits.append((group, m[1]))
    elif group and (m := GROUP_LATER.match(line)):
      later.add((group, m[1]))
  places = [i + 1 for i, h in enumerate(hits) if h in keys]
  cell = {"hits": len(hits), "people_only": not hits}
  if places:
    return cell | {"state": "hit", "place": min(places)}
  if keys & later:
    return cell | {"state": "later"}
  folded = sorted({chat for chat, _ in keys if chat in folds})
  if folded:
    return cell | {"state": "chat folded", "fold_more": sum(folds[c] for c in folded)}
  return cell | {"state": "absent", "chat_on_page": any(chat in {c for c, _ in hits} for chat, _ in keys)}


def selftest() -> None:
  """score_page on synthetic printed pages: one per layout wcat prints."""
  normal = ("# kind: message · 2020-01-01…2020-02-01 · Europe/London\n"
            "msg:telegram/1/-100/11 · 2020-01-01 10:00 +00:00 · Chat A · Ann · first\n"
            "  later: msg:telegram/1/-100/12 · 2020-01-01 10:01 +00:00 · reply\n"
            "msg:telegram/1/-200/21 · 2020-02-01 10:00 +00:00 · Chat B · Bob · second\n"
            "# more: change the words\n")
  grouped = ("# ref: msg:telegram/1/-100/<id> · kind: message · title: Chat A · 2020-01-01…2020-03-01 · Europe/London\n"
             "#11 · 2020-01-01 10:00 +00:00 · Ann · first\n"
             "  later: #12 · 2020-01-01 10:01 +00:00 · reply\n"
             "#13 · 2020-03-01 10:00 +00:00 · Ann · third\n"
             "  more_in_chat: 9 more hits from this chat · wcat search all 'chat:\"telegram/1/-100\" words' --only "
             "messages\n"
             "# more: change the words\n")
  folded = ("# kind: message · 2020-01-01…2020-02-01 · Europe/London\n"
            "msg:telegram/1/-100/11 · 2020-01-01 10:00 +00:00 · Chat A · Ann · first\n"
            "  more_in_chat: 40 more hits from this chat · wcat search all 'chat:\"telegram/1/-100\" words' --only "
            "messages\n"
            "msg:telegram/1/-200/21 · 2020-02-01 10:00 +00:00 · Chat B · Bob · second\n"
            "  not_shown: 7 more hits of this chat from 2020-02-02…2020-02-09 are not on this page, which shows 3 "
            "per chat; the next 10 in the same order: wcat search all 'words' --chat 'telegram/1/-200' --compact\n")
  cases = [
    (normal, {("-200", "21")}, {"state": "hit", "place": 2, "hits": 2}),
    (normal, {("-100", "12")}, {"state": "later"}),
    (normal, {("-300", "1")}, {"state": "absent", "chat_on_page": False}),
    (grouped, {("-100", "13")}, {"state": "hit", "place": 2, "hits": 2}),
    (grouped, {("-100", "12")}, {"state": "later"}),
    (grouped, {("-100", "99")}, {"state": "chat folded", "fold_more": 9}),
    (grouped, {("-200", "13")}, {"state": "absent", "chat_on_page": False}),
    (folded, {("-100", "15")}, {"state": "chat folded", "fold_more": 40}),
    (folded, {("-200", "25")}, {"state": "chat folded", "fold_more": 7}),
    (folded, {("-200", "21")}, {"state": "hit", "place": 2}),
  ]
  for n, (page, keys, want) in enumerate(cases, 1):
    got = score_page(page, keys)
    assert all(got.get(k) == v for k, v in want.items()), (n, got, want)
  print(f"selftest: {len(cases)} cases passed")


def json_cell(label: str, qid: str, keys: set[tuple[str, str]]) -> dict:
  r = json.loads((OUT / label / f"{qid}.json").read_text())
  if r["exit"] != 0:
    return {"rank": None, "state": f"exit {r['exit']}"}
  d = json.loads(r["stdout"])
  items = [i for i in d.get("items") or [] if i.get("kind") == "message"]
  places = []
  for n, item in enumerate(items, 1):
    parts = item["ref"].split("/")
    if (parts[2], parts[3]) in keys:
      places.append((n, item.get("found_by")))
  meta = d.get("meta") or {}
  cut = [m.get("why", "")[:80] for m in d.get("missing") or [] if "time" in m.get("why", "")]
  return {"rank": places[0][0] if places else None, "found_by": places[0][1] if places else None,
          "items": len(items), "complete": meta.get("complete"), "time_cut": bool(cut), "seconds": r["seconds"]}


def fmt(rank) -> str:
  return "–" if rank is None else str(rank)


def bucket(rank) -> str:
  if rank is None:
    return "not in 100"
  return "1" if rank == 1 else "2–10" if rank <= 10 else "11–25" if rank <= 25 else "26–100"


def report() -> None:
  questions = json.loads((OUT / "questions.json").read_text())
  resolved = json.loads((OUT / "keys-resolved.json").read_text())
  lanes_ = json.loads((OUT / "lanes.json").read_text())
  sets = {qid: item.get("set") for qid, item in json.loads(KEYS.read_text()).items()}
  rows = {}
  for q in questions:
    qid = q["qid"]
    keys = {(r["chat"], r["msg"]) for r in resolved[qid]}
    rows[qid] = {"lanes": lanes_[qid], "fold_words": json_cell("fold-words", qid, keys),
                 "fold_msgs": json_cell("fold-msgs", qid, keys), "s2_words": json_cell("s2-words", qid, keys),
                 "s2_msgs": json_cell("s2-msgs", qid, keys), "fold_page": page_cell("fold-page", qid, keys),
                 "s2_page": page_cell("s2-page", qid, keys)}
  (OUT / "table.json").write_text(json.dumps(rows, indent=1))
  (OUT / "table.json").chmod(0o600)

  def page_txt(c: dict) -> str:
    return {"hit": f"hit {c.get('place')}", "later": "later line", "chat folded": f"folded (+{c.get('fold_more')})",
            "absent": "absent" + (" (people only)" if c.get("people_only") else "")}.get(c["state"], c["state"])

  def cli_txt(c: dict) -> str:
    extra = "" if c.get("complete") is not False else (" cut" if c.get("time_cut") else " incomplete")
    return fmt(c.get("rank")) + extra

  lines = ["# IDEA-6 · Retrieval-only check: which lane loses the key messages (PRIVATE)", "",
           "Made by `idea6.py` (2026-12-10). Query = the question text verbatim, for the 65 keyed questions of "
           "keys-v2.json (U* skipped). No agent, no model call, no network; store copy read through the overlay "
           "jail or sqlite `immutable=1`.", "",
           "Columns (best place of any key message, top 100, `–` = not in the first 100):", "",
           "- **words / stems**: raw sqlite bm25 over `message_words` / `message_stems`, wcat's question terms "
           "joined by OR (diagnostic, not wcat's own words lane).",
           "- **msg-vec**: exact dot product of each message's vector with the build's own query vector "
           "(EmbeddingGemma GPU, same text `search all` embeds); vec0 is an exact KNN, so this is the lane's order. "
           "Its exact place is shown also past 100 (the lane itself takes only the first 100).",
           "- **conv**: conversation chunks, one score per conversation (its best chunk); counts when that best "
           "chunk covers a key message (in brackets: any chunk of the conversation covers one). `search all` never "
           "reads this lane.",
           "- **wcat words**: `search all '<q>' --only messages --json --limit 100` with the model folder hidden, so "
           "meaning is skipped (fold build; s2 build in the s2 column). `cut` = the lane stopped at its time limit.",
           "- **fused**: the same with the model: wcat's messages lane, words and meaning fused.",
           "- **page**: `search all '<q>' --compact` as the skill says; `hit N` = N-th hit line, `later line` = shown "
           "as the next message under a hit, `folded` = not shown, but its chat carries `+N more hits`.", "",
           "| Q | set | words | stems | msg-vec | conv | wcat words fold / s2 | fused fold / s2 | page fold | page s2 |",
           "|---|---|---:|---:|---:|---:|---|---|---|---|"]
  for qid, row in rows.items():
    lane = row["lanes"]
    conv = lane["conv"]
    lines.append(
      f"| {qid} | {sets.get(qid)} | {fmt(lane['words']['rank'])} | {fmt(lane['stems']['rank'])} | "
      f"{fmt(lane['msgvec']['rank'])} | {fmt(conv['rank'])} ({fmt(conv['rank_any_chunk'])}) | "
      f"{cli_txt(row['fold_words'])} / {cli_txt(row['s2_words'])} | {cli_txt(row['fold_msgs'])} / "
      f"{cli_txt(row['s2_msgs'])} | {page_txt(row['fold_page'])} | {page_txt(row['s2_page'])} |")

  order = ["1", "2–10", "11–25", "26–100", "not in 100"]
  cols = {"words (raw bm25)": lambda r: r["lanes"]["words"]["rank"],
          "stems (raw bm25)": lambda r: r["lanes"]["stems"]["rank"],
          "msg-vec (exact)": lambda r: r["lanes"]["msgvec"]["rank"],
          "conv chunk (best chunk covers)": lambda r: r["lanes"]["conv"]["rank"],
          "conv (any chunk covers)": lambda r: r["lanes"]["conv"]["rank_any_chunk"],
          "any raw lane": lambda r: min([x for x in (r["lanes"]["words"]["rank"], r["lanes"]["stems"]["rank"],
                                                     r["lanes"]["msgvec"]["rank"], r["lanes"]["conv"]["rank"])
                                         if x is not None], default=None),
          "wcat words, fold": lambda r: r["fold_words"]["rank"], "wcat words, s2": lambda r: r["s2_words"]["rank"],
          "fused, fold": lambda r: r["fold_msgs"]["rank"], "fused, s2": lambda r: r["s2_msgs"]["rank"]}
  lines += ["", "## Totals (65 questions, best key per question)", "",
            "| Lane | top 1 | top 10 | top 25 | top 100 | not in 100 |", "|---|---:|---:|---:|---:|---:|"]
  for name, get in cols.items():
    ranks = [get(r) for r in rows.values()]
    within = lambda n: sum(x is not None and x <= n for x in ranks)  # noqa: E731
    lines.append(f"| {name} | {within(1)} | {within(10)} | {within(25)} | {within(100)} | "
                 f"{sum(x is None or x > 100 for x in ranks)} |")
  for label in ("fold_words", "s2_words", "fold_msgs", "s2_msgs"):
    cells = [r[label] for r in rows.values()]
    lines.append(f"\n`{label}`: incomplete {sum(c.get('complete') is False for c in cells)}, time-limit cut "
                 f"{sum(bool(c.get('time_cut')) for c in cells)}, failed {sum(str(c.get('state', '')).startswith('exit') for c in cells)}, "
                 f"median s {sorted(c.get('seconds', 0) for c in cells)[len(cells) // 2]}")
  lines += ["", "| Page | key as hit line | top 10 hit | later line | chat folded | absent | people only |",
            "|---|---:|---:|---:|---:|---:|---:|"]
  for label in ("fold_page", "s2_page"):
    cells = [r[label] for r in rows.values()]
    lines.append(f"| {label} | {sum(c['state'] == 'hit' for c in cells)} | "
                 f"{sum(c['state'] == 'hit' and c['place'] <= 10 for c in cells)} | "
                 f"{sum(c['state'] == 'later' for c in cells)} | {sum(c['state'] == 'chat folded' for c in cells)} | "
                 f"{sum(c['state'] == 'absent' for c in cells)} | {sum(bool(c.get('people_only')) for c in cells)} |")

  lines += ["", "## Stage-2 wcat misses by lane result", "",
            "Rule, first that applies, on the stage-2 build (s2) and then the fold build: **on page** (hit or later "
            "line); **fold hid it** (fold build: its chat folded); **page lost it** (fused messages lane has it in "
            "the top 25, page does not show it); **ranked 26–100** (fused lane has it, lower); **lane cut** (fused "
            "lane missed it and the run hit its time limit); **fusion lost it** (a raw lane has it in the top 100, "
            "wcat's fused lane does not); **no lane finds it** (no raw lane in the top 100).", "",
            "| Q | raw best (lane) | s2 | fold |", "|---|---|---|---|"]

  def klass(row: dict, build: str) -> str:
    page, fused = row[f"{build}_page"], row[f"{build}_msgs"]
    if page["state"] in ("hit", "later"):
      return "on page"
    if page["state"] == "chat folded" and fused["rank"] is not None:
      return "fold hid it"
    if fused["rank"] is not None:
      return "page lost it" if fused["rank"] <= 25 else "ranked 26–100"
    if fused.get("time_cut"):
      return "lane cut"
    raw = [row["lanes"][k]["rank"] for k in ("words", "stems", "msgvec", "conv")]
    return "fusion lost it" if any(x is not None and x <= 100 for x in raw) else "no lane finds it"

  for qid in STAGE2_MISSES:
    row = rows[qid]
    raw = {k: row["lanes"][k]["rank"] for k in ("words", "stems", "msgvec", "conv")}
    best = min((v, k) for k, v in raw.items() if v is not None) if any(v is not None for v in raw.values()) else None
    lines.append(f"| {qid} | {f'{best[0]} ({best[1]})' if best else '–'} | {klass(row, 's2')} | {klass(row, 'fold')} |")
  REPORT.write_text("\n".join(lines) + "\n")
  REPORT.chmod(0o600)
  print(f"wrote {REPORT}")


if __name__ == "__main__":
  if sys.argv[1] == "prep":
    prep()
  elif sys.argv[1] == "run":
    run(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
  elif sys.argv[1] == "lanes":
    lanes()
  elif sys.argv[1] == "report":
    report()
  elif sys.argv[1] == "selftest":
    selftest()
  elif sys.argv[1] == "help":  # `idea6.py help <build> <wcat args…>`: a help page from inside the jail
    subprocess.run(jail(sys.argv[2], False, ["/opt/wcat-bin/wcat", *sys.argv[3:], "--help"]))
