"""Retrieval only: for every question with a key message, where each search lane ranks the key messages, with the
question text as the query. No agent, no model call, no network: the CLI runs in a bubblewrap jail (the store seen
through a throwaway overlay, network unshared), and the store is read by sqlite with immutable=1.

  python3 -I idea6.py prep                      questions.json, keys-resolved.json (stops if a key does not resolve)
  python3 -I idea6.py run <label> [qid,…]       one CLI pass in the jail; labels come from builds.json
  <python with numpy> -I idea6.py lanes <build>-embed   raw word, stem, message-vector and conversation ranks
  python3 -I idea6.py report                    totals of the raw lanes (counts only)
  python3 -I idea6.py selftest                  the page scorer on synthetic pages (normal, one-chat grouped, fold)

Inputs, all private and under WORK:
  keys.json     {"<qid>": {"question": "…", "messages": [{"chat": <chat id>, "message_id": <id>}, …]}, …}
  builds.json   {"<build>": "<prefix folder>"} or {"<build>": {"prefix": "…", "env": {…}}}: a wcat install prefix,
                its `node_modules/.bin` in "<prefix>-bin", and extra variables inside the jail (experiment switches).
                Each build gets the labels <build>-page, <build>-msgs, <build>-words and <build>-embed.
Every file it writes stays under OUT.
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

WORK = Path(os.environ["RETRIEVAL_WORK"])
# A HOME whose .local/share/WireCat holds the store; the jail sees it through an overlay.
STORE_HOME = Path(os.environ["RETRIEVAL_STORE_HOME"])
# The HOME the CLI runs with inside the jail (its config), also through an overlay.
AGENT_HOME = Path(os.environ["RETRIEVAL_AGENT_HOME"])
NODE = Path(os.environ["RETRIEVAL_NODE"])
# A folder holding the `wcat` launcher that starts /opt/wcat with /opt/node/bin/node.
LAUNCHER = Path(os.environ["RETRIEVAL_LAUNCHER"])
HERE = Path(__file__).resolve().parent

OUT = WORK / "results"
KEYS = WORK / "keys.json"
BUILDS_FILE = WORK / "builds.json"
STORE_DB = STORE_HOME / ".local/share/WireCat/wirecat.db"
STORE_URI = f"file:{STORE_DB}?immutable=1&mode=ro"
INNER = HERE / "idea6_inner.py"
EMBED = HERE / "idea6_embed.mjs"
INSIDE_HOME = "/home/agent"
INSIDE_MODELS = f"{INSIDE_HOME}/.local/share/WireCat/models"
SYSTEM_RO = ("/usr", "/etc/ssl", "/etc/ca-certificates", "/etc/hosts", "/etc/nsswitch.conf", "/etc/passwd",
             "/etc/group")
GPU = ("/dev/dri",)
GPU_INFO = ("/sys/dev/char", "/sys/devices")

MSGS = ["wcat", "search", "all", "{q}", "--only", "messages", "--json", "--limit", "100"]
# The page an agent reads: wcat's skill says `wcat search all '<question>' --compact`.
PAGE = ["wcat", "search", "all", "{q}", "--compact"]
# label: build, whether the model folder is hidden (meaning skipped, so only the words lane runs), command.
# wcat has no `search conversations`, and `search all` never reads conversation chunks, so the conversation-chunk
# lane is scored in `lanes` from the build's own query vector.


def embeds_dir() -> Path:
  """The query vectors, terms and stems the offline scripts read: the `<build>-embed` pass named in RETRIEVAL_EMBED."""
  return OUT / os.environ["RETRIEVAL_EMBED"]


BUILDS: dict[str, dict] = {}
LABELS: dict[str, tuple] = {}
if BUILDS_FILE.exists():
  for name, entry in json.loads(BUILDS_FILE.read_text()).items():
    prefix, extra_env = (entry, {}) if isinstance(entry, str) else (entry["prefix"], entry.get("env", {}))
    BUILDS[name] = {"prefix": Path(prefix), "bin": Path(prefix + "-bin"), "env": extra_env}
    LABELS |= {f"{name}-page": (name, False, PAGE), f"{name}-msgs": (name, False, MSGS),
               f"{name}-words": (name, True, MSGS), f"{name}-embed": (name, False, None)}


def prep() -> None:
  OUT.mkdir(mode=0o700, parents=True, exist_ok=True)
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
    print(json.dumps({"stopped": "key messages that match no store row", "unresolved": len(unresolved)}))
    sys.exit(2)
  for name, data in (("questions.json", questions), ("keys-resolved.json", resolved)):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=1))
    (OUT / name).chmod(0o600)
  print(f"{len(questions)} questions, {sum(map(len, resolved.values()))} key messages, all resolved; "
        f"empty text: {sum(r['empty'] for rows in resolved.values() for r in rows)}")


def jail(build: str, mask_models: bool, inner: list[str]) -> list[str]:
  """The store and the CLI's HOME through throwaway overlays, OUT at /out, no network, optionally no models."""
  v = BUILDS[build]
  args = ["bwrap", "--die-with-parent", "--new-session", "--unshare-all"]
  for p in SYSTEM_RO:
    if Path(p).exists():
      args += ["--ro-bind", p, p]
  for target, link in (("usr/bin", "/bin"), ("usr/lib", "/lib"), ("usr/lib64", "/lib64")):
    args += ["--symlink", target, link]
  args += ["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--dir", INSIDE_HOME]
  for d in GPU:
    args += ["--dev-bind-try", d, d]
  for p in GPU_INFO:
    args += ["--ro-bind-try", p, p]
  args += ["--overlay-src", str(AGENT_HOME), "--tmp-overlay", INSIDE_HOME]
  args += ["--overlay-src", str(STORE_HOME / ".local/share/WireCat"), "--tmp-overlay",
           f"{INSIDE_HOME}/.local/share/WireCat"]
  if mask_models:
    args += ["--tmpfs", INSIDE_MODELS]
  args += ["--ro-bind", str(v["prefix"]), "/opt/wcat", "--ro-bind", str(v["bin"]), "/opt/wcat/node_modules/.bin"]
  args += ["--ro-bind", str(NODE), "/opt/node/bin/node", "--ro-bind", str(LAUNCHER), "/opt/wcat-bin"]
  args += ["--ro-bind", str(INNER), "/opt/idea6/idea6_inner.py", "--ro-bind", str(EMBED), "/opt/idea6/idea6_embed.mjs"]
  args += ["--bind", str(OUT), "/out", "--clearenv"]
  env = {
    "PATH": "/opt/node/bin:/opt/wcat-bin:/opt/wcat/node_modules/.bin:/usr/bin:/bin",
    "HOME": INSIDE_HOME, "TMPDIR": "/tmp", "LANG": "C.UTF-8", "TZ": "Europe/London",
    "DBUS_SESSION_BUS_ADDRESS": "disabled:",
    "XDG_CONFIG_HOME": f"{INSIDE_HOME}/.config", "XDG_STATE_HOME": f"{INSIDE_HOME}/.local/state",
    "XDG_DATA_HOME": f"{INSIDE_HOME}/.local/share", "XDG_CACHE_HOME": f"{INSIDE_HOME}/.cache",
  } | v.get("env", {})
  for k, val in env.items():
    args += ["--setenv", k, val]
  return [*args, "--chdir", INSIDE_HOME, "--", *inner]


def run(label: str, only: str | None) -> None:
  build, mask, template = LABELS[label]
  stat = STORE_DB.stat()
  before = (stat.st_size, stat.st_mtime_ns)
  if template is None:
    inner = ["/opt/node/bin/node", "/opt/idea6/idea6_embed.mjs", f"/out/{label}"]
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


def lanes(embed_label: str) -> None:
  """Raw lane ranks from the store (sqlite, immutable): words and stems by bm25 over wcat's question terms (OR),
  message vectors and conversation chunks by the exact dot product with the build's query vector (the vec0 index is
  an exact KNN with cosine on unit vectors, so this is the order the index gives). Needs numpy."""
  import numpy as np
  questions = json.loads((OUT / "questions.json").read_text())
  resolved = json.loads((OUT / "keys-resolved.json").read_text())
  embeds = {q["qid"]: json.loads((OUT / embed_label / f"{q['qid']}.json").read_text()) for q in questions}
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
FOLD = re.compile(r"^\s+more_in_chat: (\d+) more hits from this chat .*chat:\\?\"telegram/\d+/(-?\d+)\\?\"")
# When every hit is from one chat, wcat prints the chat once in a `# ref:` header and each hit as `#<id>`.
GROUP_REF = re.compile(r"^# ref: msg:telegram/\d+/(-?\d+)/<id> ")
GROUP_HIT = re.compile(r"^#(\d+) · ")
GROUP_LATER = re.compile(r"^\s+later: #(\d+) · ")


def page_cell(label: str, qid: str, keys: set[tuple[str, str]]) -> dict:
  """Where a `--compact` page shows a key: as a hit line, as the `later:` line under a hit, in a folded chat, or not."""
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
            "msg:telegram/1/-200/21 · 2020-02-01 10:00 +00:00 · Chat B · Bob · second\n")
  cases = [
    (normal, {("-200", "21")}, {"state": "hit", "place": 2, "hits": 2}),
    (normal, {("-100", "12")}, {"state": "later"}),
    (normal, {("-300", "1")}, {"state": "absent", "chat_on_page": False}),
    (grouped, {("-100", "13")}, {"state": "hit", "place": 2, "hits": 2}),
    (grouped, {("-100", "12")}, {"state": "later"}),
    (grouped, {("-100", "99")}, {"state": "chat folded", "fold_more": 9}),
    (grouped, {("-200", "13")}, {"state": "absent", "chat_on_page": False}),
    (folded, {("-100", "15")}, {"state": "chat folded", "fold_more": 40}),
    (folded, {("-200", "21")}, {"state": "hit", "place": 2}),
  ]
  for n, (page, keys, want) in enumerate(cases, 1):
    got = score_page(page, keys)
    assert all(got.get(k) == v for k, v in want.items()), (n, got, want)
  print(f"selftest: {len(cases)} cases passed")


def json_cell(label: str, qid: str, keys: set[tuple[str, str]]) -> dict:
  """The best key's place in a `--json --limit 100` message list, and whether the run was cut by its time limit."""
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


def report() -> None:
  """Totals of the raw lanes: on how many questions the best key is in the first 1 / 10 / 25 / 100."""
  rows = json.loads((OUT / "lanes.json").read_text())
  cols = {"words (raw bm25, OR)": lambda r: r["words"]["rank"],
          "stems (raw bm25, OR)": lambda r: r["stems"]["rank"],
          "message vectors (exact)": lambda r: r["msgvec"]["rank"],
          "conversation chunks (best chunk covers)": lambda r: r["conv"]["rank"],
          "conversation chunks (any chunk covers)": lambda r: r["conv"]["rank_any_chunk"],
          "any raw lane": lambda r: min([x for x in (r["words"]["rank"], r["stems"]["rank"], r["msgvec"]["rank"],
                                                     r["conv"]["rank"]) if x is not None], default=None)}
  print(f"{len(rows)} questions\n\n| Lane | top 1 | top 10 | top 25 | top 100 |\n|---|---:|---:|---:|---:|")
  for name, get in cols.items():
    ranks = [get(r) for r in rows.values()]
    within = [sum(x is not None and x <= n for x in ranks) for n in (1, 10, 25, 100)]
    print(f"| {name} | " + " | ".join(map(str, within)) + " |")


if __name__ == "__main__":
  if sys.argv[1] == "prep":
    prep()
  elif sys.argv[1] == "run":
    run(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
  elif sys.argv[1] == "lanes":
    lanes(sys.argv[2])
  elif sys.argv[1] == "report":
    report()
  elif sys.argv[1] == "selftest":
    selftest()
